#include "callsite_patcher.h"

#include "constants.h"

#include <cstddef>
#include <cstring>

namespace NDTR {
namespace {

// Guard the HitData offsets our x64 instruction matchers rely on across OG and NG builds.
static_assert(offsetof(RE::HitData, physicalDamage) == Hook::kHitDataPhysicalDamageOffset);
static_assert(offsetof(RE::HitData, resistedTypedDamage) == Hook::kHitDataResistedTypedDamageOffset);

// Match `mulss xmm0, dword ptr [reg + 0x98]` immediately after the physical `call CalcDamageFactor`.
// The base register holds `RE::HitData*` (`physicalDamage` is at +0x98).
bool MatchPhysicalCallSite(const std::uint8_t* a_next, int& a_outReg) noexcept {
    if (a_next[0] != 0xF3) {
        return false;
    }
    std::size_t idx = 1;
    int rexB = 0;
    if ((a_next[idx] & 0xF0) == 0x40) {
        rexB = a_next[idx] & 1;
        ++idx;
    }
    if (a_next[idx] != 0x0F || a_next[idx + 1] != 0x59) {
        return false;
    }
    const std::uint8_t modrm = a_next[idx + 2];
    if ((modrm & 0xC0) != 0x80 || (modrm & 0x38) != 0) {
        return false;
    }
    std::size_t dispOff = idx + 3;
    if ((modrm & 0x07) == 4) {
        // Reject RSP or scaled SIB; allow [r12 + disp32] (REX.B=1, SIB=0x24).
        if (rexB == 0 || a_next[dispOff] != 0x24) {
            return false;
        }
        ++dispOff;
    }
    std::int32_t disp = 0;
    std::memcpy(&disp, a_next + dispOff, sizeof(disp));
    if (disp != Hook::kHitDataPhysicalDamageOffset) {
        return false;
    }
    a_outReg = (rexB << 3) | (modrm & 0x07);
    return true;
}

// Match `mov <dst>, qword ptr [<base> + 0x10]` followed by `addss/movss xmm?, dword ptr [<dst> + 0xA8]`
// within a short window after the typed/energy `call CalcDamageFactor`.
// `<base>` holds a capture struct whose +0x10 slot stores `RE::HitData*` (`resistedTypedDamage` is at +0xA8).
bool MatchTypedCallSite(const std::uint8_t* a_next, int& a_outBaseReg) noexcept {
    for (std::size_t i = 0; i < 0x30; ++i) {
        const std::uint8_t rex = a_next[i];
        if ((rex & 0xFA) != 0x48 || a_next[i + 1] != 0x8B) {
            continue;
        }
        const std::uint8_t modrm = a_next[i + 2];
        if ((modrm & 0xC0) != 0x40) {
            continue;
        }
        std::size_t disp8Off = i + 3;
        if ((modrm & 0x07) == 4) {
            if ((rex & 1) == 0 || a_next[disp8Off] != 0x24) {
                continue;
            }
            ++disp8Off;
        }
        if (a_next[disp8Off] != Hook::kTypedCaptureHitDataOffset) {
            continue;
        }
        const int dstReg = ((rex & 4) << 1) | ((modrm >> 3) & 7);
        const int baseReg = ((rex & 1) << 3) | (modrm & 7);

        for (std::size_t j = disp8Off + 1; j < disp8Off + 1 + 0x24; ++j) {
            if (a_next[j] != 0xF3) {
                continue;
            }
            std::size_t k = j + 1;
            int rRexB = 0;
            if ((a_next[k] & 0xF0) == 0x40) {
                rRexB = a_next[k] & 1;
                ++k;
            }
            if (a_next[k] != 0x0F || (a_next[k + 1] != 0x58 && a_next[k + 1] != 0x10)) {
                continue;
            }
            const std::uint8_t addModrm = a_next[k + 2];
            if ((addModrm & 0xC0) != 0x80) {
                continue;
            }
            std::size_t addDispOff = k + 3;
            if ((addModrm & 0x07) == 4) {
                if (rRexB == 0 || a_next[addDispOff] != 0x24) {
                    continue;
                }
                ++addDispOff;
            }
            const int memReg = (rRexB << 3) | (addModrm & 0x07);
            std::int32_t disp = 0;
            std::memcpy(&disp, a_next + addDispOff, sizeof(disp));
            if (memReg == dstReg && disp == Hook::kHitDataResistedTypedDamageOffset) {
                a_outBaseReg = baseReg;
                return true;
            }
        }
    }
    return false;
}

// Emit a 15-byte executable trampoline stub:
//   mov r9, <srcReg>      ; forward HitData* / capture struct as 4th arg (R9 is volatile & unused by 3-arg callee)
//   mov rax, <dstFn>      ; absolute 64-bit target address
//   jmp rax               ; tail-call without changing stack alignment
std::uintptr_t EmitRegForwardStub(int a_srcReg, std::uintptr_t a_dstFn) {
    auto* buf = static_cast<std::uint8_t*>(F4SE::GetTrampoline().allocate(Hook::kStubSize));
    if (!buf) {
        return 0;
    }
    buf[0] = (a_srcReg >= 8) ? 0x4D : 0x49;
    buf[1] = 0x89;
    buf[2] = static_cast<std::uint8_t>(0xC1 | ((a_srcReg & 7) << 3));
    buf[3] = 0x48;
    buf[4] = 0xB8;
    std::memcpy(buf + 5, &a_dstFn, sizeof(a_dstFn));
    buf[13] = 0xFF;
    buf[14] = 0xE0;
    return reinterpret_cast<std::uintptr_t>(buf);
}

} // namespace

bool InstallMinHook(const char* a_name, std::uintptr_t a_addr, void* a_detour, void** a_orig) {
    auto* target = reinterpret_cast<void*>(a_addr);
    if (const auto status = MH_CreateHook(target, a_detour, a_orig); status != MH_OK) {
        logger::error("MH_CreateHook({}) failed at 0x{:X}: {}", a_name, a_addr, static_cast<int>(status));
        return false;
    }
    if (const auto status = MH_EnableHook(target); status != MH_OK) {
        logger::error("MH_EnableHook({}) failed at 0x{:X}: {}", a_name, a_addr, static_cast<int>(status));
        return false;
    }
    logger::info("Hooked {} at 0x{:X}", a_name, a_addr);
    return true;
}

bool InstallHitCallSiteHooks(std::uintptr_t a_calcAddr, std::uintptr_t a_physHookFn, std::uintptr_t a_typedHookFn) {
    const auto base = REL::Module::get().base();
    const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (!dos || dos->e_magic != IMAGE_DOS_SIGNATURE) {
        return false;
    }
    const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(base + dos->e_lfanew);
    if (!nt || nt->Signature != IMAGE_NT_SIGNATURE) {
        return false;
    }

    std::uintptr_t physSite = 0;
    int physReg = -1;
    std::uintptr_t typedSite = 0;
    int typedReg = -1;
    int physMatches = 0;
    int typedMatches = 0;

    // Scan live decrypted executable sections for `E8 rel32` calls targeting CalcDamageFactor.
    const auto* sec = IMAGE_FIRST_SECTION(nt);
    for (std::uint16_t i = 0; i < nt->FileHeader.NumberOfSections; ++i, ++sec) {
        if ((sec->Characteristics & IMAGE_SCN_MEM_EXECUTE) == 0) {
            continue;
        }
        const auto start = base + sec->VirtualAddress;
        const auto size = sec->Misc.VirtualSize;
        const auto* bytes = reinterpret_cast<const std::uint8_t*>(start);
        if (size < 0x80) {
            continue;
        }

        for (std::size_t off = 0; off + 0x80 < size; ++off) {
            if (bytes[off] != Hook::kOpcodeCallRel32) {
                continue;
            }
            std::int32_t rel32 = 0;
            std::memcpy(&rel32, bytes + off + Hook::kCallRel32DispOffset, sizeof(rel32));
            const auto callSite = start + off;
            if (callSite + Hook::kCallRel32Size + rel32 != a_calcAddr) {
                continue;
            }

            const auto* next = bytes + off + Hook::kCallRel32Size;
            int reg = -1;
            if (MatchPhysicalCallSite(next, reg)) {
                physSite = callSite;
                physReg = reg;
                ++physMatches;
            } else if (MatchTypedCallSite(next, reg)) {
                typedSite = callSite;
                typedReg = reg;
                ++typedMatches;
            }
        }
    }

    if (physMatches != 1 || typedMatches != 1) {
        logger::warn("HitData call-site scan found physical={} typed={} (expected 1 each); locational DT degraded.",
                     physMatches,
                     typedMatches);
    }

    auto& trampoline = F4SE::GetTrampoline();
    bool ok = false;

    if (physMatches == 1) {
        if (const auto stub = EmitRegForwardStub(physReg, a_physHookFn)) {
            trampoline.write_call<5>(physSite, stub);
            logger::info(
                "Hooked HitData physical CalcDamageFactor call at +0x{:X} (reg=r{})", physSite - base, physReg);
            ok = true;
        }
    }

    if (typedMatches == 1) {
        if (const auto stub = EmitRegForwardStub(typedReg, a_typedHookFn)) {
            trampoline.write_call<5>(typedSite, stub);
            logger::info("Hooked HitData typed CalcDamageFactor call at +0x{:X} (reg=r{})", typedSite - base, typedReg);
            ok = true;
        }
    }

    return ok;
}

std::uintptr_t ResolveDoHitMeAddress() {
    // OG 1.10.163: direct Address Library ID for Actor::DoHitMe.
    if (REL::Module::IsF4()) {
        return REL::ID(Hook::kDoHitMe_OG).address();
    }

    // NG 1.10.980+: decode the `call Actor::DoHitMe` instruction inside its caller.
    const auto caller = REL::ID(Hook::kDoHitMeCaller_NG).address();
    if (!caller) {
        return 0;
    }

    const auto callSite = caller + Hook::kDoHitMeCallOffset_NG;
    const auto opcode = *reinterpret_cast<const std::uint8_t*>(callSite);
    if (opcode != Hook::kOpcodeCallRel32) {
        logger::warn("Unexpected opcode 0x{:02X} at Actor::DoHitMe call site 0x{:X}", opcode, callSite);
        return 0;
    }

    std::int32_t rel32 = 0;
    std::memcpy(&rel32, reinterpret_cast<const void*>(callSite + Hook::kCallRel32DispOffset), sizeof(rel32));
    return callSite + Hook::kCallRel32Size + rel32;
}

} // namespace NDTR
