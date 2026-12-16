#pragma once

#include "config.h"
#include "constants.h"

namespace NDTR {

struct LocationalArmorResult {
    float totalWornResist{0.0f};      // Sum of all equipped non-broken armor DR/ER across the actor
    float locationalWornResist{0.0f}; // Armor DR/ER guarding the specific hit body part (split if enabled)
    bool hasIntactPowerArmor{false};  // True if an intact, destructible Power Armor piece covers the hit part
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

[[nodiscard]] const char* BodyPartName(BodyPart a_part) noexcept;
[[nodiscard]] BodyPart LimbToBodyPart(Limb a_limb) noexcept;

// Maps Creation Kit biped slots to the 6 combat body parts (Head, Torso, 2 Arms, 2 Legs).
[[nodiscard]] std::uint8_t GetCoveredPartsMask(std::uint32_t a_filledSlots, bool a_underarmorCoversLimbs) noexcept;

// Evaluates equipped armor for one resistance type (Physical or Energy) on a specific body part.
[[nodiscard]] LocationalArmorResult
EvaluateWornArmor(RE::Actor* a_victim, BodyPart a_hitPart, bool a_isEnergy, const Config& a_cfg);

// Computes full innate + locational armor DR & ER breakdown and Power Armor state for an actor's body part.
[[nodiscard]] ActorResistBreakdown GetActorResistBreakdown(RE::Actor* a_victim, BodyPart a_part, const Config& a_cfg);

// Sums current durability HP (ExtraHealth ratio * inst->health) of equipped destructible PA pieces covering a_hitPart.
[[nodiscard]] float GetPowerArmorHealthAtPart(RE::Actor* a_victim, BodyPart a_hitPart, const Config& a_cfg);

} // namespace NDTR
