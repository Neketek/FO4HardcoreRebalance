#include "config.h"
#include "constants.h"
#include "damage_hook.h"

#include <spdlog/sinks/basic_file_sink.h>

namespace {

void InitLogger() {
    auto path = F4SE::log::log_directory();
    if (!path) {
        return;
    }
    *path /= std::string(NDTR::kPluginName) + ".log";
    auto sink = std::make_shared<spdlog::sinks::basic_file_sink_mt>(path->string(), true);
    auto log = std::make_shared<spdlog::logger>("global", std::move(sink));
    log->set_level(spdlog::level::info);
    log->flush_on(spdlog::level::info);
    spdlog::set_default_logger(std::move(log));
    spdlog::set_pattern("[%H:%M:%S.%e] [%l] %v");
}

void OnF4SEMessage(F4SE::MessagingInterface::Message* a_msg) {
    if (!a_msg || a_msg->type != F4SE::MessagingInterface::kPostLoad) {
        return;
    }
    NDTR::LoadConfig();
    if (NDTR::GetConfig().enable) {
        NDTR::InstallDamageHook();
    } else {
        logger::info("Plugin disabled via INI (bEnable=0).");
    }
}

} // namespace

// NG/AE F4SE (0.7.x+) plugin metadata — Address Library + struct layout flags for both
// NG (1.10.980+) and AE (1.11.137+), with empty CompatibleVersions so F4SE loads across all
// Address Library-supported runtimes. OG 1.10.163 uses F4SEPlugin_Query below.
extern "C" __declspec(dllexport) constinit auto F4SEPlugin_Version = []() noexcept {
    F4SE::PluginVersionData v{};
    v.PluginVersion({NDTR::kPluginVersionMajor, NDTR::kPluginVersionMinor, NDTR::kPluginVersionPatch, 0});
    v.PluginName(NDTR::kPluginName);
    v.AuthorName(NDTR::kAuthorName);
    v.UsesAddressLibrary(true);
    v.UsesSigScanning(false);
    v.IsLayoutDependent(true);
    v.HasNoStructUse(false);
    v.addressIndependence |= NDTR::Hook::kAddrIndAddressLibrary_AE;
    v.structureIndependence |= NDTR::Hook::kStructIndLayout_AE;
    return v;
}();

// OG F4SE (0.6.x) plugin query entry point.
extern "C" __declspec(dllexport) bool F4SEAPI F4SEPlugin_Query(const F4SE::QueryInterface* a_f4se,
                                                               F4SE::PluginInfo* a_info) {
    a_info->infoVersion = F4SE::PluginInfo::kVersion;
    a_info->name = NDTR::kPluginName;
    a_info->version = NDTR::kPluginVersionMajor;

    return !a_f4se->IsEditor();
}

extern "C" __declspec(dllexport) bool F4SEAPI F4SEPlugin_Load(const F4SE::LoadInterface* a_f4se) {
    F4SE::Init(a_f4se, false);
    F4SE::AllocTrampoline(NDTR::Hook::kTrampolineSize);
    InitLogger();
    const auto ver = a_f4se->RuntimeVersion();
    const char* mode = (ver[1] >= 11) ? "AE" : (REL::Module::IsNG() ? "NG" : "OG");
    logger::info("{} loaded (runtime {}, mode={})", NDTR::kPluginName, ver.string(), mode);

    if (const auto* messaging = F4SE::GetMessagingInterface()) {
        messaging->RegisterListener(OnF4SEMessage);
        return true;
    }

    logger::error("Failed to acquire F4SE MessagingInterface.");
    return false;
}
