#pragma once

#include <cstdint>

namespace NDTR {

// Thin MinHook wrapper with consistent error/success logging.
[[nodiscard]] bool InstallMinHook(const char* a_name, std::uintptr_t a_addr, void* a_detour, void** a_orig);

// Version-agnostic PE scanner: locates HitData's physical and typed `call CombatFormulas::CalcDamageFactor`
// sites in memory and patches them via F4SE trampoline stubs that forward the HitData* (or capture struct)
// in R9 (unused 4th integer arg in Windows x64 ABI).
[[nodiscard]] bool
InstallHitCallSiteHooks(std::uintptr_t a_calcAddr, std::uintptr_t a_physHookFn, std::uintptr_t a_typedHookFn);

// Resolves Actor::DoHitMe across OG 1.10.163 (direct Address Library ID) and NG 1.10.980+ (caller callsite).
[[nodiscard]] std::uintptr_t ResolveDoHitMeAddress();

} // namespace NDTR
