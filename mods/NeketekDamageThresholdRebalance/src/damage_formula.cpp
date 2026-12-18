#include "damage_formula.h"

namespace NDTR {

// ============================================================================
// Damage Threshold Formula
// ----------------------------------------------------------------------------
// Pure math lives here so balance changes never touch hook or engine code.
//
//   1. Armor penetration (preserves Rifleman / Big Leagues / Iron Fist / etc.):
//        ap = 1 - clamp(effectiveResist / totalActorResist, 0, 1)
//
//   2. Damage Threshold:
//        Locational / Explosion: baseDT = innate * fInnateDTRatio
//                                       + armor * fArmorDTRatio
//                                       + powerArmor * fPowerArmorDTRatio
//        Global fallback:        baseDT = totalActorResist * fDTRatio
//        Effective DT:           DT     = baseDT * (1 - ap)
//
//   3. Applied damage (with bleed-through floor so hits never hit 0 via DT):
//        cap           = isPowerArmorHit ? fPowerArmorMaxReductionCap : fMaxReductionCap
//        minFactor     = clamp(1 - cap, 0, 1)
//        damageThrough = max(incomingDamage * minFactor, incomingDamage - DT)
// ============================================================================

float ApplyDamageThreshold(float a_damage, float a_threshold, float a_maxReductionCap) noexcept {
    if (a_damage <= 0.0f) {
        return 0.0f;
    }
    if (a_threshold <= 0.0f) {
        return a_damage;
    }

    const float minFactor = std::clamp(1.0f - a_maxReductionCap, 0.0f, 1.0f);
    return std::max(a_damage * minFactor, a_damage - a_threshold);
}

ThresholdResult EvaluateDamageThreshold(const ThresholdInput& a_input, const Config& a_cfg) noexcept {
    ThresholdResult out{};

    const float baseTotal = (a_input.totalActorResist > 0.0f) ? a_input.totalActorResist : a_input.effectiveResist;
    const float apScale = (baseTotal > 0.0f) ? std::clamp(a_input.effectiveResist / baseTotal, 0.0f, 1.0f) : 1.0f;
    out.armorPen = 1.0f - apScale;

    if (a_input.useLocational) {
        out.baseThreshold = std::max(0.0f, a_input.innateResist) * a_cfg.innateDTRatio +
                            std::max(0.0f, a_input.armorResist) * a_cfg.armorDTRatio +
                            std::max(0.0f, a_input.powerArmorResist) * a_cfg.powerArmorDTRatio;
    } else {
        out.baseThreshold = std::max(0.0f, baseTotal) * a_cfg.dtRatio;
    }

    const float cap = a_input.isPowerArmorHit ? a_cfg.powerArmorMaxReductionCap : a_cfg.maxReductionCap;
    out.effectiveThreshold = out.baseThreshold * (1.0f - out.armorPen);
    out.damageThrough = ApplyDamageThreshold(a_input.incomingDamage, out.effectiveThreshold, cap);
    return out;
}

} // namespace NDTR
