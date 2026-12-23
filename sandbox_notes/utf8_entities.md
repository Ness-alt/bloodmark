---
title: UTF-8 &amp; Entities Smoke Test
type: smoke-test
tags: [rock_world, smoke-test, unicode]
---

# UTF-8 &amp; Entities Smoke Test

Multi-byte UTF-8 punctuation, symbols, CJK seal marks and emoji — plus the literal HTML entities that must stay text, never become characters.

## Units, dashes and symbols

- Temperature range in the retort: **−14 °C to 580 °C**; mercury boils at **356.7 °C**.
- Tolerance on a guild balance: **±0.02 g** per weighing.
- Dash family: hyphen ‐, en –, em —, minus −, figure dash ‒.
- Symbols: § 3 (Streak Plate Law) · ‰ · № 47 · ° · µ · ⚖ · ⛏ · 🔥 · 💎
- Currency marks: 14 marks ⓜ · 3 carats ¢ · ½ stone · ¼ oz

## CJK seal marks

Guild seals are pressed in cinnabar paste; clerks read them right to left.

| Seal | Reading | Office |
| --- | --- | --- |
| 朱砂印 | Zhūshā yìn | Cinnabar seal, Vermilion Assay Guild |
| 赤鉄 | Chìtiě | Red Iron house, Ironstreak Cut |
| 玻璃山 | Bōlí shān | Glass Caldera weigh-house |
| 辰砂 | Chénshā | old name for cinnabar, still on ledgers |

## Precomposed vs combining

- Precomposed: **é** · **ü** · **ñ** · **Ç**
- Combining: **e&#x301;** · **u&#x308;** · **n&#x303;** — built as e + U+0301 and u + U+0308; identical on the plate, two code points underneath

## Literal HTML entities (must render as text)

- Ampersand, literal: `Vane &amp; Sons Assay` and inline Vane &amp; Sons Assay
- Apostrophe, literal: assayer&#x27;s thumbprint · the widow&#x27;s pawnshop
- Copyright, literal: &copy; Vermilion Assay Guild, year 812
- Em dash entity, literal: streak scarlet &mdash; price doubled

> "If a note shows a fat ampersand where `&amp;` should sit, the parser is eating your ledger." — guild clerk, resigned

```text
UTF-8 spot-check: 2–2.5 °C ± 0.5 % — 朱砂 — ⚖️ — ✓
entity spot-check: &amp; &#x27; &copy; &mdash;
```

Back to [Welcome](welcome.md) · [Formatting Smoke Test](formatting.md)