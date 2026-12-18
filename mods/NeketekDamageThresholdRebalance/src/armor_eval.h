#pragma once

#include "config.h"
#include "constants.h"

namespace NDTR {

struct LocationalArmorResult {
    float totalWornResist{0.0f};            // Sum of all equipped non-broken armor DR/ER across the actor
    float locationalRegularResist{0.0f};    // Regular worn armor DR/ER guarding the hit part (split if enabled)
    float locationalPowerArmorResist{0.0f}; // Power Armor piece & frame DR/ER guarding the hit part
    float averageRegularResist{0.0f};       // Mean regular worn armor DR/ER across all 6 combat body parts
    float averagePowerArmorResist{0.0f};    // Mean Power Armor DR/ER across all 6 combat body parts (explosions)
    bool hasIntactPowerArmor{false};        // True if an intact, breakable Power Armor piece covers the hit part
    bool hasPowerArmorPlating{false};       // True if intact breakable or unbreakable PA plating covers the hit part
    bool hasAnyPowerArmorPlating{false};    // True if intact breakable or unbreakable PA plating covers any part
    std::uint8_t intactPAPartsMask{0};      // 6-bit mask of body parts covered by intact, breakable PA pieces
};

struct ActorResistBreakdown {
    float totalDR{0.0f};
    float totalER{0.0f};
    float innateDR{0.0f};
    float innateER{0.0f};
    float regularArmorDR{0.0f};
    float regularArmorER{0.0f};
    float powerArmorDR{0.0f};
    float powerArmorER{0.0f};
    float avgRegularArmorDR{0.0f};
    float avgRegularArmorER{0.0f};
    float avgPowerArmorDR{0.0f};
    float avgPowerArmorER{0.0f};
    bool hasIntactPA{false};
    int intactPAPartCount{0};
    bool hasUnbreakablePA{false};
    bool hasPAPlating{false};
    bool hasAnyPAPlating{false};
};

[[nodiscard]] const char* BodyPartName(BodyPart a_part) noexcept;
[[nodiscard]] BodyPart LimbToBodyPart(Limb a_limb) noexcept;

// Maps Creation Kit biped slots to the 6 combat body parts (Head, Torso, 2 Arms, 2 Legs).
[[nodiscard]] std::uint8_t GetCoveredPartsMask(std::uint32_t a_filledSlots, bool a_underarmorCoversLimbs) noexcept;

// Evaluates equipped armor for one resistance type (Physical or Energy) on a specific body part.
[[nodiscard]] LocationalArmorResult
EvaluateWornArmor(RE::Actor* a_victim, BodyPart a_hitPart, bool a_isEnergy, const Config& a_cfg);

// Computes full innate + locational/average armor DR & ER breakdown and Power Armor coverage for an actor.
[[nodiscard]] ActorResistBreakdown GetActorResistBreakdown(RE::Actor* a_victim, BodyPart a_part, const Config& a_cfg);

// Sums current durability HP (ExtraHealth ratio * inst->health) of equipped destructible PA pieces covering
// a_partsMask (single body part bit for normal hits, kPartBit_All for explosions).
[[nodiscard]] float GetPowerArmorHealthForMask(RE::Actor* a_victim, std::uint8_t a_partsMask);

} // namespace NDTR
