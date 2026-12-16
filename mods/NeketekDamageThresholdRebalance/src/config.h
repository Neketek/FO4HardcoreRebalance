#pragma once

namespace NDTR {

struct Config {
    bool enable{true};
    bool debugLog{false};

    // Damage Threshold formula
    float dtRatio{1.0f};
    float innateDTRatio{1.0f};
    float armorDTRatio{1.0f};
    float maxReductionCap{0.80f};

    // Locational armor & Power Armor
    bool locationalArmor{true};
    bool splitMultiSlot{true};
    bool underarmorCoversLimbs{true};
    bool powerArmorNegation{true};
};

const Config& GetConfig() noexcept;
void LoadConfig();

} // namespace NDTR
