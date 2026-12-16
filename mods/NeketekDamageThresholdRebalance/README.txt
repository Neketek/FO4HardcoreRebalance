Neketek Damage Threshold Rebalance (NDTR)
=========================================

Replaces Fallout 4's power-law armor curve for Physical and Energy damage with a
clean Fallout: New Vegas-style Damage Threshold formula with a configurable
maximum reduction cap:

  applied_damage = max(incoming_damage * (1 - fMaxReductionCap), incoming_damage - DT)

Designed to run alongside DirectHit (which supplies locational innate + armor
DR/ER 1:1 into DT) and Neketek Hardcore Health / Weapon Rebalance.

Requirements:
- Fallout 4 (OG 1.10.163 or NG 1.10.984)
- F4SE
- Address Library for F4SE Plugins
- DirectHit (recommended for locational armor DR/ER)

Configuration:
- Edit F4SE/Plugins/NeketekDamageThresholdRebalance.ini
