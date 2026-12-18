#pragma once

#include "config.h"

namespace NDTR {

// Pure inputs to the Damage Threshold calculation (no Fallout 4 engine pointers required).
struct ThresholdInput {
    float incomingDamage{0.0f};   // Per-hit / per-pellet damage before DT
    float innateResist{0.0f};     // Unscaled innate/perk/chem DR or ER
    float armorResist{0.0f};      // Unscaled regular worn armor DR/ER (hit body part, or 6-part avg on explosions)
    float powerArmorResist{0.0f}; // Unscaled Power Armor piece & frame DR/ER (hit body part, or 6-part avg)
    float totalActorResist{0.0f}; // Actor's total sheet DR or ER (before armor-penetration perks)
    float effectiveResist{0.0f};  // Resistance passed by the engine (after armor-penetration perks)
    bool useLocational{true};     // True when bLocationalArmor=1; false for global/non-HitData fallback
    bool isPowerArmorHit{false};  // True when intact/unbreakable PA plating guards the hit (uses PA reduction cap)
};

struct ThresholdResult {
    float armorPen{0.0f};           // Armor-penetration fraction in [0, 1] (0 = none, 0.30 = 30% AP)
    float baseThreshold{0.0f};      // Un-pierced DT before AP
    float effectiveThreshold{0.0f}; // Final DT applied: baseThreshold * (1 - armorPen)
    float damageThrough{0.0f};      // Damage remaining after effective DT and bleed-through floor
};

// Core Fallout: New Vegas-style Damage Threshold curve with configurable bleed-through floor:
//   applied = max(damage * (1 - maxReductionCap), damage - threshold)
[[nodiscard]] float ApplyDamageThreshold(float a_damage, float a_threshold, float a_maxReductionCap) noexcept;

// Full DT evaluation: preserves armor-penetration perk scaling, combines innate + locational armor DT,
// and applies the bleed-through floor.
[[nodiscard]] ThresholdResult EvaluateDamageThreshold(const ThresholdInput& a_input, const Config& a_cfg) noexcept;

} // namespace NDTR
