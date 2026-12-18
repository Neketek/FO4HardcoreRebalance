#include "armor_eval.h"

#include <unordered_set>

namespace NDTR {
namespace {

std::mutex g_loggedCustomArmorsMutex;
std::unordered_set<std::uint32_t> g_loggedCustomArmors;

void LogIgnoredCustomSlotArmorOnce(const RE::TESObjectARMO* a_armo,
                                   std::uint32_t a_filledSlots,
                                   float a_dr,
                                   float a_er) {
    if (!a_armo) {
        return;
    }
    const auto fid = a_armo->GetFormID();
    {
        std::scoped_lock lock(g_loggedCustomArmorsMutex);
        if (!g_loggedCustomArmors.insert(fid).second) {
            return;
        }
    }
    const auto name = RE::TESFullName::GetFullName(*a_armo);
    logger::info("Ignored custom-slot armor \"{}\" (0x{:08X}) DR={:.1f} ER={:.1f} slots=0x{:08X} (non-vanilla slots)",
                 name,
                 fid,
                 a_dr,
                 a_er,
                 a_filledSlots);
}

// Actors carrying PowerArmorPreventArmorDamageKeyword (e.g. Paladin Danse, or unbreakable-PA mods) never lose PA
// durability, so negating HP damage would make them permanently invincible on covered limbs.
bool HasUnbreakablePowerArmor(const RE::Actor* a_actor) noexcept {
    if (!a_actor) {
        return false;
    }
    const auto* kw = RE::TESForm::GetFormByID<RE::BGSKeyword>(FormID::kPowerArmorPreventArmorDamage);
    return kw && a_actor->HasKeyword(kw);
}

bool IsPowerArmorPiece(const RE::TESObjectARMO* a_armo, const RE::TESObjectARMO::InstanceData* a_inst) noexcept {
    if (a_armo && a_armo->HasKeywordID(FormID::kArmorTypePower)) {
        return true;
    }
    if (a_inst && a_inst->keywords && a_inst->keywords->HasKeywordID(FormID::kArmorTypePower)) {
        return true;
    }
    return false;
}

float GetInstanceResist(const RE::TESObjectARMO::InstanceData* a_inst, bool a_isEnergy) noexcept {
    if (!a_inst) {
        return 0.0f;
    }
    if (!a_isEnergy) {
        return static_cast<float>(a_inst->rating);
    }
    if (!a_inst->damageTypes) {
        return 0.0f;
    }

    float total = 0.0f;
    for (const auto& entry : *a_inst->damageTypes) {
        if (entry.first && entry.first->GetFormID() == FormID::kEnergyDamageType) {
            total += static_cast<float>(entry.second.i);
        }
    }
    return total;
}

// Workbench-modified armor carries its computed stats on ExtraInstanceData; unmodified pieces use base armorData.
const RE::TESObjectARMO::InstanceData* GetEffectiveInstanceData(const RE::TESObjectARMO* a_armo,
                                                                const RE::BGSInventoryItem::Stack* a_stack) noexcept {
    if (a_stack && a_stack->extra) {
        if (const auto* exInst = a_stack->extra->GetByType<RE::ExtraInstanceData>(); exInst && exInst->data) {
            return static_cast<const RE::TESObjectARMO::InstanceData*>(exInst->data.get());
        }
    }
    return &a_armo->armorData;
}

// Fallout 4 stores item durability on ExtraHealth as a normalized ratio [0.0, 1.0] (absent = pristine 1.0).
bool IsDestroyedPiece(const RE::BGSInventoryItem::Stack* a_stack) noexcept {
    if (!a_stack || !a_stack->extra) {
        return false;
    }
    const auto* exHealth = a_stack->extra->GetByType<RE::ExtraHealth>();
    return exHealth && exHealth->health <= 0.0f;
}

} // namespace

const char* BodyPartName(BodyPart a_part) noexcept {
    switch (a_part) {
    case BodyPart::kHead:
        return "Head";
    case BodyPart::kLeftArm:
        return "LeftArm";
    case BodyPart::kRightArm:
        return "RightArm";
    case BodyPart::kLeftLeg:
        return "LeftLeg";
    case BodyPart::kRightLeg:
        return "RightLeg";
    case BodyPart::kTorso:
    default:
        return "Torso";
    }
}

BodyPart LimbToBodyPart(Limb a_limb) noexcept {
    switch (a_limb) {
    case Limb::kHead1:
    case Limb::kEye:
    case Limb::kLookAt:
    case Limb::kHead2:
    case Limb::kBrain:
        return BodyPart::kHead;
    case Limb::kLeftArm1:
    case Limb::kLeftArm2:
        return BodyPart::kLeftArm;
    case Limb::kRightArm1:
    case Limb::kRightArm2:
    case Limb::kWeapon:
        return BodyPart::kRightArm;
    case Limb::kLeftLeg1:
    case Limb::kLeftLeg2:
    case Limb::kLeftLeg3:
    case Limb::kLeftFoot:
        return BodyPart::kLeftLeg;
    case Limb::kRightLeg1:
    case Limb::kRightLeg2:
    case Limb::kRightLeg3:
    case Limb::kRightFoot:
        return BodyPart::kRightLeg;
    case Limb::kTorso:
    default:
        return BodyPart::kTorso;
    }
}

std::uint8_t GetCoveredPartsMask(std::uint32_t a_filledSlots, bool a_underarmorCoversLimbs) noexcept {
    const bool hasBody = (a_filledSlots & BipedSlot::kMaskBodyUnderarmor) != 0;
    const bool hasStrictHead = (a_filledSlots & BipedSlot::kMaskHeadStrict) != 0;
    const bool hasOuterArmor = (a_filledSlots & BipedSlot::kMaskOuterArmor) != 0;

    // Pure underarmor / full-body suit / Power Armor frame (Slot 33 + optional hands/underarmor 34-40,
    // no outer [A] armor 41-45 and no head slots): covers torso + all 4 limbs, or torso only.
    if (hasBody && !hasOuterArmor && !hasStrictHead) {
        return a_underarmorCoversLimbs ? kPartBit_BodyAndLimbs : kPartBit_Torso;
    }

    std::uint8_t mask = 0;
    const bool hasTorsoOrBody = hasBody || (a_filledSlots & BipedSlot::kMaskTorso) != 0;
    // 50:Neck counts as head only on standalone neckwear/masks, not on headless coats that occupy Neck for collars.
    if (hasStrictHead || (!hasTorsoOrBody && (a_filledSlots & BipedSlot::kMaskNeck) != 0)) {
        mask |= kPartBit_Head;
    }
    if (hasTorsoOrBody) {
        mask |= kPartBit_Torso;
    }
    if ((a_filledSlots & BipedSlot::kMaskLeftArm) != 0) {
        mask |= kPartBit_LeftArm;
    }
    if ((a_filledSlots & BipedSlot::kMaskRightArm) != 0) {
        mask |= kPartBit_RightArm;
    }
    if ((a_filledSlots & BipedSlot::kMaskLeftLeg) != 0) {
        mask |= kPartBit_LeftLeg;
    }
    if ((a_filledSlots & BipedSlot::kMaskRightLeg) != 0) {
        mask |= kPartBit_RightLeg;
    }
    return mask;
}

namespace {

struct WornArmorPair {
    LocationalArmorResult dr{};
    LocationalArmorResult er{};
    bool hasUnbreakablePA{false};
};

// Single-pass inventory scan computing both Physical and Energy worn armor totals, locational values,
// 6-part explosion averages, and breakable Power Armor coverage under one read lock.
WornArmorPair EvaluateWornArmorBoth(RE::Actor* a_victim, BodyPart a_hitPart, const Config& a_cfg) {
    WornArmorPair out{};
    if (!a_victim || !a_victim->inventoryList) {
        return out;
    }

    const std::uint8_t hitBit = PartBit(a_hitPart);
    const bool unbreakablePA = HasUnbreakablePowerArmor(a_victim);
    float sumRegularDR = 0.0f;
    float sumRegularER = 0.0f;
    float sumPADR = 0.0f;
    float sumPAER = 0.0f;
    std::uint8_t intactPAMask = 0;
    std::uint8_t unbreakablePAMask = 0;
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }

            const auto* inst = GetEffectiveInstanceData(armo, stack);
            const bool isPA = IsPowerArmorPiece(armo, inst);
            // Only destructible Power Armor pieces (inst->health > 0) can break or negate HP damage;
            // the PA frame itself has health == 0 and acts like full-body underarmor covering torso + all 4 limbs.
            const bool isDestructiblePA = isPA && inst->health > 0;
            if (isDestructiblePA && IsDestroyedPiece(stack)) {
                continue;
            }

            // Always count equipped non-destroyed armor in totalWornResist so modded items occupying only
            // non-vanilla custom slots (partsMask == 0) are ignored on locational hits rather than leaking into innate.
            const float pieceDR = GetInstanceResist(inst, false);
            const float pieceER = GetInstanceResist(inst, true);
            out.dr.totalWornResist += pieceDR;
            out.er.totalWornResist += pieceER;

            const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, a_cfg.underarmorCoversLimbs || isPA);
            if (partsMask == 0) {
                if (a_cfg.debugLog && (pieceDR > 0.0f || pieceER > 0.0f)) {
                    LogIgnoredCustomSlotArmorOnce(armo, filledSlots, pieceDR, pieceER);
                }
                continue;
            }
            const int partCount = std::popcount(partsMask);

            // Multi-slot outfits/underarmor divide their rating equally across covered body parts so
            // total protection matches Pip-Boy totals without inflating per-limb DT.
            const float divisor = (a_cfg.splitMultiSlot && partCount > 1) ? static_cast<float>(partCount) : 1.0f;
            const float perPartDR = pieceDR / divisor;
            const float perPartER = pieceER / divisor;
            const float partCountF = static_cast<float>(partCount);

            if (isPA) {
                sumPADR += perPartDR * partCountF;
                sumPAER += perPartER * partCountF;
            } else {
                sumRegularDR += perPartDR * partCountF;
                sumRegularER += perPartER * partCountF;
            }

            if (isDestructiblePA) {
                if (unbreakablePA) {
                    unbreakablePAMask |= partsMask;
                } else {
                    intactPAMask |= partsMask;
                }
            }

            if ((partsMask & hitBit) != 0) {
                if (isPA) {
                    out.dr.locationalPowerArmorResist += perPartDR;
                    out.er.locationalPowerArmorResist += perPartER;
                } else {
                    out.dr.locationalRegularResist += perPartDR;
                    out.er.locationalRegularResist += perPartER;
                }
            }
        }
    }

    intactPAMask &= kPartBit_All;
    unbreakablePAMask &= kPartBit_All;
    const std::uint8_t platingMask = intactPAMask | unbreakablePAMask;
    const bool hasHitPA = (intactPAMask & hitBit) != 0;
    const bool hasHitPlating = (platingMask & hitBit) != 0;
    const bool hasAnyPlating = platingMask != 0;
    out.dr.intactPAPartsMask = intactPAMask;
    out.er.intactPAPartsMask = intactPAMask;
    out.dr.hasIntactPowerArmor = hasHitPA;
    out.er.hasIntactPowerArmor = hasHitPA;
    out.dr.hasPowerArmorPlating = hasHitPlating;
    out.er.hasPowerArmorPlating = hasHitPlating;
    out.dr.hasAnyPowerArmorPlating = hasAnyPlating;
    out.er.hasAnyPowerArmorPlating = hasAnyPlating;
    out.dr.averageRegularResist = sumRegularDR / static_cast<float>(kBodyPartCount);
    out.er.averageRegularResist = sumRegularER / static_cast<float>(kBodyPartCount);
    out.dr.averagePowerArmorResist = sumPADR / static_cast<float>(kBodyPartCount);
    out.er.averagePowerArmorResist = sumPAER / static_cast<float>(kBodyPartCount);
    out.hasUnbreakablePA = unbreakablePAMask != 0;
    return out;
}

} // namespace

LocationalArmorResult EvaluateWornArmor(RE::Actor* a_victim, BodyPart a_hitPart, bool a_isEnergy, const Config& a_cfg) {
    const auto pair = EvaluateWornArmorBoth(a_victim, a_hitPart, a_cfg);
    return a_isEnergy ? pair.er : pair.dr;
}

ActorResistBreakdown GetActorResistBreakdown(RE::Actor* a_victim, BodyPart a_part, const Config& a_cfg) {
    ActorResistBreakdown out{};
    if (!a_victim) {
        return out;
    }

    const auto worn = EvaluateWornArmorBoth(a_victim, a_part, a_cfg);
    out.regularArmorDR = worn.dr.locationalRegularResist;
    out.regularArmorER = worn.er.locationalRegularResist;
    out.powerArmorDR = worn.dr.locationalPowerArmorResist;
    out.powerArmorER = worn.er.locationalPowerArmorResist;
    out.avgRegularArmorDR = worn.dr.averageRegularResist;
    out.avgRegularArmorER = worn.er.averageRegularResist;
    out.avgPowerArmorDR = worn.dr.averagePowerArmorResist;
    out.avgPowerArmorER = worn.er.averagePowerArmorResist;
    out.hasIntactPA = worn.dr.hasIntactPowerArmor;
    out.intactPAPartCount = std::popcount(worn.dr.intactPAPartsMask);
    out.hasUnbreakablePA = worn.hasUnbreakablePA;
    out.hasPAPlating = worn.dr.hasPowerArmorPlating;
    out.hasAnyPAPlating = worn.dr.hasAnyPowerArmorPlating;

    // Innate resistance = total actor AV (race + perks + chems + worn armor) minus total worn armor.
    if (const auto* drAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kDamageResist)) {
        out.totalDR = std::max(0.0f, a_victim->GetActorValue(*drAV));
        out.innateDR = std::max(0.0f, out.totalDR - worn.dr.totalWornResist);
    }
    if (const auto* erAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kEnergyResist)) {
        out.totalER = std::max(0.0f, a_victim->GetActorValue(*erAV));
        out.innateER = std::max(0.0f, out.totalER - worn.er.totalWornResist);
    }

    if (a_cfg.debugLog &&
        (worn.dr.totalWornResist > out.totalDR + 0.5f || worn.er.totalWornResist > out.totalER + 0.5f)) {
        logger::warn("Armor AV mismatch on \"{}\" (0x{:08X}): wornDR={:.2f} > sheetDR={:.2f} or wornER={:.2f} > "
                     "sheetER={:.2f} (debuff or unreflected armor)",
                     a_victim->GetDisplayFullName() ? a_victim->GetDisplayFullName() : "",
                     a_victim->GetFormID(),
                     worn.dr.totalWornResist,
                     out.totalDR,
                     worn.er.totalWornResist,
                     out.totalER);
    }
    return out;
}

float GetPowerArmorHealthForMask(RE::Actor* a_victim, std::uint8_t a_partsMask) {
    if (!a_victim || !a_victim->inventoryList || a_partsMask == 0) {
        return 0.0f;
    }

    float totalHP = 0.0f;
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }
            const auto* inst = GetEffectiveInstanceData(armo, stack);
            if (!IsPowerArmorPiece(armo, inst) || inst->health == 0) {
                continue;
            }
            const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, true);
            if ((partsMask & a_partsMask) == 0) {
                continue;
            }
            float ratio = 1.0f;
            if (stack->extra) {
                if (const auto* exHealth = stack->extra->GetByType<RE::ExtraHealth>()) {
                    ratio = std::max(0.0f, exHealth->health);
                }
            }
            totalHP += ratio * static_cast<float>(inst->health);
        }
    }

    return totalHP;
}

} // namespace NDTR
