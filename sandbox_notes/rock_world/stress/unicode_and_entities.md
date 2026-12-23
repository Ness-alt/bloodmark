---
title: Unicode &amp; Entities Torture Fixture
type: stress
tags: [rock_world, stress, unicode]
---

# Verdant — 朱砂 · العربية · עברית

朱砂 begins this block with multi-byte UTF-8 right at the boundary.
The same block ends with 朱砂

## Combining marks

café · Zürich · ñ · ä · é è

منطقۀ سرخ — an RTL snippet on its own line

שלום עולם — Hebrew RTL beside Latin text

| Mineral | 朱砂 | Streak |
| --- | --- | --- |
| Cinnabar | HgS | Scarlet — 朱红 |
| Obsidian | 黒曜石 | White ± 0.1 |

> «Vermilion» — 朱砂 &amp; &#x27;quotes&#x27; &copy; &mdash;
>
> RTL in a quote: مرحبا بالعالم

Literal entities stay literal: &amp; &#x27; &copy; &mdash; and <unclosed-tag>

°C ± — § € · ½ · 😀 · 朱砂

```text
fence boundary: 朱砂 starts the line
line ends with 朱砂
```

😀 begins the paragraph after the fence, and ¾ ends it — 朱砂

- 列表 item with combining mark: café
- RTL list item: مرحبا بالعالم

Valid link to [Cinnabar](../minerals/cinnabar.md) sits beside &amp; and &#x27;.

