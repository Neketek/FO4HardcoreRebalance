#include "damage_hook.h"

#include "config.h"
#include "constants.h"

#include <cstring>

namespace NDTR {
namespace {

using CalcDamageFactorFn = float (*)(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist);
using DoHitMeFn = void (*)(RE::Actor* a_victim, RE::HitData* a_hitData);

CalcDamageFactorFn g_origCalcDamageFactor = nullptr;
DoHitMeFn g_origDoHitMe = nullptr;

inline constexpr std::size_t kPendingRingCapacity = 128;

// Deferred DT inputs captured during HitData::Populate and resolved in Actor::DoHitMe once damageLimb is final
struct PendingHitResist {
    bool valid{false};
    const RE::HitData* hitDataPtr{nullptr};
    std::uint32_t victimFormID{0};
    float projCount{1.0f};
    bool hasPD{false};
    float rawPD{0.0f};
    float rawDR{0.0f};
    bool hasED{false};
    float rawED{0.0f};
    float rawER{0.0f};
};

std::mutex g_pendingMutex;
std::array<PendingHitResist, kPendingRingCapacity> g_pendingRing{};
std::size_t g_pendingCursor = 0;

struct LocationalArmorResult {
    float totalWornResist{0.0f};
    float locationalWornResist{0.0f};
    bool hasIntactPowerArmor{false};
};

struct ActorResistBreakdown {
    float totalDR{0.0f};
    float totalER{0.0f};
    float innateDR{0.0f};
    float innateER{0.0f};
    float armorDR{0.0f};
    float armorER{0.0f};
    bool hasIntactPA{false};
};

const char* BodyPartName(BodyPart a_part) noexcept {
    switch (a_part) {
    case BodyPart::kHead:
        return "Head";
    case BodyPart::kLeftArm:
        return "LeftArm";
    case BodyPart::kRightArm:
        return "RightArm";
    case BodyPart::kLeftLeg:
        return "LeftLeg";
    case BodyPart::kRightLeg:
        return "RightLeg";
    case BodyPart::kTorso:
    default:
        return "Torso";
    }
}

BodyPart LimbToBodyPart(Limb a_limb) noexcept {
    switch (a_limb) {
    case Limb::kHead1:
    case Limb::kEye:
    case Limb::kLookAt:
    case Limb::kHead2:
    case Limb::kBrain:
        return BodyPart::kHead;
    case Limb::kLeftArm1:
    case Limb::kLeftArm2:
        return BodyPart::kLeftArm;
    case Limb::kRightArm1:
    case Limb::kRightArm2:
        return BodyPart::kRightArm;
    case Limb::kLeftLeg1:
    case Limb::kLeftLeg2:
    case Limb::kLeftLeg3:
        return BodyPart::kLeftLeg;
    case Limb::kRightLeg1:
    case Limb::kRightLeg2:
    case Limb::kRightLeg3:
        return BodyPart::kRightLeg;
    case Limb::kTorso:
    default:
        return BodyPart::kTorso;
    }
}

float GetProjectileCount(const RE::HitData* a_hitData) noexcept {
    if (!a_hitData || a_hitData->flags.any(RE::HitData::Flag::kBash) ||
        a_hitData->flags.any(RE::HitData::Flag::kMeleeAttack) || a_hitData->flags.any(RE::HitData::Flag::kExplosion)) {
        return 1.0f;
    }
    if (a_hitData->weapon.instanceData) {
        const auto* inst = static_cast<const RE::TESObjectWEAP::InstanceData*>(a_hitData->weapon.instanceData.get());
        if (inst && inst->rangedData && inst->rangedData->numProjectiles > 1) {
            return static_cast<float>(inst->rangedData->numProjectiles);
        }
    }
    if (const auto* weap = a_hitData->weapon.object ? a_hitData->weapon.object->As<RE::TESObjectWEAP>() : nullptr;
        weap && weap->weaponData.rangedData && weap->weaponData.rangedData->numProjectiles > 1) {
        return static_cast<float>(weap->weaponData.rangedData->numProjectiles);
    }
    return 1.0f;
}

bool HasNonEnergyTypedDamage(const RE::HitData* a_hitData) noexcept {
    if (!a_hitData || !a_hitData->damageTypes) {
        return false;
    }
    for (const auto& entry : *a_hitData->damageTypes) {
        if (entry.first && entry.first->GetFormID() != FormID::kEnergyDamageType && entry.second.f > 0.0f) {
            return true;
        }
    }
    return false;
}

void RecordPendingHit(
    const RE::HitData* a_hitData, std::uint32_t a_victimFormID, bool a_isEnergy, float a_rawDamage, float a_rawResist) {
    if (!a_hitData || a_victimFormID == 0u) {
        return;
    }
    const float projCount = GetProjectileCount(a_hitData);

    std::scoped_lock lock(g_pendingMutex);
    // Merge PD + ED calls belonging to the same in-flight HitData (e.g. plasma weapons)
    for (std::size_t offset = 1; offset <= 8; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID) {
            if (a_isEnergy) {
                rec.hasED = true;
                rec.rawED = a_rawDamage;
                rec.rawER = a_rawResist;
            } else {
                rec.hasPD = true;
                rec.rawPD = a_rawDamage;
                rec.rawDR = a_rawResist;
            }
            return;
        }
    }

    PendingHitResist rec{};
    rec.valid = true;
    rec.hitDataPtr = a_hitData;
    rec.victimFormID = a_victimFormID;
    rec.projCount = projCount;
    if (a_isEnergy) {
        rec.hasED = true;
        rec.rawED = a_rawDamage;
        rec.rawER = a_rawResist;
    } else {
        rec.hasPD = true;
        rec.rawPD = a_rawDamage;
        rec.rawDR = a_rawResist;
    }

    g_pendingRing[g_pendingCursor] = rec;
    g_pendingCursor = (g_pendingCursor + 1) % kPendingRingCapacity;
}

bool ConsumePendingHit(const RE::HitData* a_hitData, std::uint32_t a_victimFormID, PendingHitResist& a_out) {
    std::scoped_lock lock(g_pendingMutex);
    // Pass 1: exact HitData pointer match
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID) {
            a_out = rec;
            rec.valid = false;
            return true;
        }
    }
    // Pass 2: victim fallback if HitData was copied by value between Populate and DoHitMe
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.victimFormID == a_victimFormID) {
            a_out = rec;
            rec.valid = false;
            return true;
        }
    }
    return false;
}

std::uint8_t GetCoveredPartsMask(std::uint32_t a_filledSlots, bool a_underarmorCoversLimbs) noexcept {
    // Pure underarmor (Slot 33 only, no explicit armor slots): covers torso + limbs or torso only
    if ((a_filledSlots & BipedSlot::kMaskBodyUnderarmor) != 0 && (a_filledSlots & BipedSlot::kMaskExplicitArmor) == 0) {
        return a_underarmorCoversLimbs ? kPartBit_BodyAndLimbs : kPartBit_Torso;
    }

    std::uint8_t mask = 0;
    if ((a_filledSlots & BipedSlot::kMaskHead) != 0) {
        mask |= kPartBit_Head;
    }
    if ((a_filledSlots & (BipedSlot::kMaskBodyUnderarmor | BipedSlot::kMaskTorsoArmor)) != 0) {
        mask |= kPartBit_Torso;
    }
    if ((a_filledSlots & BipedSlot::kMaskLeftArm) != 0) {
        mask |= kPartBit_LeftArm;
    }
    if ((a_filledSlots & BipedSlot::kMaskRightArm) != 0) {
        mask |= kPartBit_RightArm;
    }
    if ((a_filledSlots & BipedSlot::kMaskLeftLeg) != 0) {
        mask |= kPartBit_LeftLeg;
    }
    if ((a_filledSlots & BipedSlot::kMaskRightLeg) != 0) {
        mask |= kPartBit_RightLeg;
    }
    return mask;
}

bool IsPowerArmorPiece(const RE::TESObjectARMO* a_armo, const RE::TESObjectARMO::InstanceData* a_inst) noexcept {
    if (a_armo && a_armo->HasKeywordID(FormID::kArmorTypePower)) {
        return true;
    }
    if (a_inst && a_inst->keywords && a_inst->keywords->HasKeywordID(FormID::kArmorTypePower)) {
        return true;
    }
    return false;
}

float GetInstanceResist(const RE::TESObjectARMO::InstanceData* a_inst, bool a_isEnergy) noexcept {
    if (!a_inst) {
        return 0.0f;
    }
    if (!a_isEnergy) {
        return static_cast<float>(a_inst->rating);
    }
    if (!a_inst->damageTypes) {
        return 0.0f;
    }
    float total = 0.0f;
    for (const auto& entry : *a_inst->damageTypes) {
        if (entry.first && entry.first->GetFormID() == FormID::kEnergyDamageType) {
            total += static_cast<float>(entry.second.i);
        }
    }
    return total;
}

const RE::TESObjectARMO::InstanceData* GetEffectiveInstanceData(const RE::TESObjectARMO* a_armo,
                                                                const RE::BGSInventoryItem::Stack* a_stack) noexcept {
    if (a_stack && a_stack->extra) {
        if (const auto* exInst = a_stack->extra->GetByType<RE::ExtraInstanceData>(); exInst && exInst->data) {
            return static_cast<const RE::TESObjectARMO::InstanceData*>(exInst->data.get());
        }
    }
    return &a_armo->armorData;
}

bool IsDestroyedPiece(const RE::BGSInventoryItem::Stack* a_stack) noexcept {
    if (!a_stack || !a_stack->extra) {
        return false;
    }
    const auto* exHealth = a_stack->extra->GetByType<RE::ExtraHealth>();
    return exHealth && exHealth->health <= 0.0f;
}

LocationalArmorResult EvaluateWornArmor(RE::Actor* a_victim, BodyPart a_hitPart, bool a_isEnergy, const Config& a_cfg) {
    LocationalArmorResult res{};
    if (!a_victim || !a_victim->inventoryList) {
        return res;
    }

    const std::uint8_t hitBit = PartBit(a_hitPart);
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();
        const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, a_cfg.underarmorCoversLimbs);
        if (partsMask == 0) {
            continue;
        }
        const int partCount = std::popcount(partsMask);

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }

            const auto* inst = GetEffectiveInstanceData(armo, stack);
            const bool isDestructiblePA = IsPowerArmorPiece(armo, inst) && inst->health > 0;
            if (isDestructiblePA && IsDestroyedPiece(stack)) {
                continue;
            }

            const float pieceResist = GetInstanceResist(inst, a_isEnergy);
            res.totalWornResist += pieceResist;

            if ((partsMask & hitBit) != 0) {
                if (isDestructiblePA) {
                    res.hasIntactPowerArmor = true;
                }
                const float divisor = (a_cfg.splitMultiSlot && partCount > 1) ? static_cast<float>(partCount) : 1.0f;
                res.locationalWornResist += pieceResist / divisor;
            }
        }
    }

    return res;
}

float GetPowerArmorHealthAtPart(RE::Actor* a_victim, BodyPart a_hitPart, const Config& a_cfg) {
    if (!a_victim || !a_victim->inventoryList) {
        return 0.0f;
    }

    const std::uint8_t hitBit = PartBit(a_hitPart);
    float totalHP = 0.0f;
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();
        const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, a_cfg.underarmorCoversLimbs);
        if ((partsMask & hitBit) == 0) {
            continue;
        }

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }
            const auto* inst = GetEffectiveInstanceData(armo, stack);
            if (!IsPowerArmorPiece(armo, inst) || inst->health == 0) {
                continue;
            }
            float ratio = 1.0f;
            if (stack->extra) {
                if (const auto* exHealth = stack->extra->GetByType<RE::ExtraHealth>()) {
                    ratio = std::max(0.0f, exHealth->health);
                }
            }
            totalHP += ratio * static_cast<float>(inst->health);
        }
    }

    return totalHP;
}

ActorResistBreakdown GetActorResistBreakdown(RE::Actor* a_victim, BodyPart a_part, const Config& a_cfg) {
    ActorResistBreakdown out{};
    if (!a_victim) {
        return out;
    }

    const auto drArmor = EvaluateWornArmor(a_victim, a_part, false, a_cfg);
    const auto erArmor = EvaluateWornArmor(a_victim, a_part, true, a_cfg);
    out.armorDR = drArmor.locationalWornResist;
    out.armorER = erArmor.locationalWornResist;
    out.hasIntactPA = drArmor.hasIntactPowerArmor || erArmor.hasIntactPowerArmor;

    if (const auto* drAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kDamageResist)) {
        out.totalDR = std::max(0.0f, a_victim->GetActorValue(*drAV));
        out.innateDR = std::max(0.0f, out.totalDR - drArmor.totalWornResist);
    }
    if (const auto* erAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kEnergyResist)) {
        out.totalER = std::max(0.0f, a_victim->GetActorValue(*erAV));
        out.innateER = std::max(0.0f, out.totalER - erArmor.totalWornResist);
    }
    return out;
}

bool IsThresholdResistAV(const RE::ActorValueInfo* a_resistAV) noexcept {
    if (!a_resistAV) {
        return true; // Treat null resist AV as physical
    }
    const auto fid = a_resistAV->GetFormID();
    return fid == FormID::kDamageResist || fid == FormID::kEnergyResist;
}

float ApplyDTFormula(float a_damage, float a_dt, float a_maxReductionCap) noexcept {
    if (a_damage <= 0.0f) {
        return 0.0f;
    }
    const float minFactor = std::clamp(1.0f - a_maxReductionCap, 0.0f, 1.0f);
    if (a_dt <= 0.0f) {
        return a_damage;
    }
    return std::max(a_damage * minFactor, a_damage - a_dt);
}

// Evaluate DT immediately for predictions (VATS / AI) or non-HitData callers
float EvaluateImmediateFactor(RE::ActorValueInfo* a_resistAV,
                              float a_damage,
                              float a_resist,
                              const RE::HitData* a_hitData) {
    const auto& cfg = GetConfig();
    const float projCount = GetProjectileCount(a_hitData);
    const float perHitDamage = a_damage / projCount;
    if (perHitDamage <= 0.0f) {
        return 0.0f;
    }

    const bool isEnergy = a_resistAV && a_resistAV->GetFormID() == FormID::kEnergyResist;
    float dt = std::max(0.0f, a_resist) * cfg.dtRatio;
    bool intactPA = false;

    if (cfg.locationalArmor && a_hitData && !a_hitData->flags.any(RE::HitData::Flag::kExplosion)) {
        const auto victimRef = a_hitData->target.get();
        if (RE::Actor* victim = victimRef.get()) {
            const auto part = LimbToBodyPart(static_cast<Limb>(a_hitData->damageLimb.underlying()));
            const auto armorRes = EvaluateWornArmor(victim, part, isEnergy, cfg);
            intactPA = armorRes.hasIntactPowerArmor;

            const float actorTotal = a_resistAV ? victim->GetActorValue(*a_resistAV) : a_resist;
            const float baseTotal = (actorTotal > 0.0f) ? actorTotal : a_resist;
            const float apScale = (baseTotal > 0.0f) ? std::clamp(a_resist / baseTotal, 0.0f, 1.0f) : 1.0f;

            const float innate = std::max(0.0f, baseTotal - armorRes.totalWornResist) * apScale;
            const float armor = armorRes.locationalWornResist * apScale;
            dt = innate * cfg.innateDTRatio + armor * cfg.armorDTRatio;
        }
    }

    if (intactPA && cfg.powerArmorNegation && a_hitData && a_hitData->flags.any(RE::HitData::Flag::kPredictDamage)) {
        return 0.0f;
    }

    const float applied = ApplyDTFormula(perHitDamage, dt, cfg.maxReductionCap);
    const float minFactor = std::clamp(1.0f - cfg.maxReductionCap, 0.0f, 1.0f);
    return std::clamp(applied / perHitDamage, minFactor, 1.0f);
}

float HandleHitCalcDamageFactor(RE::ActorValueInfo* a_resistAV,
                                float a_damage,
                                float a_resist,
                                const RE::HitData* a_hitData) {
    const auto& cfg = GetConfig();
    if (!cfg.enable || !IsThresholdResistAV(a_resistAV)) {
        return g_origCalcDamageFactor(a_resistAV, a_damage, a_resist);
    }

    if (a_damage <= 0.0f) {
        return 0.0f;
    }

    const bool isPrediction = !a_hitData || a_hitData->flags.any(RE::HitData::Flag::kPredictDamage) ||
                              a_hitData->flags.any(RE::HitData::Flag::kPredictBaseDamage);

    // Predictions (VATS / AI) and non-HitData callers don't reach Actor::DoHitMe, so resolve immediately
    if (isPrediction || !g_origDoHitMe) {
        return EvaluateImmediateFactor(a_resistAV, a_damage, a_resist, a_hitData);
    }

    // Live hits: defer DT to Actor::DoHitMe where damageLimb and per-pellet HitData values are final
    const auto victimRef = a_hitData->target.get();
    const RE::Actor* victim = victimRef.get();
    if (!victim) {
        return EvaluateImmediateFactor(a_resistAV, a_damage, a_resist, a_hitData);
    }

    const bool isEnergy = a_resistAV && a_resistAV->GetFormID() == FormID::kEnergyResist;
    RecordPendingHit(a_hitData, victim->GetFormID(), isEnergy, a_damage, a_resist);
    return 1.0f;
}

float CalcDamageFactor_GlobalHook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist) {
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, nullptr);
}

float CalcPhysical_Hook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist, RE::HitData* a_hitData) {
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, a_hitData);
}

float CalcTyped_Hook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist, std::uintptr_t a_capture) {
    const auto* hitData =
        a_capture ? *reinterpret_cast<const RE::HitData* const*>(a_capture + Hook::kTypedCaptureHitDataOffset)
                  : nullptr;
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, hitData);
}

void Actor_DoHitMe_Hook(RE::Actor* a_victim, RE::HitData* a_hitData) {
    const auto& cfg = GetConfig();

    if (!cfg.enable || !a_victim || !a_hitData) {
        g_origDoHitMe(a_victim, a_hitData);
        return;
    }

    const auto victimFormID = a_victim->GetFormID();
    const auto limb = static_cast<Limb>(a_hitData->damageLimb.underlying());
    const auto hitPart = LimbToBodyPart(limb);
    const bool isExplosion = a_hitData->flags.any(RE::HitData::Flag::kExplosion);
    const auto res = GetActorResistBreakdown(a_victim, hitPart, cfg);

    PendingHitResist pending{};
    const bool hasPending = ConsumePendingHit(a_hitData, victimFormID, pending);

    const float oldTotal = a_hitData->totalDamage;
    const float healthScale = (oldTotal > 0.0f) ? (a_hitData->healthDamage / oldTotal) : 1.0f;

    bool appliedPD = false;
    float inPD = 0.0f;
    float dtPD = 0.0f;
    float outPD = 0.0f;
    float effInnateDR = res.innateDR;
    float effArmorDR = res.armorDR;

    bool appliedED = false;
    float inED = 0.0f;
    float dtED = 0.0f;
    float outED = 0.0f;
    float effInnateER = res.innateER;
    float effArmorER = res.armorER;

    if (hasPending) {
        if (pending.hasPD) {
            inPD = (a_hitData->resistedPhysicalDamage > 0.0f) ? a_hitData->resistedPhysicalDamage
                                                              : (pending.rawPD / pending.projCount);
            if (inPD > 0.0f) {
                const float baseTotal = (res.totalDR > 0.0f) ? res.totalDR : pending.rawDR;
                const float apScale = (baseTotal > 0.0f) ? std::clamp(pending.rawDR / baseTotal, 0.0f, 1.0f) : 1.0f;
                effInnateDR = res.innateDR * apScale;
                effArmorDR = res.armorDR * apScale;

                dtPD = (cfg.locationalArmor && !isExplosion)
                           ? (effInnateDR * cfg.innateDTRatio + effArmorDR * cfg.armorDTRatio)
                           : (std::max(0.0f, pending.rawDR) * cfg.dtRatio);
                outPD = ApplyDTFormula(inPD, dtPD, cfg.maxReductionCap);
                a_hitData->resistedPhysicalDamage = outPD;
                appliedPD = true;
            }
        }

        if (pending.hasED) {
            const float rawPerHitED = pending.rawED / pending.projCount;
            const bool hasOtherTyped = HasNonEnergyTypedDamage(a_hitData);
            float otherTyped = 0.0f;
            if (!hasOtherTyped && a_hitData->resistedTypedDamage > 0.0f) {
                inED = a_hitData->resistedTypedDamage;
            } else {
                inED = (a_hitData->resistedTypedDamage > 0.0f) ? std::min(a_hitData->resistedTypedDamage, rawPerHitED)
                                                               : rawPerHitED;
                otherTyped = std::max(0.0f, a_hitData->resistedTypedDamage - inED);
            }

            if (inED > 0.0f) {
                const float baseTotal = (res.totalER > 0.0f) ? res.totalER : pending.rawER;
                const float apScale = (baseTotal > 0.0f) ? std::clamp(pending.rawER / baseTotal, 0.0f, 1.0f) : 1.0f;
                effInnateER = res.innateER * apScale;
                effArmorER = res.armorER * apScale;

                dtED = (cfg.locationalArmor && !isExplosion)
                           ? (effInnateER * cfg.innateDTRatio + effArmorER * cfg.armorDTRatio)
                           : (std::max(0.0f, pending.rawER) * cfg.dtRatio);
                outED = ApplyDTFormula(inED, dtED, cfg.maxReductionCap);
                a_hitData->resistedTypedDamage = otherTyped + outED;
                appliedED = true;
            }
        }

        if (appliedPD || appliedED) {
            const float newTotal = a_hitData->resistedPhysicalDamage + a_hitData->resistedTypedDamage;
            if (oldTotal > 0.0f) {
                a_hitData->targetedLimbDamage *= (newTotal / oldTotal);
            }
            a_hitData->totalDamage = newTotal;
            a_hitData->healthDamage = newTotal * healthScale;
        }
    }

    bool paNegated = false;
    if (cfg.locationalArmor && cfg.powerArmorNegation && !isExplosion && res.hasIntactPA &&
        a_hitData->healthDamage > 0.0f) {
        a_hitData->healthDamage = 0.0f;
        paNegated = true;
    }

    std::string victimName;
    float paHealthBefore = 0.0f;
    const float finalHitHealthDmg = a_hitData->healthDamage;
    if (cfg.debugLog) {
        if (const char* name = a_victim->GetDisplayFullName()) {
            victimName = name;
        }
        if (res.hasIntactPA) {
            paHealthBefore = GetPowerArmorHealthAtPart(a_victim, hitPart, cfg);
        }
    }

    g_origDoHitMe(a_victim, a_hitData);

    if (cfg.debugLog) {
        const float paHealthAfter = (paHealthBefore > 0.0f) ? GetPowerArmorHealthAtPart(a_victim, hitPart, cfg) : 0.0f;
        const float paDmg = std::max(0.0f, paHealthBefore - paHealthAfter);

        const char* partLabel = (cfg.locationalArmor && !isExplosion) ? BodyPartName(hitPart) : "Global";
        const char* expTag = isExplosion ? " [EXPLOSION]" : "";
        const char* paTag = paNegated ? " [PA-NEGATE]" : "";

        const auto logHit = [&](const char* a_tag, float a_inDmg, float a_dt, float a_dmt) {
            const float hdmg = paNegated ? 0.0f : (a_dmt * healthScale);
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [{}]DMG={:.2f} "
                         "DT={:.2f} DMT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
                         victimName,
                         victimFormID,
                         effInnateDR,
                         effInnateER,
                         effArmorDR,
                         effArmorER,
                         a_tag,
                         a_inDmg,
                         a_dt,
                         a_dmt,
                         partLabel,
                         healthScale,
                         hdmg,
                         paDmg,
                         expTag,
                         paTag);
        };

        if (appliedPD) {
            logHit("PD", inPD, dtPD, outPD);
        }
        if (appliedED) {
            logHit("ED", inED, dtED, outED);
        }
        if (!appliedPD && !appliedED && finalHitHealthDmg > 0.0f) {
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [Other]DMG={:.2f} "
                         "DT=0.00 DMT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         res.armorDR,
                         res.armorER,
                         finalHitHealthDmg,
                         finalHitHealthDmg,
                         partLabel,
                         healthScale,
                         finalHitHealthDmg,
                         paDmg,
                         expTag,
                         paTag);
        }
    }
}

// Match `mulss xmm0, dword ptr [reg + 0x98]` immediately following a physical CalcDamageFactor call
bool MatchPhysicalCallSite(const std::uint8_t* a_next, int& a_outReg) noexcept {
    if (a_next[0] != 0xF3) {
        return false;
    }
    std::size_t idx = 1;
    int rexB = 0;
    if ((a_next[idx] & 0xF0) == 0x40) {
        rexB = a_next[idx] & 1;
        ++idx;
    }
    if (a_next[idx] != 0x0F || a_next[idx + 1] != 0x59) {
        return false;
    }
    const std::uint8_t modrm = a_next[idx + 2];
    if ((modrm & 0xC0) != 0x80 || (modrm & 0x38) != 0 || (modrm & 0x07) == 4) {
        return false;
    }
    std::int32_t disp = 0;
    std::memcpy(&disp, a_next + idx + 3, sizeof(disp));
    if (disp != Hook::kHitDataPhysicalDamageOffset) {
        return false;
    }
    a_outReg = (rexB << 3) | (modrm & 0x07);
    return true;
}

// Match `mov <dst>, [base + 0x10]` followed by `addss/movss xmm?, [<dst> + 0xA8]` after a typed CalcDamageFactor call
bool MatchTypedCallSite(const std::uint8_t* a_next, int& a_outBaseReg) noexcept {
    for (std::size_t i = 0; i < 0x30; ++i) {
        const std::uint8_t rex = a_next[i];
        if ((rex & 0xFA) != 0x48 || a_next[i + 1] != 0x8B) {
            continue;
        }
        const std::uint8_t modrm = a_next[i + 2];
        if ((modrm & 0xC0) != 0x40 || (modrm & 0x07) == 4 || a_next[i + 3] != Hook::kTypedCaptureHitDataOffset) {
            continue;
        }
        const int dstReg = ((rex & 4) << 1) | ((modrm >> 3) & 7);
        const int baseReg = ((rex & 1) << 3) | (modrm & 7);

        for (std::size_t j = i + 4; j < i + 4 + 0x24; ++j) {
            if (a_next[j] != 0xF3) {
                continue;
            }
            std::size_t k = j + 1;
            int rRexB = 0;
            if ((a_next[k] & 0xF0) == 0x40) {
                rRexB = a_next[k] & 1;
                ++k;
            }
            if (a_next[k] != 0x0F || (a_next[k + 1] != 0x58 && a_next[k + 1] != 0x10)) {
                continue;
            }
            const std::uint8_t addModrm = a_next[k + 2];
            if ((addModrm & 0xC0) != 0x80 || (addModrm & 0x07) == 4) {
                continue;
            }
            const int memReg = (rRexB << 3) | (addModrm & 0x07);
            std::int32_t disp = 0;
            std::memcpy(&disp, a_next + k + 3, sizeof(disp));
            if (memReg == dstReg && disp == Hook::kHitDataResistedTypedDamageOffset) {
                a_outBaseReg = baseReg;
                return true;
            }
        }
    }
    return false;
}

// Allocate a 15-byte trampoline stub: `mov r9, <srcReg>; mov rax, <dstFn>; jmp rax`
std::uintptr_t EmitRegForwardStub(int a_srcReg, std::uintptr_t a_dstFn) {
    auto* buf = static_cast<std::uint8_t*>(F4SE::GetTrampoline().allocate(Hook::kStubSize));
    if (!buf) {
        return 0;
    }
    buf[0] = (a_srcReg >= 8) ? 0x4D : 0x49;
    buf[1] = 0x89;
    buf[2] = static_cast<std::uint8_t>(0xC1 | ((a_srcReg & 7) << 3));
    buf[3] = 0x48;
    buf[4] = 0xB8;
    std::memcpy(buf + 5, &a_dstFn, sizeof(a_dstFn));
    buf[13] = 0xFF;
    buf[14] = 0xE0;
    return reinterpret_cast<std::uintptr_t>(buf);
}

bool InstallHitCallSiteHooks(std::uintptr_t a_calcAddr) {
    const auto base = REL::Module::get().base();
    const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (!dos || dos->e_magic != IMAGE_DOS_SIGNATURE) {
        return false;
    }
    const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(base + dos->e_lfanew);
    if (!nt || nt->Signature != IMAGE_NT_SIGNATURE) {
        return false;
    }

    std::uintptr_t physSite = 0;
    int physReg = -1;
    std::uintptr_t typedSite = 0;
    int typedReg = -1;
    int physMatches = 0;
    int typedMatches = 0;

    const auto* sec = IMAGE_FIRST_SECTION(nt);
    for (std::uint16_t i = 0; i < nt->FileHeader.NumberOfSections; ++i, ++sec) {
        if ((sec->Characteristics & IMAGE_SCN_MEM_EXECUTE) == 0) {
            continue;
        }
        const auto start = base + sec->VirtualAddress;
        const auto size = sec->Misc.VirtualSize;
        const auto* bytes = reinterpret_cast<const std::uint8_t*>(start);
        if (size < 0x60) {
            continue;
        }

        for (std::size_t off = 0; off + 0x60 < size; ++off) {
            if (bytes[off] != Hook::kOpcodeCallRel32) {
                continue;
            }
            std::int32_t rel32 = 0;
            std::memcpy(&rel32, bytes + off + Hook::kCallRel32DispOffset, sizeof(rel32));
            const auto callSite = start + off;
            if (callSite + Hook::kCallRel32Size + rel32 != a_calcAddr) {
                continue;
            }

            const auto* next = bytes + off + Hook::kCallRel32Size;
            int reg = -1;
            if (MatchPhysicalCallSite(next, reg)) {
                physSite = callSite;
                physReg = reg;
                ++physMatches;
            } else if (MatchTypedCallSite(next, reg)) {
                typedSite = callSite;
                typedReg = reg;
                ++typedMatches;
            }
        }
    }

    if (physMatches != 1 || typedMatches != 1) {
        logger::warn("HitData call-site scan found physical={} typed={} (expected 1 each); locational DT degraded.",
                     physMatches,
                     typedMatches);
    }

    auto& trampoline = F4SE::GetTrampoline();
    bool ok = false;

    if (physMatches == 1) {
        if (const auto stub = EmitRegForwardStub(physReg, reinterpret_cast<std::uintptr_t>(&CalcPhysical_Hook))) {
            trampoline.write_call<5>(physSite, stub);
            logger::info(
                "Hooked HitData physical CalcDamageFactor call at +0x{:X} (reg=r{})", physSite - base, physReg);
            ok = true;
        }
    }

    if (typedMatches == 1) {
        if (const auto stub = EmitRegForwardStub(typedReg, reinterpret_cast<std::uintptr_t>(&CalcTyped_Hook))) {
            trampoline.write_call<5>(typedSite, stub);
            logger::info("Hooked HitData typed CalcDamageFactor call at +0x{:X} (reg=r{})", typedSite - base, typedReg);
            ok = true;
        }
    }

    return ok;
}

std::uintptr_t ResolveDoHitMeAddress() {
    if (REL::Module::get().version() == F4SE::RUNTIME_1_10_163) {
        return REL::ID(Hook::kDoHitMe_OG).address();
    }

    const auto caller = REL::ID(Hook::kDoHitMeCaller_NG).address();
    if (!caller) {
        return 0;
    }

    const auto callSite = caller + Hook::kDoHitMeCallOffset_NG;
    const auto opcode = *reinterpret_cast<const std::uint8_t*>(callSite);
    if (opcode != Hook::kOpcodeCallRel32) {
        logger::warn("Unexpected opcode 0x{:02X} at Actor::DoHitMe call site 0x{:X}", opcode, callSite);
        return 0;
    }

    std::int32_t rel32 = 0;
    std::memcpy(&rel32, reinterpret_cast<const void*>(callSite + Hook::kCallRel32DispOffset), sizeof(rel32));
    return callSite + Hook::kCallRel32Size + rel32;
}

bool InstallHook(const char* a_name, std::uintptr_t a_addr, void* a_detour, void** a_orig) {
    auto* target = reinterpret_cast<void*>(a_addr);
    if (const auto status = MH_CreateHook(target, a_detour, a_orig); status != MH_OK) {
        logger::error("MH_CreateHook({}) failed at 0x{:X}: {}", a_name, a_addr, static_cast<int>(status));
        return false;
    }
    if (const auto status = MH_EnableHook(target); status != MH_OK) {
        logger::error("MH_EnableHook({}) failed at 0x{:X}: {}", a_name, a_addr, static_cast<int>(status));
        return false;
    }
    logger::info("Hooked {} at 0x{:X}", a_name, a_addr);
    return true;
}

} // namespace

bool InstallDamageHook() {
    const auto calcAddr = REL::RelocationID(Hook::kCalcDamageFactor_OG, Hook::kCalcDamageFactor_NG).address();
    if (!calcAddr) {
        logger::error("Failed to resolve CombatFormulas::CalcDamageFactor address.");
        return false;
    }

    if (const auto status = MH_Initialize(); status != MH_OK && status != MH_ERROR_ALREADY_INITIALIZED) {
        logger::error("MH_Initialize failed: {}", static_cast<int>(status));
        return false;
    }

    // Hook CombatFormulas::CalcDamageFactor first so g_origCalcDamageFactor is ready for call-site hooks
    if (!InstallHook("CombatFormulas::CalcDamageFactor",
                     calcAddr,
                     reinterpret_cast<void*>(&CalcDamageFactor_GlobalHook),
                     reinterpret_cast<void**>(&g_origCalcDamageFactor))) {
        return false;
    }

    // Scan and patch HitData's physical & typed CalcDamageFactor call sites
    if (!InstallHitCallSiteHooks(calcAddr)) {
        logger::warn("Failed to patch HitData call sites; falling back to global DT.");
    }

    // Hook Actor::DoHitMe to apply exact locational DT (final damageLimb & per-pellet damage), PA negation, and logs
    const auto doHitMeAddr = ResolveDoHitMeAddress();
    if (!doHitMeAddr || !InstallHook("Actor::DoHitMe",
                                     doHitMeAddr,
                                     reinterpret_cast<void*>(&Actor_DoHitMe_Hook),
                                     reinterpret_cast<void**>(&g_origDoHitMe))) {
        logger::warn("Actor::DoHitMe hook unavailable; falling back to immediate DT.");
    }

    return true;
}

} // namespace NDTR
