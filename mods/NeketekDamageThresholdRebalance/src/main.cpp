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

extern "C" __declspec(dllexport) constinit auto F4SEPlugin_Version = []() noexcept {
    F4SE::PluginVersionData v{};
    v.PluginVersion({NDTR::kPluginVersionMajor, NDTR::kPluginVersionMinor, NDTR::kPluginVersionPatch, 0});
    v.PluginName(NDTR::kPluginName);
    v.AuthorName(NDTR::kAuthorName);
    v.UsesAddressLibrary(true);
    v.UsesSigScanning(false);
    v.IsLayoutDependent(true);
    v.HasNoStructUse(false);
    v.CompatibleVersions({F4SE::RUNTIME_1_10_163, F4SE::RUNTIME_1_10_984});
    return v;
}();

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
    logger::info("{} loaded (runtime {})", NDTR::kPluginName, a_f4se->RuntimeVersion().string());

    if (const auto* messaging = F4SE::GetMessagingInterface()) {
        messaging->RegisterListener(OnF4SEMessage);
        return true;
    }

    logger::error("Failed to acquire F4SE MessagingInterface.");
    return false;
}
