#pragma once

#include "config.h"
#include "constants.h"

namespace NDTR {

struct LocationalArmorResult {
    float totalWornResist{0.0f};       // Sum of all equipped non-broken armor DR/ER across the actor
    float locationalWornResist{0.0f};  // Armor DR/ER guarding the specific hit body part (split if enabled)
    float averageWornResist{0.0f};     // Mean worn armor DR/ER across all 6 combat body parts (used for explosions)
    bool hasIntactPowerArmor{false};   // True if an intact, breakable Power Armor piece covers the hit part
    std::uint8_t intactPAPartsMask{0}; // 6-bit mask of body parts covered by intact, breakable PA pieces
};

struct ActorResistBreakdown {
    float totalDR{0.0f};
    float totalER{0.0f};
    float innateDR{0.0f};
    float innateER{0.0f};
    float armorDR{0.0f};
    float armorER{0.0f};
    float avgArmorDR{0.0f};
    float avgArmorER{0.0f};
    bool hasIntactPA{false};
    int intactPAPartCount{0};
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
