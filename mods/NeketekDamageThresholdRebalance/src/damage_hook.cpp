#include "damage_hook.h"

#include "armor_eval.h"
#include "callsite_patcher.h"
#include "config.h"
#include "constants.h"
#include "damage_formula.h"

#include <Windows.h>

namespace NDTR {
namespace {

using CalcDamageFactorFn = float (*)(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist);
using DoHitMeFn = void (*)(RE::Actor* a_victim, RE::HitData* a_hitData);

CalcDamageFactorFn g_origCalcDamageFactor = nullptr;
DoHitMeFn g_origDoHitMe = nullptr;

inline constexpr std::size_t kPendingRingCapacity = 128;
inline constexpr std::uint64_t kPendingMergeWindowMs = 50;
inline constexpr std::uint64_t kPendingSameChannelWindowMs = 5;
inline constexpr std::uint64_t kPendingFallbackWindowMs = 250;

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

inline constexpr std::uint8_t kEnergySrc_Energy = 1u << 0;
inline constexpr std::uint8_t kEnergySrc_Electric = 1u << 1;
inline constexpr std::uint8_t kEnergySrc_Fire = 1u << 2;
inline constexpr std::uint8_t kEnergySrc_Cryo = 1u << 3;

struct PendingHitResist {
    bool valid{false};
    const RE::HitData* hitDataPtr{nullptr};
    std::uint32_t victimFormID{0};
    RE::ActorHandle aggressor{};
    std::uint32_t weaponFormID{0};
    std::uint32_t threadId{0};
    std::uint64_t timestampMs{0};
    bool hasPD{false};
    float rawPD{0.0f};
    float rawDR{0.0f};
    bool hasED{false};
    std::uint8_t energySourceMask{0};
    float rawED{0.0f};
    float rawER{0.0f};
    bool hasOther{false};
    float rawOther{0.0f}; // Post-vanilla-resist exotic typed damage (Poison, Radiation, etc.)
};

std::mutex g_pendingMutex;
std::array<PendingHitResist, kPendingRingCapacity> g_pendingRing{};
std::size_t g_pendingCursor = 0;

std::uint32_t GetWeaponFormID(const RE::HitData* a_hitData) noexcept {
    return (a_hitData && a_hitData->weapon.object) ? a_hitData->weapon.object->GetFormID() : 0u;
}

// Returns projectile count for ranged shots; melee, gun bashes, and explosions always deal 1 hit.
float GetProjectileCount(const RE::HitData* a_hitData) noexcept {
    if (!a_hitData || a_hitData->flags.any(RE::HitData::Flag::kBash) ||
        a_hitData->flags.any(RE::HitData::Flag::kMeleeAttack) || a_hitData->flags.any(RE::HitData::Flag::kExplosion)) {
        return 1.0f;
    }
    if (a_hitData->weapon.instanceData) {
        const auto* inst = static_cast<const RE::TESObjectWEAP::InstanceData*>(a_hitData->weapon.instanceData.get());
        if (inst && inst->rangedData && inst->rangedData->numProjectiles > 0) {
            return static_cast<float>(inst->rangedData->numProjectiles);
        }
    }
    if (const auto* weap = a_hitData->weapon.object ? a_hitData->weapon.object->As<RE::TESObjectWEAP>() : nullptr;
        weap && weap->weaponData.rangedData && weap->weaponData.rangedData->numProjectiles > 0) {
        return static_cast<float>(weap->weaponData.rangedData->numProjectiles);
    }
    return 1.0f;
}

// Returns the energy/elemental source bit for a resist AV (0 if non-energy).
std::uint8_t EnergySourceBit(const RE::ActorValueInfo* a_resistAV) noexcept {
    if (!a_resistAV) {
        return 0;
    }
    switch (a_resistAV->GetFormID()) {
    case FormID::kEnergyResist:
        return kEnergySrc_Energy;
    case FormID::kElectricResist:
        return kEnergySrc_Electric;
    case FormID::kFireResist:
        return kEnergySrc_Fire;
    case FormID::kFrostResist:
        return kEnergySrc_Cryo;
    default:
        return 0;
    }
}

std::string FormatEnergyTag(std::uint8_t a_mask) {
    if (a_mask == 0 || a_mask == kEnergySrc_Energy) {
        return "ED";
    }
    std::string out = "ED:";
    auto append = [&](const char* a_name) {
        if (out.size() > 3) {
            out += '+';
        }
        out += a_name;
    };
    if ((a_mask & kEnergySrc_Energy) != 0) {
        append("Energy");
    }
    if ((a_mask & kEnergySrc_Electric) != 0) {
        append("Elec");
    }
    if ((a_mask & kEnergySrc_Fire) != 0) {
        append("Fire");
    }
    if ((a_mask & kEnergySrc_Cryo) != 0) {
        append("Cryo");
    }
    return out;
}

// Elemental resist AVs unused on vanilla weapons/armor that map cleanly onto Energy DT.
bool IsMappedElementalResistAV(const RE::ActorValueInfo* a_resistAV) noexcept {
    const std::uint8_t bit = EnergySourceBit(a_resistAV);
    return bit != 0 && bit != kEnergySrc_Energy;
}

bool IsEnergyResistAV(const RE::ActorValueInfo* a_resistAV) noexcept {
    return EnergySourceBit(a_resistAV) != 0;
}

// Physical (DamageResist) and Energy/Elemental (EnergyResist, ElectricResist, FireResist, FrostResist -> ER) use DT;
// exotic types (Poison, Radiation, etc.) stay on the vanilla damage formula.
bool IsThresholdResistAV(const RE::ActorValueInfo* a_resistAV) noexcept {
    if (!a_resistAV) {
        return true; // Null resist AV defaults to physical
    }
    return a_resistAV->GetFormID() == FormID::kDamageResist || IsEnergyResistAV(a_resistAV);
}

PendingHitResist MakePendingBase(const RE::HitData* a_hitData,
                                 std::uint32_t a_victimFormID,
                                 std::uint32_t a_threadId,
                                 std::uint64_t a_nowMs) noexcept {
    PendingHitResist rec{};
    rec.valid = true;
    rec.hitDataPtr = a_hitData;
    rec.victimFormID = a_victimFormID;
    rec.aggressor = a_hitData->aggressor;
    rec.weaponFormID = GetWeaponFormID(a_hitData);
    rec.threadId = a_threadId;
    rec.timestampMs = a_nowMs;
    return rec;
}

void RecordPendingThreshold(const RE::HitData* a_hitData,
                            std::uint32_t a_victimFormID,
                            bool a_isTypedCall,
                            std::uint8_t a_energyBit,
                            float a_rawDamage,
                            float a_rawResist) {
    if (!a_hitData || a_victimFormID == 0u) {
        return;
    }
    const bool isEnergy = (a_energyBit != 0);
    const bool isRealER = (a_energyBit == kEnergySrc_Energy);
    const std::uint32_t tid = GetCurrentThreadId();
    const std::uint64_t nowMs = GetTickCount64();

    std::scoped_lock lock(g_pendingMutex);

    if (!a_isTypedCall) {
        // CalcPhysical_Hook always starts a new HitData::Populate; invalidate any stale abandoned stack slot first
        // so an earlier aborted hit at the same stack address cannot bleed ED/Other into this hit.
        for (auto& rec : g_pendingRing) {
            if (rec.valid && rec.hitDataPtr == a_hitData && rec.threadId == tid) {
                rec.valid = false;
            }
        }
        auto rec = MakePendingBase(a_hitData, a_victimFormID, tid, nowMs);
        rec.hasPD = true;
        rec.rawPD = a_rawDamage;
        rec.rawDR = a_rawResist;
        g_pendingRing[g_pendingCursor] = rec;
        g_pendingCursor = (g_pendingCursor + 1) % kPendingRingCapacity;
        return;
    }

    // Typed call (dtEnergy/Elemental, or dtPhysical in DAMA): merge with an in-flight HitData on the same thread.
    for (std::size_t offset = 1; offset <= 8; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (!rec.valid || rec.hitDataPtr != a_hitData || rec.victimFormID != a_victimFormID || rec.threadId != tid) {
            continue;
        }
        if (nowMs - rec.timestampMs > kPendingMergeWindowMs) {
            continue;
        }
        if (isEnergy) {
            // Guard against an abandoned energy-only stack slot from an earlier frame colliding on the same channel.
            if (!rec.hasPD && !rec.hasOther && (rec.energySourceMask & a_energyBit) != 0 &&
                (nowMs - rec.timestampMs) > kPendingSameChannelWindowMs) {
                rec.valid = false;
                break;
            }
            const bool hadRealER = (rec.energySourceMask & kEnergySrc_Energy) != 0;
            rec.hasED = true;
            rec.energySourceMask |= a_energyBit;
            rec.rawED += a_rawDamage;
            if (isRealER || !hadRealER) {
                rec.rawER = a_rawResist;
            }
        } else {
            // Typed dtPhysical (0x00060A87) inside DAMA accumulates into PD without clobbering main physical DR/AP.
            if (!rec.hasPD) {
                rec.rawDR = a_rawResist;
            }
            rec.hasPD = true;
            rec.rawPD += a_rawDamage;
        }
        return;
    }

    auto rec = MakePendingBase(a_hitData, a_victimFormID, tid, nowMs);
    if (isEnergy) {
        rec.hasED = true;
        rec.energySourceMask = a_energyBit;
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

void RecordPendingOther(const RE::HitData* a_hitData, std::uint32_t a_victimFormID, float a_resistedOtherDamage) {
    if (!a_hitData || a_victimFormID == 0u) {
        return;
    }
    const std::uint32_t tid = GetCurrentThreadId();
    const std::uint64_t nowMs = GetTickCount64();

    std::scoped_lock lock(g_pendingMutex);
    for (std::size_t offset = 1; offset <= 8; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID && rec.threadId == tid &&
            (nowMs - rec.timestampMs) <= kPendingMergeWindowMs) {
            rec.hasOther = true;
            rec.rawOther += std::max(0.0f, a_resistedOtherDamage);
            return;
        }
    }

    auto rec = MakePendingBase(a_hitData, a_victimFormID, tid, nowMs);
    rec.hasOther = true;
    rec.rawOther = std::max(0.0f, a_resistedOtherDamage);
    g_pendingRing[g_pendingCursor] = rec;
    g_pendingCursor = (g_pendingCursor + 1) % kPendingRingCapacity;
}

bool ConsumePendingHit(const RE::HitData* a_hitData, std::uint32_t a_victimFormID, PendingHitResist& a_out) {
    const std::uint32_t tid = GetCurrentThreadId();
    const std::uint64_t nowMs = GetTickCount64();
    const auto weaponFormID = GetWeaponFormID(a_hitData);

    std::scoped_lock lock(g_pendingMutex);
    // Pass 1: exact HitData pointer match (same thread first, then any thread)
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID && rec.threadId == tid) {
            a_out = rec;
            rec.valid = false;
            return true;
        }
    }
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID) {
            a_out = rec;
            rec.valid = false;
            return true;
        }
    }
    // Pass 2: tight fallback when HitData is copied by value between Populate and DoHitMe
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.victimFormID == a_victimFormID && rec.aggressor == a_hitData->aggressor &&
            rec.weaponFormID == weaponFormID && (nowMs - rec.timestampMs) <= kPendingFallbackWindowMs) {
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

    const bool isMappedElemental = IsMappedElementalResistAV(a_resistAV);
    const bool isEnergy = IsEnergyResistAV(a_resistAV);
    const bool isExplosion = a_hitData && a_hitData->flags.any(RE::HitData::Flag::kExplosion);
    float paNegateFraction = 0.0f;

    const RE::ActorValueInfo* lookupAV =
        isMappedElemental ? RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kEnergyResist) : a_resistAV;

    ThresholdInput input{};
    input.incomingDamage = perHitDamage;
    input.effectiveResist = a_resist;
    input.useLocational = false;

    if (a_hitData) {
        const auto victimRef = a_hitData->target.get();
        if (RE::Actor* victim = victimRef.get()) {
            const float actorTotal = lookupAV ? std::max(0.0f, victim->GetActorValue(*lookupAV)) : a_resist;
            input.totalActorResist = actorTotal;
            // Electric/Fire/Frost resist AVs are unused on vanilla armor; substitute EnergyResist to avoid bogus 100%
            // AP.
            if (isMappedElemental) {
                input.effectiveResist = actorTotal;
            }
            if (cfg.locationalArmor) {
                const auto part = LimbToBodyPart(static_cast<Limb>(a_hitData->damageLimb.underlying()));
                const auto armorRes = EvaluateWornArmor(victim, part, isEnergy, cfg);
                if (isExplosion) {
                    const int intactParts = std::min(std::popcount(armorRes.intactPAPartsMask), kBodyPartCount);
                    paNegateFraction = static_cast<float>(intactParts) / static_cast<float>(kBodyPartCount);
                    input.armorResist = armorRes.averageWornResist;
                } else {
                    paNegateFraction = armorRes.hasIntactPowerArmor ? 1.0f : 0.0f;
                    input.armorResist = armorRes.locationalWornResist;
                }

                input.innateResist = std::max(0.0f, actorTotal - armorRes.totalWornResist);
                input.useLocational = true;
            }
        }
    }

    const auto result = EvaluateDamageThreshold(input, cfg);
    const float minFactor = std::clamp(1.0f - cfg.maxReductionCap, 0.0f, 1.0f);
    const float factor = std::clamp(result.damageThrough / perHitDamage, minFactor, 1.0f);

    if (paNegateFraction > 0.0f && cfg.powerArmorNegation && a_hitData &&
        a_hitData->flags.any(RE::HitData::Flag::kPredictDamage)) {
        return factor * (1.0f - paNegateFraction);
    }

    return factor;
}

float HandleHitCalcDamageFactor(
    RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist, const RE::HitData* a_hitData, bool a_isTypedCall) {
    const auto& cfg = GetConfig();
    if (!cfg.enable) {
        return g_origCalcDamageFactor(a_resistAV, a_damage, a_resist);
    }
    if (!IsThresholdResistAV(a_resistAV)) {
        const float factor = g_origCalcDamageFactor(a_resistAV, a_damage, a_resist);
        // Capture post-vanilla-resist exotic damage (Poison/Radiation) on live HitData so hybrid and pure-exotic
        // hits split accurately with sneak/crit/range multipliers and never collide in Pass-2 fallback.
        if (a_isTypedCall && a_hitData && g_origDoHitMe && a_damage > 0.0f &&
            !a_hitData->flags.any(RE::HitData::Flag::kPredictDamage) &&
            !a_hitData->flags.any(RE::HitData::Flag::kPredictBaseDamage)) {
            if (const auto victimRef = a_hitData->target.get(); const RE::Actor* victim = victimRef.get()) {
                RecordPendingOther(a_hitData, victim->GetFormID(), a_damage * factor);
            }
        }
        return factor;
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

    RecordPendingThreshold(
        a_hitData, victim->GetFormID(), a_isTypedCall, EnergySourceBit(a_resistAV), a_damage, a_resist);
    return 1.0f;
}

float CalcDamageFactor_GlobalHook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist) {
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, nullptr, false);
}

float CalcPhysical_Hook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist, RE::HitData* a_hitData) {
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, a_hitData, false);
}

float CalcTyped_Hook(RE::ActorValueInfo* a_resistAV, float a_damage, float a_resist, std::uintptr_t a_capture) {
    const auto* hitData =
        a_capture ? *reinterpret_cast<const RE::HitData* const*>(a_capture + Hook::kTypedCaptureHitDataOffset)
                  : nullptr;
    return HandleHitCalcDamageFactor(a_resistAV, a_damage, a_resist, hitData, true);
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
    const bool useLocationalPart = cfg.locationalArmor && !isExplosion;
    const auto res = GetActorResistBreakdown(a_victim, hitPart, cfg);
    // Single-limb hits use the hit body part's worn armor; explosions average worn armor across all 6 body parts.
    const float effectiveArmorDR = isExplosion ? res.avgArmorDR : res.armorDR;
    const float effectiveArmorER = isExplosion ? res.avgArmorER : res.armorER;
    const float logArmorDR = cfg.locationalArmor ? effectiveArmorDR : std::max(0.0f, res.totalDR - res.innateDR);
    const float logArmorER = cfg.locationalArmor ? effectiveArmorER : std::max(0.0f, res.totalER - res.innateER);

    PendingHitResist pending{};
    const bool hasPending = ConsumePendingHit(a_hitData, victimFormID, pending);

    // Preserve engine multipliers already folded into healthDamage (body part mult, blocking, difficulty, perks).
    // At DoHitMe entry, CalcDamageFactor returned 1.0 for PD/ED/Electrical while non-DT typed damage ran vanilla,
    // so oldTotal (HitData::totalDamage) equals per-hit unresisted PD + ED + vanilla-resisted Other.
    // HitData::resistedPhysicalDamage / resistedTypedDamage hold the *mitigated* (absorbed) amounts, not
    // damage-through.
    const float oldTotal = a_hitData->totalDamage;
    const float limbMod = (oldTotal > 0.0f) ? (a_hitData->healthDamage / oldTotal) : 1.0f;
    const float preResPD = a_hitData->resistedPhysicalDamage;
    const float preResTyped = a_hitData->resistedTypedDamage;

    bool appliedPD = false;
    float inPD = 0.0f;
    ThresholdResult pdRes{};

    bool appliedED = false;
    float inED = 0.0f;
    ThresholdResult edRes{};
    float otherTyped = 0.0f;

    float outPD = 0.0f;
    float outED = 0.0f;

    if (hasPending && oldTotal > 0.0f) {
        const float rawPD = pending.hasPD ? std::max(0.0f, pending.rawPD) : 0.0f;
        const float rawED = pending.hasED ? std::max(0.0f, pending.rawED) : 0.0f;
        const float rawOther = pending.hasOther ? std::max(0.0f, pending.rawOther) : 0.0f;
        const float rawSum = rawPD + rawED + rawOther;
        if (rawSum > 0.0f) {
            inPD = oldTotal * (rawPD / rawSum);
            inED = oldTotal * (rawED / rawSum);
            otherTyped = oldTotal * (rawOther / rawSum);
        } else {
            otherTyped = oldTotal;
        }

        if (pending.hasPD && inPD > 0.0f) {
            pdRes = EvaluateDamageThreshold(
                ThresholdInput{inPD, res.innateDR, effectiveArmorDR, res.totalDR, pending.rawDR, cfg.locationalArmor},
                cfg);
            a_hitData->resistedPhysicalDamage = preResPD + std::max(0.0f, inPD - pdRes.damageThrough);
            appliedPD = true;
        }

        if (pending.hasED && inED > 0.0f) {
            // Mapped elemental types (dtElectrical/dtFire/dtCryo) have 0 resist on vanilla armor; substitute totalER
            // and fall back to the hit's physical AP scale (if present) so piercing weapons pierce ER consistently.
            const bool hasRealER = (pending.energySourceMask & kEnergySrc_Energy) != 0;
            float effER = pending.rawER;
            if (!hasRealER) {
                const float physApScale =
                    (pending.hasPD && res.totalDR > 0.0f) ? std::clamp(pending.rawDR / res.totalDR, 0.0f, 1.0f) : 1.0f;
                effER = res.totalER * physApScale;
            }
            edRes = EvaluateDamageThreshold(
                ThresholdInput{inED, res.innateER, effectiveArmorER, res.totalER, effER, cfg.locationalArmor}, cfg);
            a_hitData->resistedTypedDamage = preResTyped + std::max(0.0f, inED - edRes.damageThrough);
            appliedED = true;
        }

        outPD = appliedPD ? pdRes.damageThrough : inPD;
        outED = appliedED ? edRes.damageThrough : inED;

        if (appliedPD || appliedED) {
            const float newTotal = outPD + outED + otherTyped;
            a_hitData->targetedLimbDamage *= (newTotal / oldTotal);
            a_hitData->totalDamage = newTotal;
            a_hitData->healthDamage = newTotal * limbMod;
        }
    }

    // Power Armor health negation applies to Physical/Energy (DT-governed) damage while keeping totalDamage intact so
    // pieces still degrade. Exotic channels (Poison/Radiation) stay governed by vanilla resistances.
    // Single-limb hits negate 100% when an intact breakable PA piece guards the hit part; explosions negate
    // proportionally to intact breakable PA coverage across all 6 body parts (6/6 = 100%, 5/6 = 83.3%, etc.).
    float paNegateFraction = 0.0f;
    int paNegateParts = 0;
    const float dtHealthDmg = (outPD + outED) * limbMod;
    if (cfg.locationalArmor && cfg.powerArmorNegation && (appliedPD || appliedED) && dtHealthDmg > 0.0f) {
        if (isExplosion) {
            if (res.intactPAPartCount > 0) {
                paNegateParts = std::min(res.intactPAPartCount, kBodyPartCount);
                paNegateFraction = static_cast<float>(paNegateParts) / static_cast<float>(kBodyPartCount);
            }
        } else if (res.hasIntactPA) {
            paNegateParts = kBodyPartCount;
            paNegateFraction = 1.0f;
        }

        if (paNegateParts > 0) {
            const float negatedDtHealth =
                (paNegateParts >= kBodyPartCount) ? 0.0f : (dtHealthDmg * (1.0f - paNegateFraction));
            a_hitData->healthDamage = negatedDtHealth + (otherTyped * limbMod);
        }
    }

    // Snapshot name and PA piece durability before DoHitMe executes (in case the hit kills the actor or breaks PA).
    std::string victimName;
    const std::uint8_t paHealthMask = isExplosion ? kPartBit_All : PartBit(hitPart);
    const bool trackPAHealth = isExplosion ? (res.intactPAPartCount > 0) : res.hasIntactPA;
    float paHealthBefore = 0.0f;
    const float finalHitHealthDmg = a_hitData->healthDamage;
    if (cfg.debugLog) {
        if (const char* name = a_victim->GetDisplayFullName()) {
            victimName = name;
        }
        if (trackPAHealth) {
            paHealthBefore = GetPowerArmorHealthForMask(a_victim, paHealthMask);
        }
    }

    g_origDoHitMe(a_victim, a_hitData);

    if (cfg.debugLog) {
        const float paHealthAfter = (paHealthBefore > 0.0f) ? GetPowerArmorHealthForMask(a_victim, paHealthMask) : 0.0f;
        const float paDmg = std::max(0.0f, paHealthBefore - paHealthAfter);

        const char* partLabel = useLocationalPart ? BodyPartName(hitPart) : "Global";
        const char* expTag = isExplosion ? " [EXPLOSION]" : "";
        std::string paTag;
        if (paNegateParts >= kBodyPartCount) {
            paTag = " [PA-NEGATE]";
        } else if (paNegateParts > 0) {
            paTag = " [PA-NEGATE " + std::to_string(paNegateParts) + "/" + std::to_string(kBodyPartCount) + "]";
        }

        const auto logHit = [&](const char* a_tag, float a_inDmg, const ThresholdResult& a_tr) {
            const float hdmg = a_tr.damageThrough * limbMod * (1.0f - paNegateFraction);
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [{}]DMG={:.2f} "
                         "DT={:.2f} AP={:.2f} DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         logArmorDR,
                         logArmorER,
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
            const auto edTag = FormatEnergyTag(pending.energySourceMask);
            logHit(edTag.c_str(), inED, edRes);
        }
        if (otherTyped > 0.005f) {
            const float otherHdmg = otherTyped * limbMod;
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [Other]DMG={:.2f} "
                         "DT=0.00 AP=0.00 DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         logArmorDR,
                         logArmorER,
                         otherTyped,
                         otherTyped,
                         partLabel,
                         limbMod,
                         otherHdmg,
                         paDmg,
                         expTag);
        } else if (!appliedPD && !appliedED && finalHitHealthDmg > 0.0f) {
            const float otherIn = (oldTotal > 0.0f) ? oldTotal : finalHitHealthDmg;
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [Other]DMG={:.2f} "
                         "DT=0.00 AP=0.00 DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}",
                         victimName,
                         victimFormID,
                         res.innateDR,
                         res.innateER,
                         logArmorDR,
                         logArmorER,
                         otherIn,
                         otherIn,
                         partLabel,
                         limbMod,
                         finalHitHealthDmg,
                         paDmg,
                         expTag);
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
