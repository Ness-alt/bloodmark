#!/usr/bin/env python3
"""Bloodmark smoke rig (Python 3 standard library only, no network).

Default mode copies sandbox_notes/ into a fresh /tmp vault and exercises the
BLOODMARK_* CLI contract plus vault immutability.  --screenshots adds native
headless PNG renders with pixel sanity checks.  --live is opt-in and drives
the real window through osascript/System Events (SKIPs on missing permission).
"""

from __future__ import annotations

import argparse
import atexit
import hashlib
import json
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SANDBOX = ROOT / "sandbox_notes"
ARTIFACTS = ROOT / "artifacts" / "smoke"
DEFAULT_BIN = "/tmp/bloodmark"

NOTES = [
    ("welcome.md", 50),
    ("formatting.md", 50),
    ("rock_world/minerals/almandine.md", 50),
    ("rock_world/stress/giant_ledger.md", 1000),
    ("utf8_entities.md", 50),
]

BAD_OPENS = [
    ("traversal", "../escape.md", "traversal"),
    ("absolute", "/etc/passwd.md", "absolute"),
    ("not_markdown", "notes.txt", "not_markdown"),
]

TRAP_RE = re.compile(r"(trap|panic|failure|error)", re.IGNORECASE)
BENIGN_STDERR = [
    re.compile(r"^\s*$"),
]

TEMP_DIRS: list[Path] = []
ACTIVE_APPS: list["AppProc"] = []


def cleanup_all() -> None:
    for app in list(ACTIVE_APPS):
        try:
            app.stop()
        except Exception:
            pass
    for d in list(TEMP_DIRS):
        try:
            shutil.rmtree(d, ignore_errors=True)
        except Exception:
            pass


atexit.register(cleanup_all)


class Result:
    def __init__(self, check: str, status: str, detail: str = "", load_ms=None):
        self.check = check
        self.status = status
        self.detail = detail
        self.load_ms = load_ms

    def as_dict(self) -> dict:
        d = {"check": self.check, "status": self.status, "detail": self.detail}
        if self.load_ms is not None:
            d["load_ms"] = self.load_ms
        return d


class AppProc:
    """A launched GUI app with line-pumping stdout/stderr readers."""

    def __init__(self, binary: str, args: list[str], cwd: Path):
        self.binary = str(binary)
        self.args = list(args)
        self.cwd = str(cwd)
        self.stdout_lines: list[str] = []
        self.stderr_lines: list[str] = []
        self.cond = threading.Condition()
        self.proc = subprocess.Popen(
            [self.binary, *self.args],
            cwd=self.cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            start_new_session=True,
        )
        ACTIVE_APPS.append(self)
        self._threads = []
        for stream, sink in ((self.proc.stdout, self.stdout_lines), (self.proc.stderr, self.stderr_lines)):
            t = threading.Thread(target=self._pump, args=(stream, sink), daemon=True)
            t.start()
            self._threads.append(t)

    def _pump(self, stream, sink: list[str]) -> None:
        try:
            for line in stream:
                text = line.rstrip("\r\n")
                with self.cond:
                    sink.append(text)
                    self.cond.notify_all()
        except Exception:
            pass
        finally:
            with self.cond:
                self.cond.notify_all()

    def wait_line(self, pred, timeout: float) -> str | None:
        deadline = time.monotonic() + timeout
        idx = 0
        with self.cond:
            while True:
                while idx < len(self.stdout_lines):
                    line = self.stdout_lines[idx]
                    idx += 1
                    if pred(line):
                        return line
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                self.cond.wait(remaining)

    def wait_new_lines(self, start_index: int, pred, timeout: float) -> tuple[int, str | None]:
        """Wait for a matching stdout line at or after start_index; return (next_index, line)."""
        deadline = time.monotonic() + timeout
        idx = start_index
        with self.cond:
            while True:
                while idx < len(self.stdout_lines):
                    line = self.stdout_lines[idx]
                    idx += 1
                    if pred(line):
                        return idx, line
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return idx, None
                self.cond.wait(remaining)

    def stdout_count(self) -> int:
        with self.cond:
            return len(self.stdout_lines)

    def alive(self) -> bool:
        return self.proc.poll() is None

    def stop(self) -> None:
        if self.proc.poll() is None:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                try:
                    self.proc.terminate()
                except Exception:
                    pass
            try:
                self.proc.wait(timeout=2.5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
                except (ProcessLookupError, PermissionError, Exception):
                    try:
                        self.proc.kill()
                    except Exception:
                        pass
                try:
                    self.proc.wait(timeout=2.5)
                except subprocess.TimeoutExpired:
                    pass
        for t in self._threads:
            t.join(timeout=1.0)
        if self in ACTIVE_APPS:
            ACTIVE_APPS.remove(self)

    def stderr_traps(self) -> list[str]:
        out = []
        for line in list(self.stderr_lines):
            if not TRAP_RE.search(line):
                continue
            if any(b.search(line) for b in BENIGN_STDERR):
                continue
            out.append(line)
        return out


def parse_record(line: str) -> dict:
    rec = {}
    for part in line.strip().split():
        if "=" in part:
            k, v = part.split("=", 1)
            rec[k] = v
    return rec


def make_temp_vault() -> Path:
    base = Path(tempfile.mkdtemp(prefix="bloodmark_smoke_", dir="/tmp"))
    TEMP_DIRS.append(base)
    shutil.copytree(SANDBOX, base / "sandbox_notes")
    # The wordmark font is registered by CWD-relative path (AGENTS.md asset exception); mirror it.
    font = ROOT / "app" / "assets" / "Astloch-Bold.ttf"
    if font.exists():
        (base / "app" / "assets").mkdir(parents=True, exist_ok=True)
        shutil.copy2(font, base / "app" / "assets" / font.name)
    return base


def vault_manifest(vault: Path) -> tuple[str, list[tuple[str, str, str]]]:
    items: list[tuple[str, str, str]] = []
    for p in sorted(vault.rglob("*")):
        rel = p.relative_to(vault).as_posix()
        if p.is_symlink():
            items.append((rel, "link", os.readlink(p)))
        elif p.is_dir():
            items.append((rel, "dir", ""))
        elif p.is_file():
            items.append((rel, "file", hashlib.sha256(p.read_bytes()).hexdigest()))
    h = hashlib.sha256()
    for rel, kind, val in items:
        h.update(f"{kind}:{rel}:{val}\n".encode("utf-8"))
    return h.hexdigest(), items


def run_wrong_cwd(binary: str, results: list[Result]) -> None:
    empty = Path(tempfile.mkdtemp(prefix="bloodmark_smoke_empty_", dir="/tmp"))
    TEMP_DIRS.append(empty)
    app = AppProc(binary, [], empty)
    try:
        line = app.wait_line(lambda l: "BLOODMARK_ERROR" in l, 8.0)
        if line is None:
            results.append(Result("wrong_cwd:no_sandbox", "FAIL", "no BLOODMARK_ERROR within 8s; alive=%s" % app.alive()))
            return
        rec = parse_record(line)
        if rec.get("fatal") != "no_sandbox":
            results.append(Result("wrong_cwd:no_sandbox", "FAIL", "unexpected line: %s" % line))
            return
        time.sleep(2.0)
        if not app.alive():
            results.append(Result("wrong_cwd:no_sandbox", "FAIL", "fatal=no_sandbox printed but process exited within 2s"))
            return
        results.append(Result("wrong_cwd:no_sandbox", "PASS", "fatal=no_sandbox, alive after 2s"))
    finally:
        app.stop()


def run_open_check(binary: str, rel: str, limit_ms: float, cwd: Path, results: list[Result]) -> None:
    app = AppProc(binary, ["--open", rel], cwd)
    check = f"open:{rel}"
    try:
        line = app.wait_line(lambda l: l.startswith("BLOODMARK_READY ") or l.startswith("BLOODMARK_ERROR "), 10.0)
        if line is None:
            results.append(Result(check, "FAIL", "no READY within 10s; alive=%s exit=%s" % (app.alive(), app.proc.poll())))
            return
        if line.startswith("BLOODMARK_ERROR "):
            results.append(Result(check, "FAIL", "got error line: %s" % line))
            return
        rec = parse_record(line)
        note_ok = rec.get("note") == rel
        try:
            load_ms = float(rec.get("load_ms", "nan"))
        except ValueError:
            load_ms = float("nan")
        blocks = rec.get("blocks", "?")
        problems = []
        if not note_ok:
            problems.append(f"note={rec.get('note')!r} != {rel!r}")
        if not (load_ms == load_ms) or load_ms >= limit_ms:
            problems.append(f"load_ms={load_ms} >= {limit_ms:g}")
        # stop first so reader threads drain stderr completely
        app.stop()
        traps = app.stderr_traps()
        if traps:
            problems.append("stderr trap: " + " | ".join(traps[:3]))
        detail = f"load_ms={load_ms:.2f} (limit {limit_ms:g}) blocks={blocks} stderr={'clean' if not traps else 'TRAP'}"
        if problems:
            detail += " :: " + "; ".join(problems)
        results.append(Result(check, "FAIL" if problems else "PASS", detail, None if load_ms != load_ms else round(load_ms, 2)))
    finally:
        app.stop()


def run_bad_open(binary: str, label: str, rel: str, expected_reason: str, cwd: Path, results: list[Result]) -> None:
    app = AppProc(binary, ["--open", rel], cwd)
    check = f"reject:{label}({rel})"
    try:
        line = app.wait_line(lambda l: l.startswith("BLOODMARK_ERROR ") or l.startswith("BLOODMARK_READY "), 10.0)
        if line is None:
            results.append(Result(check, "FAIL", "no ERROR within 10s; alive=%s" % app.alive()))
            return
        rec = parse_record(line)
        if not line.startswith("BLOODMARK_ERROR ") or rec.get("reason") != expected_reason:
            results.append(Result(check, "FAIL", f"expected reason={expected_reason}, got: {line}"))
            return
        time.sleep(0.6)
        if not app.alive():
            results.append(Result(check, "FAIL", f"reason={expected_reason} correct but app exited"))
            return
        app.stop()
        traps = app.stderr_traps()
        if traps:
            results.append(Result(check, "FAIL", f"reason={expected_reason}, alive, stderr trap: {traps[0]}"))
            return
        results.append(Result(check, "PASS", f"reason={expected_reason}, alive"))
    finally:
        app.stop()


# ---------------------------------------------------------------- PNG parsing

class PngImage:
    def __init__(self, width: int, height: int, bpp: int, rows: list[bytes]):
        self.width = width
        self.height = height
        self.bpp = bpp
        self.rows = rows

    def pixel(self, x: int, y: int) -> tuple[int, int, int]:
        off = x * self.bpp
        row = self.rows[y]
        return row[off], row[off + 1], row[off + 2]


def decode_png(data: bytes) -> PngImage:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    pos = 8
    width = height = bit_depth = color_type = interlace = None
    idat = bytearray()
    while pos + 8 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width = int.from_bytes(chunk[0:4], "big")
            height = int.from_bytes(chunk[4:8], "big")
            bit_depth = chunk[8]
            color_type = chunk[9]
            compression = chunk[10]
            filt = chunk[11]
            interlace = chunk[12]
            if compression != 0 or filt != 0:
                raise ValueError("unsupported PNG compression/filter method")
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if width is None or height is None:
        raise ValueError("missing IHDR")
    if bit_depth != 8:
        raise ValueError(f"unsupported bit depth {bit_depth} (need 8)")
    if color_type == 6:
        bpp = 4
    elif color_type == 2:
        bpp = 3
    else:
        raise ValueError(f"unsupported color type {color_type} (need RGB or RGBA)")
    if interlace != 0:
        raise ValueError("interlaced PNG not supported")
    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    expected = height * (stride + 1)
    if len(raw) != expected:
        raise ValueError(f"PNG data length {len(raw)} != expected {expected}")
    rows: list[bytes] = []
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ft = raw[p]
        p += 1
        line = raw[p:p + stride]
        p += stride
        row = bytearray(stride)
        if ft == 0:
            row[:] = line
        elif ft == 1:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (line[i] + a) & 255
        elif ft == 2:
            for i in range(stride):
                row[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pp = a + b - c
                pa = abs(pp - a)
                pb = abs(pp - b)
                pc = abs(pp - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (line[i] + pred) & 255
        else:
            raise ValueError(f"unsupported PNG filter {ft}")
        rows.append(bytes(row))
        prev = row
    return PngImage(width, height, bpp, rows)


def lum(rgb: tuple[int, int, int]) -> float:
    return (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255.0


def is_crimson(r: int, g: int, b: int) -> bool:
    return r >= 110 and r > g * 1.5 + 15 and r > b * 1.2 + 10


def analyze_image(img: PngImage) -> dict:
    w, h, bpp = img.width, img.height, img.bpp
    # Chrome strips: top bar (38 logical px), sidebar (260 logical px), status bar (25 logical px).
    scale = 2 if h >= 1000 else 1
    top_h = 38 * scale
    side_w = 260 * scale
    status_h = 25 * scale
    chrome: list[float] = []

    def sample_rect(x0, y0, x1, y1, sx, sy):
        x0 = max(0, min(w, x0)); x1 = max(0, min(w, x1))
        y0 = max(0, min(h, y0)); y1 = max(0, min(h, y1))
        for y in range(y0, y1, sy):
            row = img.rows[y]
            for x in range(x0, x1, sx):
                off = x * bpp
                chrome.append((0.2126 * row[off] + 0.7152 * row[off + 1] + 0.0722 * row[off + 2]) / 255.0)

    sample_rect(0, 2, w, max(3, top_h - 2), max(1, w // 160), max(1, top_h // 18))
    sample_rect(1, top_h + 2, side_w - 2, h - status_h - 2, max(1, side_w // 120), max(1, (h - top_h - status_h) // 70))
    sample_rect(0, h - status_h + 1, w, h - 1, max(1, w // 160), max(1, status_h // 10))
    median_lum = statistics.median(chrome) if chrome else 0.0

    # Whole-image variance (luminance) on a grid sample.
    vals: list[float] = []
    step = 7
    for y in range(0, h, step):
        row = img.rows[y]
        for x in range(0, w, step):
            off = x * bpp
            vals.append((0.2126 * row[off] + 0.7152 * row[off + 1] + 0.0722 * row[off + 2]) / 255.0)
    mean = sum(vals) / len(vals) if vals else 0.0
    variance = sum((v - mean) ** 2 for v in vals) / len(vals) if vals else 0.0
    bright = sum(1 for v in vals if v > 0.35)

    # Crimson-ish pixels in sidebar/left area where the selected row bar lives.
    crimson = 0
    xs = range(0, min(w, side_w + 80 * scale), max(1, scale))
    ys = range(top_h, h - status_h, max(1, scale))
    for y in ys:
        row = img.rows[y]
        for x in xs:
            off = x * bpp
            if is_crimson(row[off], row[off + 1], row[off + 2]):
                crimson += 1
    return {
        "width": w,
        "height": h,
        "median_chrome_lum": round(median_lum, 4),
        "luminance_variance": round(variance, 6),
        "bright_samples": bright,
        "crimson_pixels": crimson,
    }


def slug_for(rel: str) -> str:
    base = rel[:-3] if rel.endswith(".md") else rel
    return base.replace("/", "_")


def run_headless_render(binary: str, rel: str, out_png: Path, cwd: Path, timeout: float = 90.0) -> tuple[bool, str]:
    if out_png.exists():
        out_png.unlink()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(binary), "--open", rel, "--headless-render", str(out_png), "--frames", "3"]
    try:
        res = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"headless render timed out after {timeout:g}s"
    except OSError as e:
        return False, f"headless render failed to start: {e}"
    out = (res.stdout or "") + (res.stderr or "")
    ok = res.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0 and "saved PNG:" in (res.stdout or "")
    if not ok:
        tail = " | ".join(out.strip().splitlines()[-4:])
        return False, f"rc={res.returncode} size={out_png.stat().st_size if out_png.exists() else 0} output={tail}"
    return True, out.strip()


def find_window_id_jxa(pid: int) -> tuple[int | None, str]:
    script = (
        'ObjC.import("CoreGraphics");'
        'var arr = ObjC.deepUnwrap($.CGWindowListCopyWindowInfo($.kCGWindowListOptionOnScreenOnly, 0));'
        'var pid = ' + str(pid) + ';'
        'var found = [];'
        'for (var i = 0; i < arr.length; i++) {'
        '  var w = arr[i];'
        '  if (w.kCGWindowOwnerPID == pid && (w.kCGWindowLayer == 0 || w.kCGWindowLayer == undefined)) {'
        '    found.push(w.kCGWindowNumber);'
        '  }'
        '}'
        'found.join(",");'
    )
    try:
        res = subprocess.run(["osascript", "-l", "JavaScript", "-e", script], capture_output=True, text=True, timeout=10)
    except Exception as e:
        return None, str(e)
    txt = (res.stdout or "").strip()
    if res.returncode != 0 or not txt:
        err = ((res.stderr or "") + " " + txt).strip()
        return None, err or f"osascript rc={res.returncode}"
    first = txt.split(",")[0].strip()
    try:
        return int(first), ""
    except ValueError:
        return None, f"bad window id: {txt}"


def fallback_screencapture(binary: str, rel: str, out_png: Path, cwd: Path) -> tuple[bool, str]:
    if shutil.which("screencapture") is None:
        return False, "screencapture not found"
    app = AppProc(binary, ["--open", rel], cwd)
    try:
        line = app.wait_line(lambda l: l.startswith("BLOODMARK_READY "), 10.0)
        if line is None:
            return False, "fallback: no READY from GUI launch"
        time.sleep(1.2)
        wid, werr = find_window_id_jxa(app.proc.pid)
        if wid is None:
            return False, f"fallback: no window id ({werr})"
        try:
            res = subprocess.run(
                ["screencapture", "-x", "-l" + str(wid), "-t", "png", str(out_png)],
                capture_output=True, text=True, timeout=12,
            )
        except subprocess.TimeoutExpired:
            return False, "fallback: screencapture timed out"
        err = ((res.stderr or "") + " " + (res.stdout or "")).strip()
        ok = res.returncode == 0 and out_png.exists() and out_png.stat().st_size > 0
        if not ok:
            return False, "fallback: " + (err or f"screencapture rc={res.returncode}")
        return True, "captured via screencapture"
    finally:
        app.stop()


def run_screenshots(binary: str, cwd: Path, args, results: list[Result], report: dict) -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    report["screenshots"] = []
    for rel, _limit in NOTES:
        slug = slug_for(rel)
        out_png = ARTIFACTS / f"{slug}.png"
        check = f"shot:{rel}"
        ok, detail = run_headless_render(binary, rel, out_png, cwd)
        mode = "headless"
        if not ok:
            fb_ok, fb_detail = fallback_screencapture(binary, rel, out_png, cwd)
            if fb_ok:
                ok, detail, mode = True, fb_detail, "screencapture"
            else:
                results.append(Result(check, "SKIP", f"headless: {detail}; {fb_detail}"))
                report["screenshots"].append({"note": rel, "path": str(out_png), "status": "SKIP", "detail": detail})
                continue
        try:
            data = out_png.read_bytes()
            img = decode_png(data)
            metrics = analyze_image(img)
        except Exception as e:
            results.append(Result(check, "FAIL", f"PNG decode failed: {e}"))
            report["screenshots"].append({"note": rel, "path": str(out_png), "status": "FAIL", "detail": f"decode: {e}"})
            continue
        problems = []
        if metrics["median_chrome_lum"] >= 0.12:
            problems.append(f"chrome too bright median_lum={metrics['median_chrome_lum']}")
        if metrics["luminance_variance"] <= 1e-4:
            problems.append(f"image too uniform var={metrics['luminance_variance']}")
        if metrics["bright_samples"] < 5:
            problems.append(f"almost no bright text samples ({metrics['bright_samples']})")
        if metrics["crimson_pixels"] <= 0:
            problems.append("no crimson selected-row pixels found")
        mdetail = (
            f"{metrics['width']}x{metrics['height']} mode={mode} "
            f"median_chrome_lum={metrics['median_chrome_lum']} var={metrics['luminance_variance']} "
            f"bright={metrics['bright_samples']} crimson={metrics['crimson_pixels']}"
        )
        if problems:
            mdetail += " :: " + "; ".join(problems)
        status = "FAIL" if problems else "PASS"
        results.append(Result(check, status, mdetail))
        report["screenshots"].append({
            "note": rel, "path": str(out_png), "status": status, "mode": mode, "metrics": metrics,
        })
        report["artifacts"].append(str(out_png))


# ---------------------------------------------------------------- live mode

PERM_MARKERS = (
    "assistive access",
    "accessibility",
    "not allowed to send keystrokes",
    "not allowed assistive",
    "not authorized to send apple events",
    "(-1743)",
    "(-25211)",
    "error 1002",
)


class PermissionDenied(Exception):
    pass


def run_osa(script: str, timeout: float = 10.0) -> tuple[bool, str]:
    if shutil.which("osascript") is None:
        raise PermissionDenied("osascript not found")
    try:
        res = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "osascript timed out"
    out = ((res.stdout or "") + " " + (res.stderr or "")).strip()
    low = out.lower()
    if any(m in low for m in PERM_MARKERS):
        raise PermissionDenied(out or f"osascript rc={res.returncode}")
    if res.returncode != 0:
        return False, out or f"osascript rc={res.returncode}"
    return True, out


def guarded_action(pid: int, action_script: str) -> tuple[str, str]:
    """Focus the app, verify process-level frontmost pid in the SAME osascript,
    and only then run action_script (keys/click).  Never relies on AX window 1.

    Returns (kind, detail) with kind in {"sent", "focus", "error"}.
    Raises PermissionDenied when Accessibility/Automation permission is missing.
    """
    script = (
        'tell application "System Events"\n'
        f'  set p to first process whose unix id is {pid}\n'
        '  set frontmost of p to true\n'
        '  delay 0.25\n'
        '  set fp to first process whose frontmost is true\n'
        f'  if (unix id of fp) is not {pid} then\n'
        '    return "FOCUSMISMATCH:" & (unix id of fp as text)\n'
        '  end if\n'
        f'  {action_script}\n'
        '  return "ACTION_SENT"\n'
        'end tell'
    )
    ok, out = run_osa(script)
    if not ok:
        return "error", out
    if out.startswith("FOCUSMISMATCH"):
        return "focus", out
    if "ACTION_SENT" in out:
        return "sent", "sent"
    return "error", out


def find_window_bounds_jxa(pid: int) -> tuple[tuple[float, float, float, float] | None, str]:
    script = (
        'ObjC.import("CoreGraphics");'
        'var arr = ObjC.deepUnwrap($.CGWindowListCopyWindowInfo($.kCGWindowListOptionOnScreenOnly, 0));'
        f'var pid = {pid};'
        'var out = "";'
        'for (var i = 0; i < arr.length; i++) {'
        '  var w = arr[i];'
        '  if (w.kCGWindowOwnerPID == pid && (w.kCGWindowLayer == 0 || w.kCGWindowLayer == undefined)) {'
        '    var b = w.kCGWindowBounds;'
        '    out = b.X + "," + b.Y + "," + b.Width + "," + b.Height;'
        '    break;'
        '  }'
        '}'
        'out;'
    )
    try:
        res = subprocess.run(["osascript", "-l", "JavaScript", "-e", script], capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return None, "JXA window bounds timed out"
    txt = (res.stdout or "").strip()
    if res.returncode != 0 or not txt:
        err = ((res.stderr or "") + " " + txt).strip()
        return None, err or f"JXA rc={res.returncode}"
    parts = [p.strip() for p in txt.split(",")]
    if len(parts) != 4:
        return None, f"bad window bounds: {txt}"
    try:
        x, y, w, h = (float(p) for p in parts)
        if w <= 0 or h <= 0:
            return None, f"empty window bounds: {txt}"
        return (x, y, w, h), ""
    except ValueError:
        return None, f"bad window bounds: {txt}"


def run_live(binary: str, cwd: Path, results: list[Result], report: dict) -> None:
    report["live"] = []
    remaining = [
        "live:nav_down",
        "live:nav_up",
        "live:filter_slash",
        "live:edit_save",
        "live:quit_guard",
    ]

    def record(check: str, status: str, detail: str):
        results.append(Result(check, status, detail))
        report["live"].append({"check": check, "status": status, "detail": detail})
        if check in remaining:
            remaining.remove(check)

    def not_sent(check: str, kind: str, detail: str):
        if kind == "focus":
            extra = detail.split(":", 1)[1].strip() if ":" in detail else ""
            msg = "could not focus app; keys not sent"
            if extra:
                msg += f" (frontmost pid {extra})"
        else:
            msg = f"keys not sent (focus/permission): {detail}"
        record(check, "SKIP", msg)

    def click_window(app: AppProc) -> tuple[str, str]:
        bounds, err = find_window_bounds_jxa(app.proc.pid)
        if bounds is None:
            return "error", f"no app window bounds from CGWindowList ({err})"
        x, y, w, h = bounds
        cx = x + min(430.0, max(60.0, w * 0.4))
        cy = y + min(70.0, max(30.0, h * 0.1))
        return guarded_action(app.proc.pid, f"click at {{{cx}, {cy}}}")

    try:
        # --- navigation on a fresh app
        app = AppProc(binary, ["--open", "welcome.md"], cwd)
        try:
            ready = app.wait_line(lambda l: l.startswith("BLOODMARK_READY "), 10.0)
            if ready is None:
                record("live:nav_down", "FAIL", "initial READY missing")
                record("live:nav_up", "FAIL", "initial READY missing")
                record("live:filter_slash", "FAIL", "initial READY missing")
            else:
                current_note = "welcome.md"

                # Down
                idx = app.stdout_count()
                kind, detail = guarded_action(app.proc.pid, "key code 125")
                if kind != "sent":
                    not_sent("live:nav_down", kind, detail)
                else:
                    idx, line = app.wait_new_lines(idx, lambda l: l.startswith("BLOODMARK_READY "), 5.0)
                    if line is None:
                        record("live:nav_down", "FAIL", "keys sent, app did not react: no READY after Down key")
                    else:
                        r1 = parse_record(line)
                        if r1.get("note") == current_note:
                            record("live:nav_down", "FAIL", f"keys sent, app did not react: Down kept note={current_note}")
                        else:
                            current_note = r1.get("note", current_note)
                            record("live:nav_down", "PASS", f"note={current_note} load_ms={r1.get('load_ms')} blocks={r1.get('blocks')}")

                # Up
                if app.alive():
                    idx = app.stdout_count()
                    kind, detail = guarded_action(app.proc.pid, "key code 126")
                    if kind != "sent":
                        not_sent("live:nav_up", kind, detail)
                    else:
                        idx, line2 = app.wait_new_lines(idx, lambda l: l.startswith("BLOODMARK_READY "), 5.0)
                        if line2 is None:
                            record("live:nav_up", "FAIL", "keys sent, app did not react: no READY after Up key")
                        else:
                            r2 = parse_record(line2)
                            prev = current_note
                            if r2.get("note") == prev:
                                record("live:nav_up", "FAIL", f"keys sent, app did not react: Up kept note={prev}")
                            else:
                                current_note = r2.get("note", current_note)
                                record("live:nav_up", "PASS", f"note={current_note} (from {prev})")
                else:
                    record("live:nav_up", "FAIL", "app exited before Up key")

                # Filter: Cmd+K, type minerals/hem, then Down must open the filtered note.
                if app.alive():
                    idx = app.stdout_count()
                    kind, detail = guarded_action(
                        app.proc.pid,
                        'keystroke "k" using command down\n  delay 0.3\n  keystroke "minerals/hem"\n  delay 0.35',
                    )
                    if kind != "sent":
                        not_sent("live:filter_slash", kind, detail)
                    else:
                        time.sleep(0.3)
                        idx = app.stdout_count()
                        kind2, detail2 = guarded_action(app.proc.pid, "key code 125")
                        if kind2 != "sent":
                            not_sent("live:filter_slash", kind2, detail2)
                        else:
                            idx, linef = app.wait_new_lines(idx, lambda l: l.startswith("BLOODMARK_READY "), 5.0)
                            if linef is None:
                                record("live:filter_slash", "FAIL", "keys sent, app did not react: Down did not open filtered note")
                            else:
                                rf = parse_record(linef)
                                note_f = rf.get("note", "")
                                if "minerals/hem" in note_f:
                                    record("live:filter_slash", "PASS", f'filter "minerals/hem" + Down opened note={note_f}')
                                else:
                                    record("live:filter_slash", "FAIL", f"Down did not open filtered note (got note={note_f})")
                else:
                    record("live:filter_slash", "FAIL", "app exited before filter check")
        finally:
            app.stop()

        # --- edit + save
        target = cwd / "sandbox_notes" / "welcome.md"
        before_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        app = AppProc(binary, ["--open", "welcome.md"], cwd)
        try:
            ready = app.wait_line(lambda l: l.startswith("BLOODMARK_READY "), 10.0)
            if ready is None:
                record("live:edit_save", "FAIL", "initial READY missing")
            else:
                ckind, cdetail = click_window(app)
                if ckind != "sent":
                    not_sent("live:edit_save", ckind, cdetail)
                else:
                    kind, detail = guarded_action(app.proc.pid, 'keystroke "x"')
                    if kind != "sent":
                        not_sent("live:edit_save", kind, detail)
                    else:
                        kind, detail = guarded_action(app.proc.pid, 'keystroke "s" using command down')
                        if kind != "sent":
                            not_sent("live:edit_save", kind, detail)
                        else:
                            time.sleep(0.8)
                            after_sha = hashlib.sha256(target.read_bytes()).hexdigest()
                            if after_sha == before_sha:
                                record("live:edit_save", "FAIL", "keys sent, app did not react: Cmd+S did not change sandbox_notes/welcome.md on disk")
                            else:
                                record("live:edit_save", "PASS", f"welcome.md sha changed {before_sha[:10]}..{after_sha[:10]}")
        finally:
            app.stop()

        # --- Cmd+Q with unsaved edits stays alive
        app = AppProc(binary, ["--open", "welcome.md"], cwd)
        try:
            ready = app.wait_line(lambda l: l.startswith("BLOODMARK_READY "), 10.0)
            if ready is None:
                record("live:quit_guard", "FAIL", "initial READY missing")
            else:
                ckind, cdetail = click_window(app)
                if ckind != "sent":
                    not_sent("live:quit_guard", ckind, cdetail)
                else:
                    kind, detail = guarded_action(app.proc.pid, 'keystroke "q"')
                    if kind != "sent":
                        not_sent("live:quit_guard", kind, detail)
                    else:
                        kind, detail = guarded_action(app.proc.pid, 'keystroke "q" using command down')
                        if kind != "sent":
                            not_sent("live:quit_guard", kind, detail)
                        else:
                            time.sleep(1.5)
                            if app.alive():
                                record("live:quit_guard", "PASS", "process alive 1.5s after Cmd+Q with unsaved edits; killed safely")
                            else:
                                record("live:quit_guard", "FAIL", f"keys sent, app did not hold quit guard: process exited on Cmd+Q despite dirty edit (rc={app.proc.poll()})")
        finally:
            app.stop()
    except PermissionDenied as e:
        err = str(e)
        for name in list(remaining):
            record(name, "SKIP", f"keys not sent (focus/permission): {err}")

# ---------------------------------------------------------------- reporting

def print_table(results: list[Result]) -> None:
    headers = ["Check", "Status", "Detail"]
    rows = [[r.check, r.status, r.detail] for r in results]
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(sep)
    print("| " + " | ".join(headers[i].ljust(widths[i]) for i in range(3)) + " |")
    print(sep)
    for row in rows:
        print("| " + " | ".join(str(row[i]).ljust(widths[i]) for i in range(3)) + " |")
    print(sep)
    passed = sum(1 for r in results if r.status == "PASS")
    failed = sum(1 for r in results if r.status == "FAIL")
    skipped = sum(1 for r in results if r.status == "SKIP")
    print(f"Summary: {passed} passed, {failed} failed, {skipped} skipped")
    loads = [r for r in results if r.load_ms is not None]
    if loads:
        print("Load times: " + ", ".join(f"{r.check.replace('open:', '')}={r.load_ms:.2f}ms" for r in loads))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Bloodmark smoke rig")
    ap.add_argument("--bin", default=DEFAULT_BIN, help="path to bloodmark binary")
    ap.add_argument("--build", action="store_true", help="run `blood build -o <bin> app.main` from repo root first")
    ap.add_argument("--screenshots", action="store_true", help="add native headless screenshot render + pixel checks")
    ap.add_argument("--live", action="store_true", help="add opt-in osascript live-window checks")
    ap.add_argument("--json", action="store_true", help="write artifacts/smoke/report.json")
    ap.add_argument("--load-threshold", type=float, default=50.0, help="max load_ms for normal notes (default 50)")
    ap.add_argument("--ledger-threshold", type=float, default=1000.0, help="max load_ms for giant_ledger.md (default 1000)")
    args = ap.parse_args(argv)

    binary = args.bin
    results: list[Result] = []
    report: dict = {"binary": binary, "modes": {"screenshots": args.screenshots, "live": args.live}, "artifacts": []}

    if args.build:
        print(f"Building {binary} from {ROOT} ...")
        try:
            res = subprocess.run(["blood", "build", "-o", binary, "app.main"], cwd=str(ROOT), capture_output=True, text=True, timeout=600)
        except Exception as e:
            print(f"build failed: {e}")
            return 1
        if res.returncode != 0:
            print("build failed:")
            print((res.stdout or "") + (res.stderr or ""))
            return 1
        print("build ok")

    if not Path(binary).exists():
        print(f"error: binary not found: {binary} (pass --bin or --build)", file=sys.stderr)
        return 2

    base: Path | None = None
    try:
        if not SANDBOX.is_dir():
            print(f"error: sandbox_notes/ not found at {SANDBOX}", file=sys.stderr)
            return 2
        base = make_temp_vault()
        vault = base / "sandbox_notes"
        before_hash, before_items = vault_manifest(vault)

        # 1. wrong CWD
        run_wrong_cwd(binary, results)

        # 2. open each note
        for rel, default_limit in NOTES:
            if "giant_ledger" in rel:
                limit = args.ledger_threshold
            else:
                limit = args.load_threshold
            run_open_check(binary, rel, limit, base, results)

        # 4. bad path openings
        for label, rel, reason in BAD_OPENS:
            run_bad_open(binary, label, rel, reason, base, results)

        # 3. mutation check
        after_hash, after_items = vault_manifest(vault)
        if before_hash == after_hash:
            results.append(Result("vault:no_mutation", "PASS", f"sha256 identical ({len(before_items)} entries, {before_hash[:12]})"))
        else:
            diff = "entries differ"
            before_map = {x[0]: x for x in before_items}
            after_map = {x[0]: x for x in after_items}
            changed = [k for k in sorted(set(before_map) | set(after_map)) if before_map.get(k) != after_map.get(k)]
            results.append(Result("vault:no_mutation", "FAIL", f"sha256 changed; changed entries: {', '.join(changed[:8])}"))
        report["vault_sha256"] = after_hash

        # screenshots
        if args.screenshots:
            run_screenshots(binary, base, args, results, report)

        # live
        if args.live:
            run_live(binary, base, results, report)
    finally:
        if base is not None:
            try:
                cleanup_all()
            except Exception:
                pass

    print_table(results)
    report["results"] = [r.as_dict() for r in results]
    report["ok"] = not any(r.status == "FAIL" for r in results)
    if args.json:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        path = ARTIFACTS / "report.json"
        path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {path}")
    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())