#include "config.h"

#include "constants.h"

#include <Windows.h>
#include <cstdlib>

namespace NDTR {
namespace {

Config g_config{};

float ReadFloat(const wchar_t* a_section, const wchar_t* a_key, float a_fallback) {
    wchar_t buf[64]{};
    const auto len =
        GetPrivateProfileStringW(a_section, a_key, L"", buf, static_cast<DWORD>(std::size(buf)), Ini::kPath);
    if (len == 0) {
        return a_fallback;
    }
    wchar_t* end = nullptr;
    const float value = std::wcstof(buf, &end);
    return (end != buf) ? value : a_fallback;
}

bool ReadBool(const wchar_t* a_section, const wchar_t* a_key, bool a_fallback) {
    return GetPrivateProfileIntW(a_section, a_key, a_fallback ? 1 : 0, Ini::kPath) != 0;
}

} // namespace

const Config& GetConfig() noexcept {
    return g_config;
}

void LoadConfig() {
    const Config defaults{};

    g_config.enable = ReadBool(Ini::kSecGeneral, Ini::kKeyEnable, defaults.enable);
    g_config.debugLog = ReadBool(Ini::kSecGeneral, Ini::kKeyDebugLog, defaults.debugLog);

    g_config.dtRatio = std::max(0.0f, ReadFloat(Ini::kSecThreshold, Ini::kKeyDTRatio, defaults.dtRatio));
    g_config.innateDTRatio = std::max(0.0f, ReadFloat(Ini::kSecThreshold, Ini::kKeyInnateDTRatio, g_config.dtRatio));
    g_config.armorDTRatio = std::max(0.0f, ReadFloat(Ini::kSecThreshold, Ini::kKeyArmorDTRatio, g_config.dtRatio));
    g_config.maxReductionCap =
        std::clamp(ReadFloat(Ini::kSecThreshold, Ini::kKeyMaxReductionCap, defaults.maxReductionCap), 0.0f, 1.0f);

    g_config.locationalArmor = ReadBool(Ini::kSecLocational, Ini::kKeyLocationalArmor, defaults.locationalArmor);
    g_config.splitMultiSlot = ReadBool(Ini::kSecLocational, Ini::kKeySplitMultiSlot, defaults.splitMultiSlot);
    g_config.underarmorCoversLimbs =
        ReadBool(Ini::kSecLocational, Ini::kKeyUnderarmorCoversLimbs, defaults.underarmorCoversLimbs);
    g_config.powerArmorNegation =
        ReadBool(Ini::kSecLocational, Ini::kKeyPowerArmorNegation, defaults.powerArmorNegation);

    logger::info(
        "Config loaded: bEnable={}, bDebugLog={}, fInnateDTRatio={:.3f}, fArmorDTRatio={:.3f}, "
        "fMaxReductionCap={:.3f}, bLocationalArmor={}, bSplitMultiSlot={}, bUnderarmorCoversLimbs={}, bPANegation={}",
        g_config.enable,
        g_config.debugLog,
        g_config.innateDTRatio,
        g_config.armorDTRatio,
        g_config.maxReductionCap,
        g_config.locationalArmor,
        g_config.splitMultiSlot,
        g_config.underarmorCoversLimbs,
        g_config.powerArmorNegation);
}

} // namespace NDTR
