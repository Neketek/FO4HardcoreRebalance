#include "config.h"

#include "constants.h"

#include <Windows.h>
#include <cmath>
#include <cstdlib>
#include <filesystem>

namespace NDTR {
namespace {

Config g_config{};

// Resolve INI beside our own DLL (immune to non-root working directories), falling back to relative Data path.
std::wstring ResolveIniPath() {
    HMODULE mod = nullptr;
    if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           reinterpret_cast<LPCWSTR>(&ResolveIniPath),
                           &mod) &&
        mod) {
        wchar_t dllPath[MAX_PATH]{};
        const DWORD len = GetModuleFileNameW(mod, dllPath, static_cast<DWORD>(std::size(dllPath)));
        if (len > 0 && len < std::size(dllPath)) {
            std::wstring path(dllPath, len);
            if (const auto dot = path.find_last_of(L'.'); dot != std::wstring::npos) {
                path.replace(dot, path.size() - dot, L".ini");
                if (GetFileAttributesW(path.c_str()) != INVALID_FILE_ATTRIBUTES) {
                    return path;
                }
            }
        }
    }
    return std::wstring(Ini::kPath);
}

float ReadFloat(const wchar_t* a_iniPath, const wchar_t* a_section, const wchar_t* a_key, float a_fallback) {
    wchar_t buf[64]{};
    const auto len =
        GetPrivateProfileStringW(a_section, a_key, L"", buf, static_cast<DWORD>(std::size(buf)), a_iniPath);
    if (len == 0) {
        return a_fallback;
    }
    wchar_t* end = nullptr;
    const float value = std::wcstof(buf, &end);
    return (end != buf && std::isfinite(value)) ? value : a_fallback;
}

bool HasKey(const wchar_t* a_iniPath, const wchar_t* a_section, const wchar_t* a_key) {
    wchar_t buf[8]{};
    return GetPrivateProfileStringW(a_section, a_key, L"", buf, static_cast<DWORD>(std::size(buf)), a_iniPath) > 0;
}

bool ReadBool(const wchar_t* a_iniPath, const wchar_t* a_section, const wchar_t* a_key, bool a_fallback) {
    return GetPrivateProfileIntW(a_section, a_key, a_fallback ? 1 : 0, a_iniPath) != 0;
}

} // namespace

const Config& GetConfig() noexcept {
    return g_config;
}

void LoadConfig() {
    const Config defaults{};
    const std::wstring iniPath = ResolveIniPath();
    const wchar_t* path = iniPath.c_str();
    if (GetFileAttributesW(path) == INVALID_FILE_ATTRIBUTES) {
        logger::warn("INI not found at '{}'; using built-in defaults.", std::filesystem::path(iniPath).string());
    }

    g_config.enable = ReadBool(path, Ini::kSecGeneral, Ini::kKeyEnable, defaults.enable);
    g_config.debugLog = ReadBool(path, Ini::kSecGeneral, Ini::kKeyDebugLog, defaults.debugLog);

    g_config.dtRatio = std::max(0.0f, ReadFloat(path, Ini::kSecThreshold, Ini::kKeyDTRatio, defaults.dtRatio));
    g_config.innateDTRatio =
        std::max(0.0f, ReadFloat(path, Ini::kSecThreshold, Ini::kKeyInnateDTRatio, g_config.dtRatio));
    g_config.armorDTRatio =
        std::max(0.0f, ReadFloat(path, Ini::kSecThreshold, Ini::kKeyArmorDTRatio, g_config.dtRatio));
    g_config.maxReductionCap =
        std::clamp(ReadFloat(path, Ini::kSecThreshold, Ini::kKeyMaxReductionCap, defaults.maxReductionCap), 0.0f, 1.0f);

    g_config.locationalArmor = ReadBool(path, Ini::kSecLocational, Ini::kKeyLocationalArmor, defaults.locationalArmor);
    g_config.splitMultiSlot = ReadBool(path, Ini::kSecLocational, Ini::kKeySplitMultiSlot, defaults.splitMultiSlot);
    g_config.underarmorCoversLimbs =
        ReadBool(path, Ini::kSecLocational, Ini::kKeyUnderarmorCoversLimbs, defaults.underarmorCoversLimbs);

    // Prefer [PowerArmor] for bPowerArmorNegation; fall back to legacy [LocationalArmor] location for older INIs.
    const wchar_t* paNegSec =
        HasKey(path, Ini::kSecPowerArmor, Ini::kKeyPowerArmorNegation) ? Ini::kSecPowerArmor : Ini::kSecLocational;
    g_config.powerArmorNegation = ReadBool(path, paNegSec, Ini::kKeyPowerArmorNegation, defaults.powerArmorNegation);
    g_config.powerArmorDTRatio =
        std::max(0.0f, ReadFloat(path, Ini::kSecPowerArmor, Ini::kKeyPowerArmorDTRatio, defaults.powerArmorDTRatio));
    g_config.powerArmorMaxReductionCap = std::clamp(
        ReadFloat(path, Ini::kSecPowerArmor, Ini::kKeyPowerArmorMaxReductionCap, defaults.powerArmorMaxReductionCap),
        0.0f,
        1.0f);
    g_config.playerPADamageMult =
        std::max(0.0f, ReadFloat(path, Ini::kSecPowerArmor, Ini::kKeyPlayerPADamageMult, defaults.playerPADamageMult));
    g_config.npcPADamageMult =
        std::max(0.0f, ReadFloat(path, Ini::kSecPowerArmor, Ini::kKeyNPCPADamageMult, defaults.npcPADamageMult));

    logger::info("Config loaded ({}): bEnable={}, bDebugLog={}, fDTRatio={:.3f}, fInnateDTRatio={:.3f}, "
                 "fArmorDTRatio={:.3f}, fMaxReductionCap={:.3f}, bLocationalArmor={}, bSplitMultiSlot={}, "
                 "bUnderarmorCoversLimbs={}, bPANegation={}, fPADTRatio={:.3f}, fPAMaxCap={:.3f}, "
                 "fPlayerPADmgMult={:.3f}, fNPCPADmgMult={:.3f}",
                 std::filesystem::path(iniPath).string(),
                 g_config.enable,
                 g_config.debugLog,
                 g_config.dtRatio,
                 g_config.innateDTRatio,
                 g_config.armorDTRatio,
                 g_config.maxReductionCap,
                 g_config.locationalArmor,
                 g_config.splitMultiSlot,
                 g_config.underarmorCoversLimbs,
                 g_config.powerArmorNegation,
                 g_config.powerArmorDTRatio,
                 g_config.powerArmorMaxReductionCap,
                 g_config.playerPADamageMult,
                 g_config.npcPADamageMult);
}

} // namespace NDTR
