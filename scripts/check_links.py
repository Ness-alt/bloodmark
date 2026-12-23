#!/usr/bin/env python3
"""Check relative Markdown links in generated vault output.

Broken deliberate links inside stress/broken_syntax.md are excluded by design.
Standard library only.
"""

import argparse
import os
import re
import sys

LINK_RE = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')


def iter_markdown(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def check(root):
    checked = 0
    broken = []
    files = 0
    skipped = []
    if not os.path.isdir(root):
        return files, checked, broken, skipped
    for path in iter_markdown(root):
        if os.path.basename(path) == "broken_syntax.md":
            skipped.append(path)
            continue
        files += 1
        with open(path, "r", encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        for lineno, line in enumerate(lines, 1):
            for match in LINK_RE.finditer(line):
                target = match.group(1).strip()
                if not target or target.startswith("#"):
                    continue
                low = target.lower()
                if low.startswith("http://") or low.startswith("https://") or low.startswith("mailto:"):
                    continue
                path_part = target.split("#", 1)[0].split("?", 1)[0]
                if not path_part:
                    continue
                checked += 1
                resolved = os.path.normpath(os.path.join(os.path.dirname(path), path_part))
                if not os.path.exists(resolved):
                    broken.append((path, lineno, target))
    return files, checked, broken, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check relative Markdown links under vault output.")
    parser.add_argument(
        "paths",
        nargs="*",
        default=[
            "sandbox_notes/rock_world/generated",
            "sandbox_notes/rock_world/stress",
        ],
    )
    args = parser.parse_args(argv)
    total_files = 0
    total_links = 0
    total_broken = []
    total_skipped = []
    for root in args.paths:
        files, checked, broken, skipped = check(root)
        total_files += files
        total_links += checked
        total_broken.extend(broken)
        total_skipped.extend(skipped)
        if skipped:
            for s in skipped:
                print("skipped deliberate broken fixture: " + s)
    print("files scanned: " + str(total_files))
    print("relative links checked: " + str(total_links))
    for path, lineno, target in total_broken:
        print("BROKEN " + path + ":" + str(lineno) + " -> " + target)
    print("broken relative links: " + str(len(total_broken)))
    return 1 if total_broken else 0


if __name__ == "__main__":
    sys.exit(main())