#pragma once

#include <cstddef>
#include <cstdint>

namespace NDTR {

// Plugin metadata
inline constexpr auto kPluginName = "NeketekDamageThresholdRebalance";
inline constexpr auto kAuthorName = "Neketek";
inline constexpr std::uint32_t kPluginVersionMajor = 1;
inline constexpr std::uint32_t kPluginVersionMinor = 0;
inline constexpr std::uint32_t kPluginVersionPatch = 0;

// INI path, sections, and keys
namespace Ini {
inline constexpr auto kPath = L".\\Data\\F4SE\\Plugins\\NeketekDamageThresholdRebalance.ini";

inline constexpr auto kSecGeneral = L"General";
inline constexpr auto kKeyEnable = L"bEnable";
inline constexpr auto kKeyDebugLog = L"bDebugLog";

inline constexpr auto kSecThreshold = L"DamageThreshold";
inline constexpr auto kKeyDTRatio = L"fDTRatio";
inline constexpr auto kKeyInnateDTRatio = L"fInnateDTRatio";
inline constexpr auto kKeyArmorDTRatio = L"fArmorDTRatio";
inline constexpr auto kKeyMaxReductionCap = L"fMaxReductionCap";

inline constexpr auto kSecLocational = L"LocationalArmor";
inline constexpr auto kKeyLocationalArmor = L"bLocationalArmor";
inline constexpr auto kKeySplitMultiSlot = L"bSplitMultiSlot";
inline constexpr auto kKeyUnderarmorCoversLimbs = L"bUnderarmorCoversLimbs";

inline constexpr auto kSecPowerArmor = L"PowerArmor";
inline constexpr auto kKeyPowerArmorNegation = L"bPowerArmorNegation";
inline constexpr auto kKeyPowerArmorDTRatio = L"fPowerArmorDTRatio";
inline constexpr auto kKeyPowerArmorMaxReductionCap = L"fPowerArmorMaxReductionCap";
inline constexpr auto kKeyPlayerPADamageMult = L"fPlayerPADamageMult";
inline constexpr auto kKeyNPCPADamageMult = L"fNPCPADamageMult";
} // namespace Ini

// Vanilla Fallout4.esm FormIDs
namespace FormID {
inline constexpr std::uint32_t kDamageResist = 0x000002E3;                 // AVIF: DamageResist (Physical)
inline constexpr std::uint32_t kFireResist = 0x000002E5;                   // AVIF: FireResist (mapped to ER)
inline constexpr std::uint32_t kElectricResist = 0x000002E6;               // AVIF: ElectricResist (mapped to ER)
inline constexpr std::uint32_t kFrostResist = 0x000002E7;                  // AVIF: FrostResist (mapped to ER)
inline constexpr std::uint32_t kEnergyResist = 0x000002EB;                 // AVIF: EnergyResist (Energy)
inline constexpr std::uint32_t kElectricalDamageType = 0x00060A80;         // DMGT: dtElectrical (Pulse/Shock)
inline constexpr std::uint32_t kEnergyDamageType = 0x00060A81;             // DMGT: dtEnergy
inline constexpr std::uint32_t kFireDamageType = 0x00060A82;               // DMGT: dtFire
inline constexpr std::uint32_t kCryoDamageType = 0x00060A83;               // DMGT: dtCryo
inline constexpr std::uint32_t kPhysicalDamageType = 0x00060A87;           // DMGT: dtPhysical
inline constexpr std::uint32_t kArmorTypePower = 0x0004D8A1;               // KYWD: ArmorTypePower
inline constexpr std::uint32_t kPowerArmorPreventArmorDamage = 0x001EDF43; // KYWD: PowerArmorPreventArmorDamageKeyword
inline constexpr std::uint32_t kPALeftArmCondition = 0x00060BDD;           // AVIF: PowerArmorLeftArmCondition
inline constexpr std::uint32_t kPARightArmCondition = 0x00060BDE;          // AVIF: PowerArmorRightArmCondition
inline constexpr std::uint32_t kPAHeadCondition = 0x00060BDF;              // AVIF: PowerArmorHeadCondition
inline constexpr std::uint32_t kPATorsoCondition = 0x00060BE0;             // AVIF: PowerArmorTorsoCondition
inline constexpr std::uint32_t kPARightLegCondition = 0x00060BE1;          // AVIF: PowerArmorRightLegCondition
inline constexpr std::uint32_t kPALeftLegCondition = 0x00060BE2;           // AVIF: PowerArmorLeftLegCondition
} // namespace FormID

// Address Library IDs & F4SE multi-runtime constants (OG 1.10.163 / NG 1.10.980+ / AE 1.11.137+)
namespace Hook {
// F4SE 0.7.7+ AE (1.11.137+) bit flags not yet wrapped by alandtse/CommonLibF4 PluginVersionData setters
inline constexpr std::uint32_t kAddrIndAddressLibrary_AE = 1u << 2; // kAddressIndependence_AddressLibrary_1_11_137
inline constexpr std::uint32_t kStructIndLayout_AE = 1u << 2;       // kStructureIndependence_1_11_137Layout

inline constexpr std::uint64_t kCalcDamageFactor_OG = 420470;
inline constexpr std::uint64_t kCalcDamageFactor_NG = 2209007;

// Actor::DoHitMe(Actor* victim, HitData* hitData) — direct ID on OG, callsite resolve on NG/AE
inline constexpr std::uint64_t kDoHitMe_OG = 881215;
inline constexpr std::uint64_t kDoHitMeCaller_NG = 2229323;
inline constexpr std::ptrdiff_t kDoHitMeCallOffset_NG = 0x8F7;

inline constexpr std::size_t kTrampolineSize = 256;
inline constexpr std::size_t kStubSize = 15;
inline constexpr std::uint8_t kOpcodeCallRel32 = 0xE8;
inline constexpr std::ptrdiff_t kCallRel32DispOffset = 1;
inline constexpr std::ptrdiff_t kCallRel32Size = 5;

// HitData field offsets used to match the physical and typed CalcDamageFactor call sites
inline constexpr std::int32_t kHitDataPhysicalDamageOffset = 0x98;
inline constexpr std::int32_t kHitDataResistedTypedDamageOffset = 0xA8;
inline constexpr std::uint8_t kTypedCaptureHitDataOffset = 0x10;
} // namespace Hook

// Six combat body parts used for locational armor resolution
enum class BodyPart : std::uint8_t {
    kTorso = 0,
    kHead = 1,
    kLeftArm = 2,
    kRightArm = 3,
    kLeftLeg = 4,
    kRightLeg = 5,
};

constexpr std::uint8_t PartBit(BodyPart a_part) noexcept {
    return static_cast<std::uint8_t>(1u << static_cast<std::uint8_t>(a_part));
}

inline constexpr int kBodyPartCount = 6;
inline constexpr std::uint8_t kPartBit_Torso = PartBit(BodyPart::kTorso);
inline constexpr std::uint8_t kPartBit_Head = PartBit(BodyPart::kHead);
inline constexpr std::uint8_t kPartBit_LeftArm = PartBit(BodyPart::kLeftArm);
inline constexpr std::uint8_t kPartBit_RightArm = PartBit(BodyPart::kRightArm);
inline constexpr std::uint8_t kPartBit_LeftLeg = PartBit(BodyPart::kLeftLeg);
inline constexpr std::uint8_t kPartBit_RightLeg = PartBit(BodyPart::kRightLeg);
inline constexpr std::uint8_t kPartBit_BodyAndLimbs =
    kPartBit_Torso | kPartBit_LeftArm | kPartBit_RightArm | kPartBit_LeftLeg | kPartBit_RightLeg;
inline constexpr std::uint8_t kPartBit_All = kPartBit_Head | kPartBit_BodyAndLimbs;

// Fallout 4 BGSBodyPartDefs::LIMB_ENUM values
enum class Limb : std::int32_t {
    kNone = -1,
    kTorso = 0,
    kHead1 = 1,
    kEye = 2,
    kLookAt = 3,
    kFlyGrab = 4,
    kHead2 = 5,
    kLeftArm1 = 6,
    kLeftArm2 = 7,
    kRightArm1 = 8,
    kRightArm2 = 9,
    kLeftLeg1 = 10,
    kLeftLeg2 = 11,
    kLeftLeg3 = 12,
    kRightLeg1 = 13,
    kRightLeg2 = 14,
    kRightLeg3 = 15,
    kBrain = 16,
    kWeapon = 17,
    kRoot = 18,
    kCOM = 19,
    kPelvis = 20,
    kCamera = 21,
    kLeftFoot = 23,
    kRightFoot = 24,
};

// Creation Kit biped editor slots (Slot 30 = bit 0)
namespace BipedSlot {
inline constexpr int kBaseEditorSlot = 30;

constexpr std::uint32_t Bit(int a_editorSlot) noexcept {
    return 1u << (a_editorSlot - kBaseEditorSlot);
}

inline constexpr int kHairTop = 30;
inline constexpr int kHairLong = 31;
inline constexpr int kHead = 32;
inline constexpr int kBody = 33;
inline constexpr int kLeftHand = 34;
inline constexpr int kRightHand = 35;
inline constexpr int kTorsoUnderarmor = 36;
inline constexpr int kLeftArmUnderarmor = 37;
inline constexpr int kRightArmUnderarmor = 38;
inline constexpr int kLeftLegUnderarmor = 39;
inline constexpr int kRightLegUnderarmor = 40;
inline constexpr int kTorsoArmor = 41;
inline constexpr int kLeftArmArmor = 42;
inline constexpr int kRightArmArmor = 43;
inline constexpr int kLeftLegArmor = 44;
inline constexpr int kRightLegArmor = 45;
inline constexpr int kHeadband = 46;
inline constexpr int kEyes = 47;
inline constexpr int kBeard = 48;
inline constexpr int kMouth = 49;
inline constexpr int kNeck = 50;
inline constexpr int kScalp = 52;

// Strict head slots (helmets, hats, hoods, eyewear, masks); 50:Neck is handled separately so headless coats
// that occupy Neck for collar clipping do not grant head armor.
inline constexpr std::uint32_t kMaskHeadStrict =
    Bit(kHairTop) | Bit(kHairLong) | Bit(kHead) | Bit(kHeadband) | Bit(kEyes) | Bit(kBeard) | Bit(kMouth) | Bit(kScalp);
inline constexpr std::uint32_t kMaskNeck = Bit(kNeck);
inline constexpr std::uint32_t kMaskBodyUnderarmor = Bit(kBody);
inline constexpr std::uint32_t kMaskTorso = Bit(kTorsoUnderarmor) | Bit(kTorsoArmor);
inline constexpr std::uint32_t kMaskLeftArm = Bit(kLeftHand) | Bit(kLeftArmUnderarmor) | Bit(kLeftArmArmor);
inline constexpr std::uint32_t kMaskRightArm = Bit(kRightHand) | Bit(kRightArmUnderarmor) | Bit(kRightArmArmor);
inline constexpr std::uint32_t kMaskLeftLeg = Bit(kLeftLegUnderarmor) | Bit(kLeftLegArmor);
inline constexpr std::uint32_t kMaskRightLeg = Bit(kRightLegUnderarmor) | Bit(kRightLegArmor);
// Outer [A] armor slots (41-45) distinguish armored outfits/plates from pure underarmor & Power Armor frames.
inline constexpr std::uint32_t kMaskOuterArmor =
    Bit(kTorsoArmor) | Bit(kLeftArmArmor) | Bit(kRightArmArmor) | Bit(kLeftLegArmor) | Bit(kRightLegArmor);
} // namespace BipedSlot

} // namespace NDTR
