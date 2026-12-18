#include "damage_hook.h"

#include "armor_eval.h"
#include "callsite_patcher.h"
#include "config.h"
#include "constants.h"
#include "damage_formula.h"

#include <Windows.h>
#include <cmath>
#include <cstdio>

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
        // CalcPhysical_Hook always starts a new HitData::Populate. Never invalidate earlier entries at the same
        // hitDataPtr: AoE explosions reuse one stack HitData across multiple targets before queuing DoHitMe, and
        // subsequent typed calls search newest-first so they still bind cleanly to this newly pushed entry.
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
            // Guard against an abandoned energy-only stack slot from an earlier frame colliding on the same channel;
            // break to allocate a fresh entry without wiping earlier queued AoE hits.
            if (!rec.hasPD && !rec.hasOther && (rec.energySourceMask & a_energyBit) != 0 &&
                (nowMs - rec.timestampMs) > kPendingSameChannelWindowMs) {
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

enum class PendingMatchKind : std::uint8_t {
    kNone = 0,
    kExactPtr = 1,
    kFallbackCopy = 2,
};

PendingMatchKind
ConsumePendingHit(const RE::HitData* a_hitData, std::uint32_t a_victimFormID, PendingHitResist& a_out) {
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
            return PendingMatchKind::kExactPtr;
        }
    }
    for (std::size_t offset = 1; offset <= kPendingRingCapacity; ++offset) {
        const std::size_t idx = (g_pendingCursor + kPendingRingCapacity - offset) % kPendingRingCapacity;
        auto& rec = g_pendingRing[idx];
        if (rec.valid && rec.hitDataPtr == a_hitData && rec.victimFormID == a_victimFormID) {
            a_out = rec;
            rec.valid = false;
            return PendingMatchKind::kExactPtr;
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
            return PendingMatchKind::kFallbackCopy;
        }
    }
    return PendingMatchKind::kNone;
}

std::string FormatHitContextTags(const RE::HitData* a_hitData,
                                 bool a_isExplosion,
                                 bool a_hasUnbreakablePA,
                                 int a_paNegateParts,
                                 bool a_includePATags) {
    std::string tags;
    if (a_isExplosion) {
        tags += " [EXPLOSION]";
    }
    if (a_hitData->flags.any(RE::HitData::Flag::kBash)) {
        tags += " [BASH]";
    } else if (a_hitData->flags.any(RE::HitData::Flag::kMeleeAttack)) {
        tags += " [MELEE]";
    }
    if (a_hitData->flags.any(RE::HitData::Flag::kSneakAttack)) {
        tags += " [SNEAK]";
    }
    if (a_hitData->flags.any(RE::HitData::Flag::kCritical)) {
        tags += " [CRIT]";
    }
    if (a_hitData->flags.any(RE::HitData::Flag::kBlocked)) {
        tags += " [BLOCK]";
    }
    if (a_includePATags) {
        if (a_paNegateParts >= kBodyPartCount) {
            tags += " [PA-NEGATE]";
        } else if (a_paNegateParts > 0) {
            tags += " [PA-NEGATE " + std::to_string(a_paNegateParts) + "/" + std::to_string(kBodyPartCount) + "]";
        } else if (a_hasUnbreakablePA) {
            tags += " [PA-UNBREAKABLE]";
        }
    }
    return tags;
}

std::string FormatHitDamageTypes(const RE::HitData* a_hitData) {
    if (!a_hitData || !a_hitData->damageTypes || a_hitData->damageTypes->empty()) {
        return "none";
    }
    std::string out;
    for (const auto& entry : *a_hitData->damageTypes) {
        if (!entry.first) {
            continue;
        }
        if (!out.empty()) {
            out += ", ";
        }
        char buf[48]{};
        std::snprintf(buf, sizeof(buf), "0x%08X=%.2f", entry.first->GetFormID(), entry.second.f);
        out += buf;
    }
    return out.empty() ? "none" : out;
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
                    input.armorResist = armorRes.averageRegularResist;
                    input.powerArmorResist = armorRes.averagePowerArmorResist;
                    input.isPowerArmorHit = armorRes.hasAnyPowerArmorPlating;
                } else {
                    paNegateFraction = armorRes.hasIntactPowerArmor ? 1.0f : 0.0f;
                    input.armorResist = armorRes.locationalRegularResist;
                    input.powerArmorResist = armorRes.locationalPowerArmorResist;
                    input.isPowerArmorHit = armorRes.hasPowerArmorPlating;
                }

                input.innateResist = std::max(0.0f, actorTotal - armorRes.totalWornResist);
                input.useLocational = true;
            }
        }
    }

    const auto result = EvaluateDamageThreshold(input, cfg);
    const float activeCap = input.isPowerArmorHit ? cfg.powerArmorMaxReductionCap : cfg.maxReductionCap;
    const float minFactor = std::clamp(1.0f - activeCap, 0.0f, 1.0f);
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
    const float effectiveRegDR = isExplosion ? res.avgRegularArmorDR : res.regularArmorDR;
    const float effectiveRegER = isExplosion ? res.avgRegularArmorER : res.regularArmorER;
    const float effectivePADR = isExplosion ? res.avgPowerArmorDR : res.powerArmorDR;
    const float effectivePAER = isExplosion ? res.avgPowerArmorER : res.powerArmorER;
    const bool isPAHit = cfg.locationalArmor && (isExplosion ? res.hasAnyPAPlating : res.hasPAPlating);
    const float logArmorDR =
        cfg.locationalArmor ? (effectiveRegDR + effectivePADR) : std::max(0.0f, res.totalDR - res.innateDR);
    const float logArmorER =
        cfg.locationalArmor ? (effectiveRegER + effectivePAER) : std::max(0.0f, res.totalER - res.innateER);

    PendingHitResist pending{};
    const auto matchKind = ConsumePendingHit(a_hitData, victimFormID, pending);
    const bool hasPending = (matchKind != PendingMatchKind::kNone);

    // Preserve engine multipliers already folded into healthDamage (body part mult, blocking, difficulty, perks).
    // At DoHitMe entry, CalcDamageFactor returned 1.0 for PD/ED/Electrical while non-DT typed damage ran vanilla,
    // so oldTotal (HitData::totalDamage) equals per-hit unresisted PD + ED + vanilla-resisted Other.
    // HitData::resistedPhysicalDamage / resistedTypedDamage hold the *mitigated* (absorbed) amounts, not
    // damage-through.
    const float oldTotal = a_hitData->totalDamage;
    const float rawHitPhys = a_hitData->physicalDamage;
    if (cfg.debugLog && (!std::isfinite(oldTotal) || !std::isfinite(a_hitData->healthDamage))) {
        logger::warn("Non-finite HitData damage on 0x{:08X}: totalDamage={} healthDamage={} flags=0x{:X}",
                     victimFormID,
                     oldTotal,
                     a_hitData->healthDamage,
                     a_hitData->flags.underlying());
    }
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
            pdRes = EvaluateDamageThreshold(ThresholdInput{inPD,
                                                           res.innateDR,
                                                           effectiveRegDR,
                                                           effectivePADR,
                                                           res.totalDR,
                                                           pending.rawDR,
                                                           cfg.locationalArmor,
                                                           isPAHit},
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
            edRes = EvaluateDamageThreshold(ThresholdInput{inED,
                                                           res.innateER,
                                                           effectiveRegER,
                                                           effectivePAER,
                                                           res.totalER,
                                                           effER,
                                                           cfg.locationalArmor,
                                                           isPAHit},
                                            cfg);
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

    // Route unmapped/root body-part hits (kNone=-1, Root=18, COM=19, Pelvis=20, Camera=21, Eye=2) on intact PA
    // to a valid PA body part (Torso=0 / Head=1) so Fallout 4 degrades the plating instead of granting zero wear.
    if (!isExplosion && cfg.locationalArmor && res.hasIntactPA && (appliedPD || appliedED)) {
        switch (limb) {
        case Limb::kNone:
        case Limb::kRoot:
        case Limb::kCOM:
        case Limb::kPelvis:
        case Limb::kCamera:
            a_hitData->damageLimb = static_cast<RE::BGSBodyPartDefs::LIMB_ENUM>(Limb::kTorso);
            break;
        case Limb::kEye:
            a_hitData->damageLimb = static_cast<RE::BGSBodyPartDefs::LIMB_ENUM>(Limb::kHead1);
            break;
        default:
            break;
        }
    }

    // Scale PA durability wear (Actor::DoHitMe degrades PA pieces from totalDamage while using healthDamage for HP
    // and targetedLimbDamage for limb crippling). Vanilla NPC GMST is 3.0x; default Player=2.0 closes most of the gap.
    const bool trackPAHealth = cfg.locationalArmor && (isExplosion ? (res.intactPAPartCount > 0) : res.hasIntactPA);
    if (trackPAHealth && (appliedPD || appliedED)) {
        const float paDmgMult = a_victim->IsPlayerRef() ? cfg.playerPADamageMult : cfg.npcPADamageMult;
        if (paDmgMult != 1.0f) {
            a_hitData->totalDamage *= paDmgMult;
        }
    }

    // Snapshot name, weapon info, and PA durability before DoHitMe executes (in case the hit kills or breaks PA).
    std::string victimName;
    std::string missedDiag;
    const std::uint8_t paHealthMask = isExplosion ? kPartBit_All : PartBit(hitPart);
    float paHealthBefore = 0.0f;
    float suitPAHealthBefore = 0.0f;
    std::array<float, 6> paCondBefore{};
    constexpr std::array<std::uint32_t, 6> kPACondAVs{FormID::kPAHeadCondition,
                                                      FormID::kPATorsoCondition,
                                                      FormID::kPALeftArmCondition,
                                                      FormID::kPARightArmCondition,
                                                      FormID::kPALeftLegCondition,
                                                      FormID::kPARightLegCondition};
    const auto readPAConditions = [&](std::array<float, 6>& a_dst) {
        for (std::size_t i = 0; i < kPACondAVs.size(); ++i) {
            if (const auto* av = RE::TESForm::GetFormByID<RE::ActorValueInfo>(kPACondAVs[i])) {
                a_dst[i] = a_victim->GetActorValue(*av);
            }
        }
    };
    const float finalHitHealthDmg = a_hitData->healthDamage;
    const float finalTotalDmg = a_hitData->totalDamage;
    if (cfg.debugLog) {
        if (const char* name = a_victim->GetDisplayFullName()) {
            victimName = name;
        }
        if (trackPAHealth) {
            paHealthBefore = GetPowerArmorHealthForMask(a_victim, paHealthMask);
            suitPAHealthBefore = isExplosion ? paHealthBefore : GetPowerArmorHealthForMask(a_victim, kPartBit_All);
            readPAConditions(paCondBefore);
        }
        if (!hasPending && (finalHitHealthDmg > 0.0f || oldTotal > 0.0f)) {
            const auto weapID = GetWeaponFormID(a_hitData);
            const auto aggRef = a_hitData->aggressor.get();
            const std::uint32_t aggID = aggRef ? aggRef->GetFormID() : 0u;
            const bool isEnvironmental = aggID == 0u && weapID == 0u && rawHitPhys <= 0.0f &&
                                         (!a_hitData->damageTypes || a_hitData->damageTypes->empty());
            if (!isEnvironmental) {
                const auto weapName = a_hitData->weapon.object ? RE::TESFullName::GetFullName(*a_hitData->weapon.object)
                                                               : std::string_view{};
                const auto dtList = FormatHitDamageTypes(a_hitData);
                char buf[384]{};
                std::snprintf(buf,
                              sizeof(buf),
                              "agg=0x%08X weap=\"%.*s\" (0x%08X) flags=0x%X limb=%d phys=%.2f total=%.2f health=%.2f "
                              "dmgTypes=[%s]",
                              aggID,
                              static_cast<int>(weapName.size()),
                              weapName.data() ? weapName.data() : "",
                              weapID,
                              a_hitData->flags.underlying(),
                              static_cast<std::int32_t>(limb),
                              rawHitPhys,
                              oldTotal,
                              finalHitHealthDmg,
                              dtList.c_str());
                missedDiag = buf;
            }
        }
    }

    g_origDoHitMe(a_victim, a_hitData);

    if (cfg.debugLog) {
        const float paHealthAfter = (paHealthBefore > 0.0f) ? GetPowerArmorHealthForMask(a_victim, paHealthMask) : 0.0f;
        const float paDmg = std::max(0.0f, paHealthBefore - paHealthAfter);

        const char* partLabel = useLocationalPart ? BodyPartName(hitPart) : "Global";
        const auto dtTags = FormatHitContextTags(a_hitData, isExplosion, res.hasUnbreakablePA, paNegateParts, true);
        const auto otherTags = FormatHitContextTags(a_hitData, isExplosion, false, 0, false);

        const auto logHit = [&](const char* a_tag, float a_inDmg, const ThresholdResult& a_tr) {
            const float hdmg = a_tr.damageThrough * limbMod * (1.0f - paNegateFraction);
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [{}]DMG={:.2f} "
                         "DT={:.2f} AP={:.2f} DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}",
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
                         dtTags);
        };

        if (appliedPD) {
            logHit("PD", inPD, pdRes);
        }
        if (appliedED) {
            const auto edTag = FormatEnergyTag(pending.energySourceMask);
            logHit(edTag.c_str(), inED, edRes);
        }
        if (paNegateParts > 0 && paDmg <= 0.001f) {
            const float suitPAHealthAfter =
                (suitPAHealthBefore > 0.0f) ? GetPowerArmorHealthForMask(a_victim, kPartBit_All) : 0.0f;
            const float suitPADmg = std::max(0.0f, suitPAHealthBefore - suitPAHealthAfter);
            std::array<float, 6> paCondAfter{};
            readPAConditions(paCondAfter);
            logger::info("PA-0-wear diag on \"{}\" (0x{:08X}): rawLimb={} part={} totalDmg={:.2f} "
                         "partHP={:.3f}->{:.3f} suitPADMG={:.3f} "
                         "dCond=[H={:.3f} T={:.3f} LA={:.3f} RA={:.3f} LL={:.3f} RL={:.3f}]",
                         victimName,
                         victimFormID,
                         static_cast<std::int32_t>(limb),
                         partLabel,
                         finalTotalDmg,
                         paHealthBefore,
                         paHealthAfter,
                         suitPADmg,
                         paCondBefore[0] - paCondAfter[0],
                         paCondBefore[1] - paCondAfter[1],
                         paCondBefore[2] - paCondAfter[2],
                         paCondBefore[3] - paCondAfter[3],
                         paCondBefore[4] - paCondAfter[4],
                         paCondBefore[5] - paCondAfter[5]);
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
                         otherTags);
        } else if (!appliedPD && !appliedED && finalHitHealthDmg > 0.0f) {
            const float otherIn = (oldTotal > 0.0f) ? oldTotal : finalHitHealthDmg;
            const char* missTag = !hasPending ? " [NO-PENDING]" : "";
            logger::info("A=\"{}\" (0x{:08X}) IDR={:.2f} IER={:.2f} ADR={:.2f} AER={:.2f} [Other]DMG={:.2f} "
                         "DT=0.00 AP=0.00 DMGT={:.2f} [{}]LMB={:.2f} HDMG={:.2f} PADMG={:.2f}{}{}",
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
                         otherTags,
                         missTag);
            if (!missedDiag.empty()) {
                logger::warn("PendingHit miss on \"{}\" (0x{:08X}): {}", victimName, victimFormID, missedDiag);
            }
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
