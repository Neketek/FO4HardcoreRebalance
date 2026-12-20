"""Centralized constants for Fallout 4 binary ESP/ESL building.

Constants are split into three stability classes with respect to game updates (OG 1.10.163 vs Next-Gen / AE):

1. FORMAT — Bethesda TES4/FO4 binary file layout (headers, flags, subrecord sizes). Version-stable.
2. ENGINE — Creation Engine enums (CTDA operators/functions/run-on targets, PERK entry points/tabs). Version-stable.
3. VANILLA — ``VanillaForm`` references to base-game/DLC FormIDs (identity is stable across builds, but presence and
   EDID are verified against the installed game by ``analysis/validate/verify_vanilla_forms.py``).

Vanilla record *payloads* (OBND, MODT, KWDA, ENIT, SPIT, SNAM, requirement CTDAs, etc.) are NOT stored here: builders
read them from the installed game at build time via ``src.common.vanilla`` so game updates propagate automatically.
"""

from __future__ import annotations

import struct


class VanillaForm(int):
    """Integer FormID annotated with its expected Editor ID, record signature, and owning plugin.

    Packs and compares identically to ``int`` while letting validators verify every referenced form
    against the installed game ESMs.
    """

    edid: str
    sig: str
    plugin: str

    def __new__(cls, formid: int, edid: str, sig: str, plugin: str = "Fallout4.esm") -> VanillaForm:
        obj = super().__new__(cls, formid)
        obj.edid = edid
        obj.sig = sig
        obj.plugin = plugin
        return obj

    def __repr__(self) -> str:
        return f"VanillaForm(0x{int(self):08X}, {self.edid!r}, {self.sig!r}, {self.plugin!r})"


# ======================================================================================
# 1. FORMAT — Bethesda TES4 / Fallout 4 binary file layout (version-stable)
# ======================================================================================
ESL_FLAG = 0x00000200
COMPRESSED_FLAG = 0x00040000
ALCH_MEDICINE_FLAG = 0x20000000
PERK_HIDDEN_FLAG = 0x00000004

HEDR_VERSION = 0.95
TES4_RECORD_VERSION = 131
RECORD_VERSION_CURRENT = 131
GMST_RECORD_VERSION_LEGACY = 95

RECORD_HEADER_SIZE = 24
SUBRECORD_HEADER_SIZE = 6
MAX_SUBRECORD_SIZE = 0xFFFF

DEFAULT_NEXT_OBJECT_ID = 0x00000800
ESL_LOCAL_MIN = 0x00000800
ESL_LOCAL_MAX = 0x00000FFF
FORMID_LOCAL_MASK = 0x00FFFFFF
FORMID_MASTER_SHIFT = 24
FORMID_MASTER_MASK = 0xFF

MASTER_DATA = bytes(8)
EMPTY_OBND = bytes(12)
CTDA_SIZE = 32
DEST_MIN_SIZE = 8
ASCII_PRINTABLE_MIN = 32
ASCII_PRINTABLE_MAX = 127

# BA2 & localized string table layout
BA2_HEADER_SIZE = 24
BA2_ENTRY_SIZE = 36
BA2_ENTRY_OFFSET_POS = 16
STRINGS_HEADER_SIZE = 8
STRINGS_ENTRY_SIZE = 8

# SPEL.SPIT (36 bytes): cost, flags, type, chargeTime, castType, delivery, castDur, range, halfCostPerk
SPIT_TYPE_SPELL = 0
SPIT_TYPE_ABILITY = 4
SPIT_CAST_CONSTANT = 0
SPIT_DELIVERY_SELF = 0


def pack_spit(
    *,
    cost: int = 0,
    flags: int = 0,
    spell_type: int = SPIT_TYPE_ABILITY,
    charge_time: float = 0.0,
    cast_type: int = SPIT_CAST_CONSTANT,
    delivery: int = SPIT_DELIVERY_SELF,
    cast_duration: float = 0.0,
    spell_range: float = 0.0,
    half_cost_perk: int = 0,
) -> bytes:
    """Pack a 36-byte Fallout 4 SPEL.SPIT subrecord."""
    return struct.pack(
        "<IIIfIIffI",
        cost,
        flags,
        spell_type,
        charge_time,
        cast_type,
        delivery,
        cast_duration,
        spell_range,
        half_cost_perk,
    )


ABILITY_SPIT = pack_spit(spell_type=SPIT_TYPE_ABILITY)


# ======================================================================================
# 2. ENGINE — Fallout 4 Creation Engine enums (version-stable)
# ======================================================================================
# CTDA comparison operators (type byte)
OP_EQ = 0x00
OP_EQ_OR = 0x01
OP_NE = 0x20
OP_GT = 0x40
OP_GE = 0x60
OP_LT = 0x80
OP_LE = 0xA0

# CTDA run-on target types
RUN_ON_SUBJECT = 0
RUN_ON_TARGET = 1
RUN_ON_REFERENCE = 2
REF_PLAYER = 0x00000014

# Condition function indices (CTDA)
FN_GET_ACTOR_VALUE = 14
FN_GET_SEX = 70
FN_GET_GLOBAL_VALUE = 74
FN_GET_RANDOM_PERCENT = 77
FN_GET_BASE_ACTOR_VALUE = 277
FN_GET_HEALTH_PERCENTAGE = 430
FN_HAS_PERK = 448
FN_HAS_KEYWORD = 560
FN_WORN_HAS_KEYWORD = 682
FN_HAS_MAGIC_EFFECT_KEYWORD = 693
FN_LAST_HIT_DAMAGE_TYPE = 736

# GetSex values
SEX_MALE = 0
SEX_FEMALE = 1

# PERK PRKE block types
PRKE_QUEST = 0
PRKE_ABILITY = 1
PRKE_ENTRY_POINT = 2

# PERK entry-point functions
EP_FN_SET = 1
EP_FN_ADD = 2
EP_FN_MULTIPLY = 3
EP_FN_ADD_SPELL = 10

# PERK entry-point data types (EPFT)
EPFT_FLOAT = 1
EPFT_FORMID = 5

# PERK condition tabs (PRKC) & tab counts
PRKC_OWNER = 0
PRKC_WEAPON_OR_SPELL = 1
PRKC_TARGET = 2
TABS_OWNER_ONLY = 1
TABS_OWNER_WEAPON = 2
TABS_OWNER_WEAPON_TARGET = 3
TABS_SPELL = 3

# PERK entry-point IDs
EP_CRITICAL_DAMAGE = 2  # Mod Critical Damage
EP_SNEAK_ATTACK_MULT = 18  # Mod Sneak Attack Mult
EP_MOD_SPELL_MAG = 29  # Mod Spell Magnitude (0x1D)
EP_MOD_SPELL_DUR = 30  # Mod Spell Duration (0x1E)
EP_OUTGOING_DAMAGE = 35  # Mod Attack Damage
EP_INCOMING_DAMAGE = 36  # Mod Incoming Damage
EP_ARMOR_PENETRATION = 37  # Mod Target Damage Resistance
EP_INCOMING_TYPED_DAMAGE = 41  # Mod Incoming Damage (by damage type)
EP_STEALTH_DETECTION = 47  # Mod Detection
EP_ADD_SPELL_ON_HIT = 51  # Apply Combat Hit Spell
EP_VATS_AP_COST = 79  # Mod Action Point Cost (V.A.T.S.)
EP_PERSUASION_CHANCE = 95  # Mod Speech Challenge Success
EP_EXPLOSIVE_DAMAGE = 99  # Mod Explosive Damage
EP_LIMB_DAMAGE = 115  # Mod Limb Damage
EP_VATS_HIT_CHANCE = 122  # Mod V.A.T.S. Hit Chance
EP_INCOMING_EXPLOSION_DAMAGE = 124  # Mod Incoming Explosion Damage (0x7C)
EP_WEAPON_SPREAD = 134  # Mod Weapon Spread (accuracy)
EP_WEAPON_RANGE = 141  # Mod Weapon Range


# ======================================================================================
# 3. VANILLA — Fallout 4 / DLC FormID references (identity stable; verified vs install)
# ======================================================================================
# Equip types
ETYP_EITHER_HAND = VanillaForm(0x00013F44, "EitherHand", "EQUP")

# Actor values (AVIF)
AV_RADS = VanillaForm(0x000002E1, "Rads", "AVIF")

# Keywords (KYWD) — actors & weapons
KW_ACTOR_TYPE_NPC = VanillaForm(0x00013794, "ActorTypeNPC", "KYWD")
KW_WEAPON_PISTOL = VanillaForm(0x0004A0A0, "WeaponTypePistol", "KYWD")
KW_WEAPON_RIFLE = VanillaForm(0x0004A0A1, "WeaponTypeRifle", "KYWD")
KW_WEAPON_AUTOMATIC = VanillaForm(0x0004A0A2, "WeaponTypeAutomatic", "KYWD")
KW_WEAPON_HEAVY = VanillaForm(0x0004A0A3, "WeaponTypeHeavyGun", "KYWD")
KW_WEAPON_MELEE_1H = VanillaForm(0x0004A0A4, "WeaponTypeMelee1H", "KYWD")
KW_WEAPON_MELEE_2H = VanillaForm(0x0004A0A5, "WeaponTypeMelee2H", "KYWD")
KW_WEAPON_UNARMED = VanillaForm(0x0005240E, "WeaponTypeUnarmed", "KYWD")
KW_WEAPON_BALLISTIC = VanillaForm(0x00092A86, "WeaponTypeBallistic", "KYWD")
KW_WEAPON_LASER = VanillaForm(0x00092A84, "WeaponTypeLaser", "KYWD")
KW_WEAPON_PLASMA = VanillaForm(0x00092A85, "WeaponTypePlasma", "KYWD")
KW_WEAPON_ALIEN_BLASTER = VanillaForm(0x0016968B, "WeaponTypeAlienBlaster", "KYWD")
KW_WEAPON_SHOTGUN = VanillaForm(0x00226454, "WeaponTypeShotgun", "KYWD")
KW_WEAPON_ASSAULT_RIFLE = VanillaForm(0x00226455, "WeaponTypeAssaultRifle", "KYWD")
KW_HAS_SILENCER = VanillaForm(0x001E05D6, "HasSilencer", "KYWD")
KW_HAS_LEGENDARY_EXPLOSIVE_BULLETS = VanillaForm(0x001E73BC, "HasLegendary_Weapon_ExplosiveBullets", "KYWD")

# Keywords (KYWD) — armor & chems
KW_OBJECT_TYPE_ARMOR = VanillaForm(0x000F4AE9, "ObjectTypeArmor", "KYWD")
KW_ARMOR_TYPE_POWER = VanillaForm(0x0004D8A1, "ArmorTypePower", "KYWD")
KW_RAILROAD_CLOTHING_ARMOR = VanillaForm(0x0020DE45, "dn_HasMod_Railroad_ClothingArmor", "KYWD")
KW_CHEM_STIMPAK = VanillaForm(0x0004C948, "ChemTypeStimpack", "KYWD")
KW_CHEM_RADAWAY = VanillaForm(0x0006FA1B, "ChemTypeRadaway", "KYWD")

# Magic effects (MGEF)
MGEF_FORTIFY_HEALTH = VanillaForm(0x0004A0D2, "AbFortifyHealth", "MGEF")
MGEF_RELOAD_SPEED_MULT = VanillaForm(0x00127560, "AbFortifyReloadSpeedMult", "MGEF")
MGEF_RESIST_DAMAGE = VanillaForm(0x0004A0AC, "AbFortifyResistDamage", "MGEF")
MGEF_RESIST_ENERGY = VanillaForm(0x000559A4, "AbFortifyResistEnergy", "MGEF")
MGEF_NERD_RAGE_SLOW_TIME = VanillaForm(0x001D4AB5, "PerkNerdRageSlowTime", "MGEF")
MGEF_PLASMA_ENERGY = VanillaForm(0x002458BD, "dtPlasmaEffectChanceAlways", "MGEF")
MGEF_STIM_HEAL = VanillaForm(0x0021DDB8, "RestoreHealthStimpak", "MGEF")
MGEF_RADAWAY = VanillaForm(0x00023738, "RestoreRadsChem", "MGEF")

# Spells (SPEL) & Ingestibles (ALCH)
SPEL_PERK_DISARM = VanillaForm(0x001D604B, "PerkDisarm", "SPEL")
SPEL_COMPANION_RESIST_ADJUST = VanillaForm(0x00225F7C, "abCompanionResistAdjust", "SPEL")
SPEL_DOGMEAT_HEALTH_BONUS = VanillaForm(0x00215CD3, "abDogmeatHealthBonus", "SPEL")
ALCH_STIMPAK = VanillaForm(0x00023736, "Stimpak", "ALCH")
ALCH_RADAWAY = VanillaForm(0x00023742, "RadAway", "ALCH")

# Collect all VanillaForm constants automatically for verification scripts
VANILLA_FORMS: tuple[VanillaForm, ...] = tuple(v for v in globals().values() if isinstance(v, VanillaForm))
