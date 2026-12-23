---
title: Assay Formula Reference
type: ledger
usage: working sheet
tags: [rock_world, ledger, vermilion-reach, assay, formulas, reference]
---

# Assay Formula Reference

A working sheet pinned inside every plate-house door on Red Quay. Figures follow the guild&#x27;s [Assay Standards](../lore/assay_standards.md); worked examples are checked each new moon by [Vane &amp; Sons Assay](../traders/vane_and_sons_assay.md).

## 1. Streak test

Scrape a fresh corner of the specimen across unglazed porcelain (Mohs ~6.5) and read the powder under north light. The streak is the mineral&#x27;s own powder — cheaper and older than any chemist.

| Mineral | Streak | First reading |
| --- | --- | --- |
| [[cinnabar|Cinnabar]] | Scarlet to crimson | clean red, HgS |
| [[hematite|Hematite]] | Cherry-red | iron oxide, hard |
| [[red_ochre|Red Ochre]] | Yellowish red-brown | earthy, soft |
| [[realgar|Realgar]] | Orange-yellow | arsenic — box it, don&#x27;t bin it |
| [[cuprite|Cuprite]] | Brownish-red, shining | bonded copper ore |
| garnets, quartz, spinel, obsidian | White or none | silicates and glass |

## 2. Specific gravity

```text
BALANCE METHOD (guild shorthand)
  m_dry      = mass of clean dry specimen
  m_susp     = apparent mass fully immersed in water
  SG         = m_dry / (m_dry - m_susp)

  example — hematite:  36.4 g / (36.4 - 29.3) g = 5.13
  accepted window:     5.0-5.3 ............ PASS

  note: weigh dry, hang on a hair; damp stones read low.
```

## 3. Rough estimation

For parcels only, never for settlement: SG × water density at 20 °C (0.9982 g/mL); guild balance tolerance ± 0.02 g.

## 4. Retort yield (cinnabar → mercury)

Mercuric sulfide, HgS, is 86.2% mercury by mass; a furnace never gets all of it.

```text
RETORT YIELD
  Hg_theoretical = m_ore x 0.862
  Hg_recovered   = m_flask(empty+dense) - m_flask(empty)
  yield_%        = Hg_recovered / Hg_theoretical x 100
  good day       = 8-14 kg Hg per tonne of ore
  bp Hg          = 356.7 °C  (weigh loss in a hood, never open)
```

## 5. Cuprite fire assay

```text
CUPRITE FIRE ASSAY (guild shorthand)
  ore mass m0   = 50.0 g
  Cu content %  = (m_Cu / m0) x 100       Ruby > 88, Tile 55-88, Earthy < 55
  penalty       = 1 mark / stone per 1% under grade
  release       = only under Warden Ashby&#x27;s counterstamp
```

## 6. Mass and money

```text
REACH UNITS
  1 carat (ct)     = 0.205 g        gems only
  1 troy oz        = 31.10 g        pigments, bloodstone, specular
  1 stone          = 6.35 kg        bulk ore, retort feed
  1 flagon mercury = 34.5 kg        = 1 sealed iron flask
  seal tax         = 4% of declared value (carnelian, cut gems)
  commission       = 6% Salt Road; 3% loads over 40 stone
```

## Using this sheet

- [x] Check the SG window for each of the twelve against the index
- [x] Confirm the retort yield line with the [Quicksilver Drop](../mines/quicksilver_drop.md) clerk
- [ ] Re-copy the cuprite line for the [Ironstreak Cut](../mines/ironstreak_cut.md) office
- [ ] Post a copy beside the [contraband watchlist](contraband_watchlist.md) at Copper Crown

## See also

- [Assay standards](../lore/assay_standards.md) — "Streak first", and the rest
- [Streak plate law](../lore/streak_plate_law.md)
- [Master price index](master_price_index.md)
- [Vermilion Reach index](../lore/vermilion_reach.md)