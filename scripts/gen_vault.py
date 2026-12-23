#!/usr/bin/env python3
"""Deterministic Vermilion Reach vault generator.

Zero-dependency Python 3 (standard library only, no network, no clock/uuid).
The same --seed and --count produce byte-identical output.

Scope guard: refuses to write anywhere outside ./sandbox_notes/.
"""

import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(HERE, "catalog.json")


def esc(value):
    """Escape HTML-significant characters the way the hero notes do."""
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("'", "&#x27;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def fnv1a64(text):
    h = 0xCBF29CE484222325
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return "{:016X}".format(h)


def load_catalog():
    with open(CATALOG_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


CATALOG = load_catalog()
MINERALS = CATALOG["minerals"]
MINES = CATALOG["mines"]
TRADERS = CATALOG["traders"]
MINERAL_BY_SLUG = {m["slug"]: m for m in MINERALS}
MINE_BY_SLUG = {m["slug"]: m for m in MINES}
TRADER_BY_SLUG = {t["slug"]: t for t in TRADERS}

CATS = [
    ("shipments", "shipment", "Shipment"),
    ("assays", "assay", "Assay"),
    ("bulletins", "bulletin", "Bulletin"),
    ("shaft_logs", "shaft_log", "Shaft Log"),
]
CAT_STEM = {folder: stem for folder, stem, _ in CATS}
CAT_LABEL = {folder: label for folder, _, label in CATS}

COUNTS = {}
WIDTH = 3


def mlink(slug):
    m = MINERAL_BY_SLUG[slug]
    return "[" + esc(m["title"]) + "](../../minerals/" + slug + ".md)"


def minelink(slug):
    m = MINE_BY_SLUG[slug]
    return "[" + esc(m["title"]) + "](../../mines/" + slug + ".md)"


def traderlink(slug):
    t = TRADER_BY_SLUG[slug]
    return "[" + esc(t["title"]) + "](../../traders/" + slug + ".md)"


def note_link(folder, idx):
    stem = CAT_STEM[folder]
    label = CAT_LABEL[folder]
    name = "{}_{:0{w}d}".format(stem, idx, w=WIDTH)
    num = "{:0{w}d}".format(idx, w=WIDTH)
    return "[" + label + " " + num + "](../" + folder + "/" + name + ".md)"


def cross_section(current, i):
    lines = ["## Cross-check", ""]
    for folder, stem, label in CATS:
        if folder == current:
            continue
        n = COUNTS.get(folder, 0)
        if n <= 0:
            continue
        idx = ((i * 7 + len(folder)) % n) + 1
        lines.append("- " + label + ": " + note_link(folder, idx))
    n = COUNTS.get(current, 0)
    if n > 1:
        lines.append("")
        lines.append("Neighbouring records in this file series:")
        lines.append("")
        if i > 1:
            lines.append("- Previous: " + note_link(current, i - 1))
        if i < n:
            lines.append("- Next: " + note_link(current, i + 1))
    return "\n".join(lines)


def split_counts(total):
    base = [("shipments", 100), ("assays", 80), ("bulletins", 50), ("shaft_logs", 30)]
    if total == 260:
        return {name: n for name, n in base}
    counts = {name: (total * n) // 260 for name, n in base}
    if total > 0:
        for name, _ in base:
            if counts[name] == 0 and total >= len(base):
                counts[name] = 1
        diff = total - sum(counts.values())
        order = [name for name, _ in base]
        step = 0
        while diff > 0:
            counts[order[step % len(order)]] += 1
            diff -= 1
            step += 1
        while diff < 0:
            for name in reversed(order):
                if diff == 0:
                    break
                if counts[name] > 1:
                    counts[name] -= 1
                    diff += 1
    return counts


SHIPMENT_DESTINATIONS = [
    "Red Quay",
    "Kiln Quarter",
    "Grey Quay",
    "Salt Road depot",
    "Iron Bar wharf",
]

SHIPMENT_QUOTES = [
    "The scale remembers what the tongue forgets.",
    "A sealed lot is a promise with a weight attached.",
    "Count the carts at dusk, not the stories at dawn.",
    "Every collar weight is a small argument settled early.",
]

HANDLING_NOTES = [
    "Re-weigh the sealed lots on the quay balance",
    "Check the wax seal against the guild register",
    "Log the consignee tally in the caravan book",
    "Wrap reactive parcels in wool and charcoal",
    "Confirm the night watch has the gate pass",
]

ASSAY_BANDS = [
    "bright scarlet band",
    "clean white streak",
    "cherry-red band",
    "orange-yellow flash",
    "brownish-red smear",
    "pale earthy trace",
]

ASSAY_VERDICTS = ["PASS", "PASS", "PASS", "RETEST"]

ASSAY_NOTES = [
    "Plate band matches the reference within one shade.",
    "A second pass on a fresh tile confirms the reading.",
    "Trace contamination noted; the lot is held for retest.",
    "Grain size is uniform; no false streak detected.",
]

BULLETIN_RUMORS = [
    "A lanternless barge was seen off Grey Quay before the tide turned; the guild clerk has opened a fresh column in the watch book.",
    "Two mule trains from the Salt Road arrived with their seals intact and their weights a full mark light.",
    "The Kiln Quarter benches are short of polishing sand, and brokers are quoting two marks over last week.",
    "A retort bank at the Drop was banked early after a blue flame was seen on the lower level.",
    "The Warden's night patrol counted eleven carts at the east gate and twelve at the weigh house.",
    "Carvers in Copper Crown are paying a premium for clean spotted stone, no questions at the signet desk.",
]

BULLETIN_QUOTES = [
    "Prices are a rumour with a scale attached.",
    "The plate does not lie; only the hand that carries it does.",
    "When the road is quiet, the ledger gets loud.",
    "A fair price is whatever the next cart will pay before dusk.",
]

SHAFT_TASKS = [
    "Inspect collar planking and windlass brake",
    "Sound the shaft walls at every level station",
    "Check the sump pump and lower ladder rungs",
    "Test the lamp flame at the level-two turn",
    "Verify the hazard boxes are sealed and counted",
    "Record the face grade on the slate board",
    "Confirm the red warning lamp burns at the bell",
    "Inspect the ventilation canvas and bellows rope",
]

SHAFT_HAZARDS = [
    "Loose roof at the turn: bar it before the shift enters.",
    "Dust hangs in the lamp flame: wet the floor before hauling.",
    "Gas pools in the low sump: test with a flame before descending.",
    "Fresh timber is slick: wear hobnails on the ladder.",
]

FENCE = chr(96) * 3


def quote_for_assay(mineral_title):
    return "The plate reads " + mineral_title + " by its band, not by its label."


def make_shipment(i, rng):
    lots = rng.randint(3, 5)
    carrier = rng.choice(TRADERS)
    destination = rng.choice(SHIPMENT_DESTINATIONS)
    rows = []
    canon = []
    total = 0
    first_mineral = None
    first_mine = None
    for lot in range(1, lots + 1):
        mineral = rng.choice(MINERALS)
        mine_slug = rng.choice(mineral["mines"])
        grade = rng.choice(mineral["grades"])
        mass = rng.randint(40, 640)
        marks = mass * mineral["base_marks"]
        total += mass
        if first_mineral is None:
            first_mineral = mineral
            first_mine = mine_slug
        rows.append(
            "| "
            + str(lot)
            + " | "
            + mlink(mineral["slug"])
            + " | "
            + minelink(mine_slug)
            + " | "
            + esc(grade)
            + " | "
            + str(mass)
            + " | "
            + str(marks)
            + " |"
        )
        canon.append(
            str(lot)
            + ":"
            + mineral["slug"]
            + ":"
            + mine_slug
            + ":"
            + grade
            + ":"
            + str(mass)
            + ":"
            + str(marks)
        )
    waybill = "SR-{:04d}".format(1000 + i * 17)
    checksum = fnv1a64("|".join([waybill, str(i), str(total)] + canon))
    consignee = first_mineral["trader"]
    handling = [rng.choice(HANDLING_NOTES) for _ in range(2)]
    quote = rng.choice(SHIPMENT_QUOTES)
    n = "{:0{w}d}".format(i, w=WIDTH)
    title = "Shipment {n} — {dest} manifest".format(n=n, dest=destination)
    lines = []
    lines.append("---")
    lines.append("title: " + esc(title))
    lines.append("type: shipment")
    lines.append("tags: [rock_world, generated, shipment, vermilion-reach, caravan]")
    lines.append("---")
    lines.append("")
    lines.append("# " + esc(title))
    lines.append("")
    lines.append(
        "**Waybill:** "
        + waybill
        + " · **Carrier:** "
        + traderlink(carrier["slug"])
        + " · **Consignee:** "
        + traderlink(consignee)
        + " · **Laden mass:** "
        + str(total)
        + " kg"
    )
    lines.append("")
    lines.append(
        esc(carrier["title"])
        + " signs for "
        + str(lots)
        + " sealed lots bound for "
        + destination
        + ", loaded from "
        + minelink(first_mine)
        + " and weighed at the collar before the cart gate opens."
    )
    lines.append("")
    lines.append("## Cargo manifest")
    lines.append("")
    lines.append("| Lot | Mineral | Origin | Grade | Mass (kg) | Marks |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    lines.extend(rows)
    lines.append("")
    lines.append("Laden mass totals **" + str(total) + " kg** across " + str(lots) + " lots.")
    lines.append("")
    lines.append("## Checksums")
    lines.append("")
    lines.append(FENCE + "text")
    lines.append("WAYBILL " + waybill)
    lines.append("LOTS " + str(lots))
    lines.append("LADEN-MASS " + str(total) + " kg")
    lines.append("MANIFEST-FNV64 " + checksum)
    lines.append(FENCE)
    lines.append("")
    lines.append("## Handling notes")
    lines.append("")
    lines.append("- [x] Collar weights stamped by " + traderlink(consignee))
    lines.append("- [ ] " + handling[0])
    lines.append("- [ ] " + handling[1])
    lines.append("- [ ] Stage " + str(lots) + " cart(s) at the collar for the dawn tide")
    lines.append("")
    lines.append("> \"" + quote + "\" — " + esc(carrier["title"]) + ", waybill " + waybill)
    lines.append("")
    lines.append(cross_section("shipments", i))
    return "\n".join(lines) + "\n"


def make_assay(i, rng):
    mineral = rng.choice(MINERALS)
    mine_slug = rng.choice(mineral["mines"])
    labour_slug = mineral["trader"]
    inspector_slug = rng.choice(MINE_BY_SLUG[mine_slug]["traders"])
    verdict = rng.choice(ASSAY_VERDICTS)
    band = rng.choice(ASSAY_BANDS)
    batch = rng.randint(1, 9)
    note = rng.choice(ASSAY_NOTES)
    checksum = fnv1a64(
        "assay|" + str(i) + "|" + mineral["slug"] + "|" + mine_slug + "|" + labour_slug + "|" + verdict
    )
    n = "{:0{w}d}".format(i, w=WIDTH)
    title = "Assay " + n + " — " + mineral["title"] + " streak plate"
    lines = []
    lines.append("---")
    lines.append("title: " + esc(title))
    lines.append("type: assay")
    lines.append("tags: [rock_world, generated, assay, vermilion-reach, streak-plate]")
    lines.append("---")
    lines.append("")
    lines.append("# " + esc(title))
    lines.append("")
    lines.append("**Sample:** " + mlink(mineral["slug"]) + " from " + minelink(mine_slug))
    lines.append("")
    lines.append(
        "**Plate house:** "
        + traderlink(labour_slug)
        + " · **Witness:** "
        + traderlink(inspector_slug)
        + " · **Result:** **"
        + verdict
        + "**"
    )
    lines.append("")
    lines.append(
        "A "
        + mineral["title"]
        + " sample from "
        + MINE_BY_SLUG[mine_slug]["title"]
        + " was streaked across an unglazed porcelain plate and weighed against the guild reference set. "
        + note
    )
    lines.append("")
    lines.append("## Plate readings")
    lines.append("")
    lines.append("| Test | Reference | Observed | Verdict |")
    lines.append("| --- | --- | --- | --- |")
    lines.append("| Formula | " + esc(mineral["formula"]) + " | " + esc(mineral["formula"]) + " | match |")
    lines.append("| Mohs hardness | " + esc(mineral["mohs"]) + " | " + esc(mineral["mohs"]) + " | within range |")
    lines.append("| Streak | " + esc(mineral["streak"]) + " | " + esc(band) + " | recorded |")
    lines.append("| Crystal system | " + esc(mineral["crystal_system"]) + " | " + esc(mineral["crystal_system"]) + " | noted |")
    lines.append("| Specific gravity | " + esc(mineral["specific_gravity"]) + " | " + esc(mineral["specific_gravity"]) + " | within tolerance |")
    lines.append("")
    lines.append("## Test output")
    lines.append("")
    lines.append(FENCE + "text")
    lines.append("STREAK-PLATE LOG " + n)
    lines.append("sample    : " + mineral["slug"] + " / " + mine_slug)
    lines.append("formula   : " + mineral["formula"])
    lines.append("mohs      : " + mineral["mohs"])
    lines.append("streak    : " + mineral["streak"])
    lines.append("plate     : unglazed porcelain, batch " + str(batch))
    lines.append("band      : " + band)
    lines.append("specific gravity: " + mineral["specific_gravity"])
    lines.append("verdict   : " + verdict)
    lines.append("seal      : FNV64-" + checksum)
    lines.append(FENCE)
    lines.append("")
    lines.append("## Disposition")
    lines.append("")
    lines.append(
        "- [x] Reference card pulled for "
        + mlink(mineral["slug"])
        + " from "
        + minelink(mine_slug)
    )
    lines.append("- [x] Witness signature logged by " + traderlink(inspector_slug))
    if verdict == "PASS":
        lines.append("- [x] Release ticket filed with " + traderlink(labour_slug))
        lines.append("- [ ] Archive the duplicate plate ticket")
    else:
        lines.append("- [ ] Hold the lot for a second plate")
        lines.append("- [ ] Notify " + traderlink(labour_slug) + " before the next bell")
    lines.append("")
    lines.append("> " + quote_for_assay(mineral["title"]))
    lines.append("")
    lines.append(cross_section("assays", i))
    return "\n".join(lines) + "\n"


def make_bulletin(i, rng):
    week = i
    start = rng.randint(0, len(MINERALS) - 1)
    rows = []
    moved = []
    for k in range(4):
        mineral = MINERALS[(start + k) % len(MINERALS)]
        change = rng.randint(-3, 5)
        if change == 0:
            change = 1
        last = mineral["base_marks"]
        now = max(1, last + change)
        diff = now - last
        shift = ("+" if diff > 0 else "") + str(diff)
        grade = mineral["grades"][0]
        rows.append(
            "| "
            + mlink(mineral["slug"])
            + " | "
            + esc(grade)
            + " | "
            + str(last)
            + " | "
            + str(now)
            + " | "
            + shift
            + " |"
        )
        moved.append((mineral, rng.choice(mineral["mines"])))
    rumor = rng.choice(BULLETIN_RUMORS)
    quote = rng.choice(BULLETIN_QUOTES)
    trader = rng.choice(TRADERS)
    checksum = fnv1a64("bulletin|" + str(i) + "|" + str(start) + "|" + rumor)
    n = "{:0{w}d}".format(i, w=WIDTH)
    title = "Bulletin " + n + " — Week " + str(week) + " market shift"
    lines = []
    lines.append("---")
    lines.append("title: " + esc(title))
    lines.append("type: bulletin")
    lines.append("tags: [rock_world, generated, bulletin, vermilion-reach, prices]")
    lines.append("---")
    lines.append("")
    lines.append("# " + esc(title))
    lines.append("")
    lines.append(
        "> **Rumour:** "
        + rumor
        + "\n>\n> — posted by "
        + traderlink(trader["slug"])
        + ", week "
        + str(week)
    )
    lines.append("")
    lines.append("## Posted prices")
    lines.append("")
    lines.append("| Mineral | Grade | Last week | This week | Shift |")
    lines.append("| --- | --- | --- | --- | --- |")
    lines.extend(rows)
    lines.append("")
    lines.append("Quoted in marks per ounce at the Red Quay counter; bulk ore is priced by the stone.")
    lines.append("")
    lines.append("## Where the stone moved")
    lines.append("")
    for mineral, mine_slug in moved:
        lines.append(
            "- "
            + mlink(mineral["slug"])
            + " — collared at "
            + minelink(mine_slug)
        )
    lines.append("")
    lines.append("## Market note")
    lines.append("")
    lines.append("> \"" + quote + "\" — " + traderlink(trader["slug"]))
    lines.append("")
    lines.append(
        "Checksum `"
        + checksum
        + "` · Filed against "
        + traderlink(trader["slug"])
        + " for week "
        + str(week)
        + "."
    )
    lines.append("")
    lines.append(cross_section("bulletins", i))
    return "\n".join(lines) + "\n"


def make_shaft_log(i, rng):
    mine = rng.choice(MINES)
    mineral = MINERAL_BY_SLUG[mine["primary"]]
    inspector_slug = rng.choice(mine["traders"])
    start = rng.randint(0, len(SHAFT_TASKS) - 1)
    chosen = [SHAFT_TASKS[(start + k) % len(SHAFT_TASKS)] for k in range(6)]
    states = [True, True, rng.choice([True, False]), rng.choice([True, False]), rng.choice([True, False]), False]
    hazard = rng.choice(SHAFT_HAZARDS)
    depth = rng.randint(24, 64)
    checksum = fnv1a64("shaft|" + str(i) + "|" + mine["slug"] + "|" + str(depth) + "|" + hazard)
    n = "{:0{w}d}".format(i, w=WIDTH)
    title = "Shaft Log " + n + " — " + mine["title"]
    lines = []
    lines.append("---")
    lines.append("title: " + esc(title))
    lines.append("type: shaft_log")
    lines.append("tags: [rock_world, generated, shaft-log, vermilion-reach, inspection]")
    lines.append("---")
    lines.append("")
    lines.append("# " + esc(title))
    lines.append("")
    lines.append(
        "**Mine:** "
        + minelink(mine["slug"])
        + " · **Primary mineral:** "
        + mlink(mineral["slug"])
        + " · **Inspector:** "
        + traderlink(inspector_slug)
    )
    lines.append("")
    lines.append(
        "Daily inspection of "
        + mine["title"]
        + " to a depth of "
        + str(depth)
        + " m below collar. The shift may enter only when every critical box is marked."
    )
    lines.append("")
    lines.append("## Daily tunnel inspection")
    lines.append("")
    for idx in range(len(chosen)):
        mark = "x" if states[idx] else " "
        lines.append("- [" + mark + "] " + chosen[idx])
    lines.append("")
    lines.append("## Shaft sketch")
    lines.append("")
    lines.append(FENCE + "text")
    lines.append("  collar  ══════════ 0 m")
    lines.append("  level 1 ────────── " + str(depth // 3) + " m")
    lines.append("  level 2 ────────── " + str((depth * 2) // 3) + " m")
    lines.append("  sump    ────────── " + str(depth) + " m")
    lines.append("  seal    : FNV64-" + checksum)
    lines.append(FENCE)
    lines.append("")
    lines.append("> ⚠️ " + hazard)
    lines.append("")
    lines.append("## Sign-off")
    lines.append("")
    lines.append("- [x] " + mine["title"] + " roster checked by " + traderlink(inspector_slug))
    lines.append("- [x] Linked mineral card reviewed: " + mlink(mineral["slug"]))
    lines.append("- [ ] File the log with the guild clerk before lamplight")
    lines.append("")
    lines.append(cross_section("shaft_logs", i))
    return "\n".join(lines) + "\n"


def make_giant_ledger():
    sections = 625
    lines = []
    for s in range(1, sections + 1):
        mineral = MINERALS[(s - 1) % len(MINERALS)]
        mine_slug = mineral["mines"][(s - 1) % len(mineral["mines"])]
        trader = TRADER_BY_SLUG[mineral["trader"]]
        entry = [
            ("# Giant Ledger — Vermilion Reach" if s == 1 else "## Ledger entry " + str(s) + " — " + mineral["title"]),
            "",
            "Entry " + str(s) + " records a sealed parcel of **" + esc(mineral["title"]) + "** moving through "
            + MINE_BY_SLUG[mine_slug]["title"] + " under the hand of " + esc(trader["title"]) + ".",
            "",
            "- Lot " + str(s) + "-A: " + esc(mineral["formula"]),
            "- Mohs hardness: " + mineral["mohs"] + "; streak: " + esc(mineral["streak"]),
            "- Origin: " + esc(MINE_BY_SLUG[mine_slug]["title"]),
            "",
            "| Field | Value |",
            "| --- | --- |",
            "| Entry | " + str(s) + " |",
            "| Mineral | " + esc(mineral["title"]) + " |",
            "| Trader | " + esc(trader["title"]) + " |",
            "",
            "> The ledger keeps its own weather: every entry is balanced before the next bell.",
            "",
            FENCE + "text",
            "LEDGER " + "{:04d}".format(s),
            "CHK " + fnv1a64("giant|" + str(s) + "|" + mineral["slug"]),
            FENCE,
            "",
            "### Notes",
            "",
            "1. Collar weight recorded at " + str(100 + (s * 13) % 800) + " kg.",
            "2. Grade bucket: " + esc(mineral["grades"][(s - 1) % len(mineral["grades"])]) + ".",
            "3. Seal verified at the weigh house.",
            "",
            "A long paragraph for scroll benchmarking, entry " + str(s)
            + ", repeats the lot markings and the trader's tally without claiming anything beyond the scale.",
            "",
            "- [x] Weigh and record the lot",
            "- [ ] Reconcile against the weekly bulletin",
            "",
            "| Check | State |",
            "| --- | --- |",
            "| Collar | sealed |",
            "| Quay | pending |",
            "",
            "See [" + esc(mineral["title"]) + "](../minerals/" + mineral["slug"] + ".md), ["
            + esc(MINE_BY_SLUG[mine_slug]["title"]) + "](../mines/" + mine_slug + ".md), and ["
            + esc(trader["title"]) + "](../traders/" + mineral["trader"] + ".md).",
            "---",
            "",
        ]
        lines.extend(entry)
    assert len(lines) == sections * 40, len(lines)
    return "\n".join(lines) + "\n"


def make_broken_syntax():
    lines = [
        "---",
        "title: Broken Syntax Torture Fixture",
        "type: stress",
        "tags: [rock_world, stress, broken]",
        "---",
        "",
        "# Broken Syntax Fixture",
        "",
        "Trailing spaces at the end of this line.   ",
        "And another line with three trailing spaces.   ",
        "",
        "## Ragged table",
        "",
        "| Column A | Column B | Column C |",
        "| --- | --- |",
        "| one | two | three |",
        "| only one |",
        "| a | b | c | d | e |",
        "| missing | cell |",
        "",
        "## Deeply nested list (10 levels)",
        "",
        "- level 1",
        "  - level 2",
        "    - level 3",
        "      - level 4",
        "        - level 5",
        "          - level 6",
        "            - level 7",
        "              - level 8",
        "                - level 9",
        "                  - level 10",
        "",
        "## Unclosed emphasis and links",
        "",
        "This **bold run never ends and the *italic also drifts.",
        "",
        "[this link label is never closed](../minerals/cinnabar.md",
        "",
        "[deliberately missing target](../minerals/does_not_exist.md)",
        "",
        "[deliberately missing directory](../mines/no_such_mine.md)",
        "",
        "[broken anchor](#nowhere)",
        "",
        "A stray closing bracket ] and a stray closing parenthesis ) float here.",
        "",
        "## Ragged task list",
        "",
        "- [x] checked task with trailing spaces   ",
        "- [ ] unchecked task   ",
        "- [y] invalid marker   ",
        "",
        "## Unclosed inline code",
        "",
        "This `inline code run never closes and continues to the next line",
        "",
        "## Unclosed blockquote",
        "",
        "> a quote that never gets a blank line before the next block",
        "a plain line glued to the quote",
        "",
        "## Unclosed fences",
        "",
        FENCE + "python",
        "def broken(:",
        "    return \"this fence never closes\"",
        "",
        "## Content after the unclosed fence",
        "",
        "This heading and paragraph sit inside the never-closed fence.",
        "| ragged | table | inside fence |",
        "| --- |",
        "",
    ]
    return "\n".join(lines) + "\n"


def make_unicode_entities():
    lines = [
        "---",
        "title: Unicode &amp; Entities Torture Fixture",
        "type: stress",
        "tags: [rock_world, stress, unicode]",
        "---",
        "",
        "# Verdant — 朱砂 · العربية · עברית",
        "",
        "朱砂 begins this block with multi-byte UTF-8 right at the boundary.",
        "The same block ends with 朱砂",
        "",
        "## Combining marks",
        "",
        "cafe\u0301 · Zu\u0308rich · n\u0303 · a\u0308 · e\u0301 e\u0300",
        "",
        "منطقۀ سرخ — an RTL snippet on its own line",
        "",
        "שלום עולם — Hebrew RTL beside Latin text",
        "",
        "| Mineral | 朱砂 | Streak |",
        "| --- | --- | --- |",
        "| Cinnabar | HgS | Scarlet — 朱红 |",
        "| Obsidian | 黒曜石 | White ± 0.1 |",
        "",
        "> «Vermilion» — 朱砂 &amp; &#x27;quotes&#x27; &copy; &mdash;",
        ">",
        "> RTL in a quote: مرحبا بالعالم",
        "",
        "Literal entities stay literal: &amp; &#x27; &copy; &mdash; and <unclosed-tag>",
        "",
        "°C ± — § € · ½ · 😀 · 朱砂",
        "",
        FENCE + "text",
        "fence boundary: 朱砂 starts the line",
        "line ends with 朱砂",
        FENCE,
        "",
        "😀 begins the paragraph after the fence, and ¾ ends it — 朱砂",
        "",
        "- 列表 item with combining mark: cafe\u0301",
        "- RTL list item: مرحبا بالعالم",
        "",
        "Valid link to [Cinnabar](../minerals/cinnabar.md) sits beside &amp; and &#x27;.",
        "",
    ]
    return "\n".join(lines) + "\n"


def repo_root():
    cwd = os.getcwd()
    if os.path.isdir(os.path.join(cwd, "sandbox_notes")):
        return cwd
    parent = os.path.dirname(HERE)
    if os.path.isdir(os.path.join(parent, "sandbox_notes")):
        return parent
    return cwd


def assert_inside_sandbox(raw_path, sandbox_root):
    if os.path.isabs(raw_path):
        target = raw_path
    else:
        target = os.path.join(os.getcwd(), raw_path)
    resolved = os.path.realpath(target)
    prefix = sandbox_root + os.sep
    if not resolved.startswith(prefix):
        raise SystemExit("refusing to write outside sandbox_notes/: " + resolved)
    return resolved


def write_text(path, content):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def generate_generated(out_dir, seed, count, counts):
    makers = {
        "shipments": make_shipment,
        "assays": make_assay,
        "bulletins": make_bulletin,
        "shaft_logs": make_shaft_log,
    }
    rng = random.Random(seed)
    written = []
    for folder, stem, _label in CATS:
        sub = os.path.join(out_dir, folder)
        os.makedirs(sub, exist_ok=True)
        for i in range(1, counts[folder] + 1):
            content = makers[folder](i, rng)
            name = "{}_{:0{w}d}.md".format(stem, i, w=WIDTH)
            path = os.path.join(sub, name)
            write_text(path, content)
            written.append(path)
    return written


def generate_stress(stress_dir, seed):
    write_text(os.path.join(stress_dir, "giant_ledger.md"), make_giant_ledger())
    write_text(os.path.join(stress_dir, "broken_syntax.md"), make_broken_syntax())
    write_text(os.path.join(stress_dir, "unicode_and_entities.md"), make_unicode_entities())
    return [
        os.path.join(stress_dir, "giant_ledger.md"),
        os.path.join(stress_dir, "broken_syntax.md"),
        os.path.join(stress_dir, "unicode_and_entities.md"),
    ]


def main(argv=None):
    global WIDTH, COUNTS
    parser = argparse.ArgumentParser(description="Generate the deterministic Vermilion Reach vault expansion.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--count", type=int, default=260)
    parser.add_argument("--out", default="sandbox_notes/rock_world/generated")
    parser.add_argument("--stress-out", default="sandbox_notes/rock_world/stress")
    args = parser.parse_args(argv)

    if args.count < 0:
        raise SystemExit("--count must be non-negative")

    root = repo_root()
    sandbox_root = os.path.realpath(os.path.join(root, "sandbox_notes"))
    out_dir = assert_inside_sandbox(args.out, sandbox_root)
    stress_dir = assert_inside_sandbox(args.stress_out, sandbox_root)

    WIDTH = max(3, len(str(max(1, args.count))))
    COUNTS = split_counts(args.count)

    generated = generate_generated(out_dir, args.seed, args.count, COUNTS)
    stress = generate_stress(stress_dir, args.seed)

    print("seed: " + str(args.seed))
    print("count: " + str(args.count))
    for folder, _stem, _label in CATS:
        print(folder + ": " + str(COUNTS[folder]))
    print("generated notes: " + str(len(generated)))
    print("stress files: " + str(len(stress)))
    print("out: " + out_dir)
    print("stress-out: " + stress_dir)


if __name__ == "__main__":
    main()