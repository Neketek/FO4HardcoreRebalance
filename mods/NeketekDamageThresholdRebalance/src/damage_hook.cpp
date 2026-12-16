#include "damage_hook.h"

#include "armor_eval.h"
#include "callsite_patcher.h"
#include "config.h"
#include "constants.h"
#include "damage_formula.h"

namespace NDTR {
namespace {

using CalcDamageFactorFn = float (*)(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist);
using DoHitMeFn = void (*)(RE::Actor* a_victim, RE::HitData* a_hitData);

CalcDamageFactorFn g_origCalcDamageFactor = nullptr;
DoHitMeFn g_origDoHitMe = nullptr;

inline constexpr std::size_t kPendingRingCapacity = 128;

// ============================================================================
// Two-Stage Live Hit Pipeline
// ----------------------------------------------------------------------------
// During HitData::Populate, Fallout 4 calls CombatFormulas::CalcDamageFactor
// BEFORE two critical values are finalized on projectiles/beams:
//   1. HitData::damageLimb is still -1 (kNone) until after CalcDamageFactor.
//   2. Multi-projectile weapons (shotguns, beam splitters) pass the full
//      un-split weapon damage into CalcDamageFactor and divide by numProjectiles
//      only afterward.
//
// Therefore, for live hits we capture the engine's raw inputs (including perks,
// sneak/crit bonuses, and AP-reduced resistance), return 1.0f from DR/ER
// CalcDamageFactor, and apply exact locational per-pellet DT inside
// Actor::DoHitMe where both damageLimb and per-pellet HitData totals are final.
//
// Prediction calls (VATS preview, AI weapon scoring) never reach Actor::DoHitMe,
// so they evaluate DT immediately via EvaluateImmediateFactor.
// ============================================================================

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

// Returns projectile count for ranged shots; melee, gun bashes, and explosions always deal 1 hit.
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

// Only Physical (DamageResist) and Energy (EnergyResist) use DT; Rad/Poison/etc. stay vanilla.
bool IsThresholdResistAV(const RE::ActorValueInfo* a_resistAV) noexcept {
    if (!a_resistAV) {
        return true; // Null resist AV defaults to physical
    }
    const auto fid = a_resistAV->GetFormID();
    return fid == FormID::kDamageResist || fid == FormID::kEnergyResist;
}

void RecordPendingHit(
    const RE::HitData* a_hitData, std::uint32_t a_victimFormID, bool a_isEnergy, float a_rawDamage, float a_rawResist) {
    if (!a_hitData || a_victimFormID == 0u) {
        return;
    }
    const float projCount = GetProjectileCount(a_hitData);

    std::scoped_lock lock(g_pendingMutex);
    // Merge PD + ED calls belonging to the same in-flight HitData (e.g. plasma weapons).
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
    // Pass 2: victim fallback when HitData is copied by value between Populate and DoHitMe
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

// Immediate DT path used for VATS damage previews, AI weapon evaluation, and non-HitData callers.
float EvaluateImmediateFactor(RE::ActorValueInfo* a_resistAV,
                              float a_damage,
                              float a_resist,
                              const RE::HitData* a_hitData) {
    const auto& cfg = GetConfig();
    const float perHitDamage = a_damage / GetProjectileCount(a_hitData);
    if (perHitDamage <= 0.0f) {
        return 0.0f;
    }

    const bool isEnergy = a_resistAV && a_resistAV->GetFormID() == FormID::kEnergyResist;
    const bool isExplosion = a_hitData && a_hitData->flags.any(RE::HitData::Flag::kExplosion);
    bool intactPA = false;

    ThresholdInput input{};
    input.incomingDamage = perHitDamage;
    input.effectiveResist = a_resist;
    input.useLocational = false;

    if (cfg.locationalArmor && a_hitData && !isExplosion) {
        const auto victimRef = a_hitData->target.get();
        if (RE::Actor* victim = victimRef.get()) {
            const auto part = LimbToBodyPart(static_cast<Limb>(a_hitData->damageLimb.underlying()));
            const auto armorRes = EvaluateWornArmor(victim, part, isEnergy, cfg);
            intactPA = armorRes.hasIntactPowerArmor;

            const float actorTotal = a_resistAV ? victim->GetActorValue(*a_resistAV) : a_resist;
            input.totalActorResist = actorTotal;
            input.innateResist = std::max(0.0f, actorTotal - armorRes.totalWornResist);
            input.armorResist = armorRes.locationalWornResist;
            input.useLocational = true;
        }
    }

    if (intactPA && cfg.powerArmorNegation && a_hitData && a_hitData->flags.any(RE::HitData::Flag::kPredictDamage)) {
        return 0.0f;
    }

    const auto result = EvaluateDamageThreshold(input, cfg);
    const float minFactor = std::clamp(1.0f - cfg.maxReductionCap, 0.0f, 1.0f);
    return std::clamp(result.damageThrough / perHitDamage, minFactor, 1.0f);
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

    if (isPrediction || !g_origDoHitMe) {
        return EvaluateImmediateFactor(a_resistAV, a_damage, a_resist, a_hitData);
    }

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
    const bool useLocational = cfg.locationalArmor && !isExplosion;
    const auto res = GetActorResistBreakdown(a_victim, hitPart, cfg);

    PendingHitResist pending{};
    const bool hasPending = ConsumePendingHit(a_hitData, victimFormID, pending);

    // Preserve engine multipliers already folded into healthDamage (body part mult, blocking, difficulty, perks).
    const float oldTotal = a_hitData->totalDamage;
    const float limbMod = (oldTotal > 0.0f) ? (a_hitData->healthDamage / oldTotal) : 1.0f;

    bool appliedPD = false;
    float inPD = 0.0f;
    ThresholdResult pdRes{};

    bool appliedED = false;
    float inED = 0.0f;
    ThresholdResult edRes{};

    if (hasPending) {
        if (pending.hasPD) {
            inPD = (a_hitData->resistedPhysicalDamage > 0.0f) ? a_hitData->resistedPhysicalDamage
                                                              : (pending.rawPD / pending.projCount);
            if (inPD > 0.0f) {
                pdRes = EvaluateDamageThreshold(
                    ThresholdInput{inPD, res.innateDR, res.armorDR, res.totalDR, pending.rawDR, useLocational}, cfg);
                a_hitData->resistedPhysicalDamage = pdRes.damageThrough;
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
                edRes = EvaluateDamageThreshold(
                    ThresholdInput{inED, res.innateER, res.armorER, res.totalER, pending.rawER, useLocational}, cfg);
                a_hitData->resistedTypedDamage = otherTyped + edRes.damageThrough;
                appliedED = true;
            }
        }

        if (appliedPD || appliedED) {
            const float newTotal = a_hitData->resistedPhysicalDamage + a_hitData->resistedTypedDamage;
            if (oldTotal > 0.0f) {
                a_hitData->targetedLimbDamage *= (newTotal / oldTotal);
            }
            a_hitData->totalDamage = newTotal;
            a_hitData->healthDamage = newTotal * limbMod;
        }
    }

    // Power Armor health negation: zero wearer HP damage while keeping totalDamage intact so pieces still degrade.
    bool paNegated = false;
    if (useLocational && cfg.powerArmorNegation && res.hasIntactPA && a_hitData->healthDamage > 0.0f) {
        a_hitData->healthDamage = 0.0f;
        paNegated = true;
    }

    // Snapshot name and PA piece durability before DoHitMe executes (in case the hit kills the actor or breaks PA).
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

        const char* partLabel = useLocational ? BodyPartName(hitPart) : "Global";
        const char* expTag = isExplosion ? " [EXPLOSION]" : "";
        const char* paTag = paNegated ? " [PA-NEGATE]" : "";

        const auto logHit = [&](const char* a_tag, float a_inDmg, const ThresholdResult& a_tr) {
            const float hdmg = paNegated ? 0.0f : (a_tr.damageThrough * limbMod);
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [{}]DMG={:.2f} "
                         "DT={:.2f} AP={:.2f} DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         res.armorDR,
                         res.armorER,
                         a_tag,
                         a_inDmg,
                         a_tr.baseThreshold,
                         a_tr.armorPen,
                         a_tr.damageThrough,
                         partLabel,
                         limbMod,
                         hdmg,
                         paDmg,
                         expTag,
                         paTag);
        };

        if (appliedPD) {
            logHit("PD", inPD, pdRes);
        }
        if (appliedED) {
            logHit("ED", inED, edRes);
        }
        if (!appliedPD && !appliedED && finalHitHealthDmg > 0.0f) {
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [Other]DMG={:.2f} "
                         "DT=0.00 AP=0.00 DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         res.armorDR,
                         res.armorER,
                         finalHitHealthDmg,
                         finalHitHealthDmg,
                         partLabel,
                         limbMod,
                         finalHitHealthDmg,
                         paDmg,
                         expTag,
                         paTag);
        }
    }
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

    // Hook CombatFormulas::CalcDamageFactor first so g_origCalcDamageFactor is ready for call-site hooks.
    if (!InstallMinHook("CombatFormulas::CalcDamageFactor",
                        calcAddr,
                        reinterpret_cast<void*>(&CalcDamageFactor_GlobalHook),
                        reinterpret_cast<void**>(&g_origCalcDamageFactor))) {
        return false;
    }

    // Patch HitData's physical & typed CalcDamageFactor call sites (version-agnostic PE scan).
    if (!InstallHitCallSiteHooks(calcAddr,
                                 reinterpret_cast<std::uintptr_t>(&CalcPhysical_Hook),
                                 reinterpret_cast<std::uintptr_t>(&CalcTyped_Hook))) {
        logger::warn("Failed to patch HitData call sites; falling back to global DT.");
    }

    // Hook Actor::DoHitMe to apply exact locational per-pellet DT, PA negation, and real-hit debug logs.
    const auto doHitMeAddr = ResolveDoHitMeAddress();
    if (!doHitMeAddr || !InstallMinHook("Actor::DoHitMe",
                                        doHitMeAddr,
                                        reinterpret_cast<void*>(&Actor_DoHitMe_Hook),
                                        reinterpret_cast<void**>(&g_origDoHitMe))) {
        logger::warn("Actor::DoHitMe hook unavailable; falling back to immediate DT.");
    }

    return true;
}

} // namespace NDTR
