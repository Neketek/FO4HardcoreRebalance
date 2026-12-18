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

    // Locational armor
    bool locationalArmor{true};
    bool splitMultiSlot{true};
    bool underarmorCoversLimbs{true};

    // Power Armor
    bool powerArmorNegation{true};
    float powerArmorDTRatio{1.0f};
    float powerArmorMaxReductionCap{0.80f};
    float playerPADamageMult{2.0f};
    float npcPADamageMult{1.0f};
};

const Config& GetConfig() noexcept;
void LoadConfig();

} // namespace NDTR
