#include "armor_eval.h"

namespace NDTR {
namespace {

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
        return BodyPart::kRightArm;
    case Limb::kLeftLeg1:
    case Limb::kLeftLeg2:
    case Limb::kLeftLeg3:
        return BodyPart::kLeftLeg;
    case Limb::kRightLeg1:
    case Limb::kRightLeg2:
    case Limb::kRightLeg3:
        return BodyPart::kRightLeg;
    case Limb::kTorso:
    default:
        return BodyPart::kTorso;
    }
}

std::uint8_t GetCoveredPartsMask(std::uint32_t a_filledSlots, bool a_underarmorCoversLimbs) noexcept {
    // Pure underarmor (Slot 33 only, no explicit armor slots): covers torso + all 4 limbs, or torso only.
    if ((a_filledSlots & BipedSlot::kMaskBodyUnderarmor) != 0 && (a_filledSlots & BipedSlot::kMaskExplicitArmor) == 0) {
        return a_underarmorCoversLimbs ? kPartBit_BodyAndLimbs : kPartBit_Torso;
    }

    std::uint8_t mask = 0;
    if ((a_filledSlots & BipedSlot::kMaskHead) != 0) {
        mask |= kPartBit_Head;
    }
    if ((a_filledSlots & (BipedSlot::kMaskBodyUnderarmor | BipedSlot::kMaskTorsoArmor)) != 0) {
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

LocationalArmorResult EvaluateWornArmor(RE::Actor* a_victim, BodyPart a_hitPart, bool a_isEnergy, const Config& a_cfg) {
    LocationalArmorResult res{};
    if (!a_victim || !a_victim->inventoryList) {
        return res;
    }

    const std::uint8_t hitBit = PartBit(a_hitPart);
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();
        const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, a_cfg.underarmorCoversLimbs);
        if (partsMask == 0) {
            continue;
        }
        const int partCount = std::popcount(partsMask);

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }

            const auto* inst = GetEffectiveInstanceData(armo, stack);
            // Only destructible Power Armor pieces (inst->health > 0) can break or negate HP damage;
            // the PA frame itself has health == 0 and acts like normal underarmor.
            const bool isDestructiblePA = IsPowerArmorPiece(armo, inst) && inst->health > 0;
            if (isDestructiblePA && IsDestroyedPiece(stack)) {
                continue;
            }

            const float pieceResist = GetInstanceResist(inst, a_isEnergy);
            res.totalWornResist += pieceResist;

            if ((partsMask & hitBit) != 0) {
                if (isDestructiblePA) {
                    res.hasIntactPowerArmor = true;
                }
                // Multi-slot outfits/underarmor divide their rating equally across covered body parts so
                // total protection matches Pip-Boy totals without inflating per-limb DT.
                const float divisor = (a_cfg.splitMultiSlot && partCount > 1) ? static_cast<float>(partCount) : 1.0f;
                res.locationalWornResist += pieceResist / divisor;
            }
        }
    }

    return res;
}

ActorResistBreakdown GetActorResistBreakdown(RE::Actor* a_victim, BodyPart a_part, const Config& a_cfg) {
    ActorResistBreakdown out{};
    if (!a_victim) {
        return out;
    }

    const auto drArmor = EvaluateWornArmor(a_victim, a_part, false, a_cfg);
    const auto erArmor = EvaluateWornArmor(a_victim, a_part, true, a_cfg);
    out.armorDR = drArmor.locationalWornResist;
    out.armorER = erArmor.locationalWornResist;
    out.hasIntactPA = drArmor.hasIntactPowerArmor || erArmor.hasIntactPowerArmor;

    // Innate resistance = total actor AV (race + perks + chems + worn armor) minus total worn armor.
    if (const auto* drAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kDamageResist)) {
        out.totalDR = std::max(0.0f, a_victim->GetActorValue(*drAV));
        out.innateDR = std::max(0.0f, out.totalDR - drArmor.totalWornResist);
    }
    if (const auto* erAV = RE::TESForm::GetFormByID<RE::ActorValueInfo>(FormID::kEnergyResist)) {
        out.totalER = std::max(0.0f, a_victim->GetActorValue(*erAV));
        out.innateER = std::max(0.0f, out.totalER - erArmor.totalWornResist);
    }
    return out;
}

float GetPowerArmorHealthAtPart(RE::Actor* a_victim, BodyPart a_hitPart, const Config& a_cfg) {
    if (!a_victim || !a_victim->inventoryList) {
        return 0.0f;
    }

    const std::uint8_t hitBit = PartBit(a_hitPart);
    float totalHP = 0.0f;
    RE::BSAutoReadLock lock(a_victim->inventoryList->rwLock);

    for (const auto& item : a_victim->inventoryList->data) {
        const auto* armo = item.object ? item.object->As<RE::TESObjectARMO>() : nullptr;
        if (!armo) {
            continue;
        }

        const std::uint32_t filledSlots = armo->BGSBipedObjectForm::GetFilledSlots();
        const std::uint8_t partsMask = GetCoveredPartsMask(filledSlots, a_cfg.underarmorCoversLimbs);
        if ((partsMask & hitBit) == 0) {
            continue;
        }

        for (auto* stack = item.stackData.get(); stack; stack = stack->nextStack.get()) {
            if (!stack->IsEquipped()) {
                continue;
            }
            const auto* inst = GetEffectiveInstanceData(armo, stack);
            if (!IsPowerArmorPiece(armo, inst) || inst->health == 0) {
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
