"""Read-only, dependency-free aggregation of ordinary Vodka launcher logs.

No paths, arbitrary raw lines, account names, DLL paths or local config values
are exported. A missing receipt is unknown, not a zero or proof of absence.
For a controlled per-frame benchmark use the existing perf-compare.py.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import statistics

BUILD = re.compile(r'vodka build version="([0-9A-Za-z.\-]+)" build="VODKA-BUILD-ID:([0-9a-f]{7,40}-[0-9]+);"')
WORLD = re.compile(r'minute \d+: in the world ([\d.]+) fps with ([\d.]+) ms a frame waiting for the GPU')
LOCAL = re.compile(r"card's own in use (\d+).*?its budget (\d+)")
KV = re.compile(r'\b([a-zA-Z_][a-zA-Z_0-9]*)=([0-9.]+|true|false)(?=[\s,;]|$)')
SETTINGS = {"upscaler", "upscaler_mode", "frame_generation", "frame_generator", "reflex",
            "draw_scale", "texture_detail", "async_compute_enabled"}
PROXY = re.compile(r'LogFrameGenSettings .*?input=(\w+), output=(\w+), provider=(\w+), enabled=(true|false)')
HITCH_FIELDS = ("dt_ms", "present_ms", "prep_ms", "gpu_wait_ms", "thin_wait_ms",
                "reflex_ms", "dlssfg_ms", "frame_wait_ms", "copyback_ms")
MESH_FIELDS = ("arenas", "arena_mb", "output_mb", "ring", "pool_mb", "grouped_prep",
               "mixed_prep", "fast", "wide_fast", "batch_limit")
XESS_INPUT_FIELDS = ("no_submission", "explicit_missing", "stale_epoch", "output_mismatch",
                     "flags_mismatch", "camera_unavailable", "invalid_guides", "enable_failed",
                     "tag_failed", "accepted", "history_reset", "sdk_present_failed")
XESS_INPUT = re.compile(r'input_receipts=InputReceipts \{([^}]+)\}')
DEVICE_CODES = re.compile(r'0x887a[0-9a-f]{4}\b', re.I)


def kv(line):
    result = {}
    for k, v in KV.findall(line):
        try:
            result[k] = (v == "true") if v in ("true", "false") else (float(v) if "." in v else int(v))
        except ValueError:
            continue
    return result


def summary(values):
    if not values:
        return None
    return {"samples": len(values), "min": min(values), "median": statistics.median(values), "max": max(values)}


class Session:
    def __init__(self):
        self.build = None
        self.version = None
        self.adapter = None
        self.settings = {}
        self.proxy_loaded = False
        self.proxy_fg_config = []
        self.mesh = []
        self.world, self.world_gpu, self.local, self.ram_free, self.commit_free = [], [], [], [], []
        self.hitches, self.draw_hitches = 0, []
        self.present = []
        self.dlss_on, self.dlss_running, self.dlss_rearm, self.dlss_pause = 0, Counter(), 0, 0
        self.xess_swapchain, self.xess_generated, self.xess_meter = 0, 0, 0
        self.xess_inputs = []
        self.fsr_intervals = []
        self.errors, self.freeze, self.stall, self.disk_full = 0, 0, 0, 0
        self.device_codes = set()
        self.title_shutdown, self.launcher_stopped = False, False

    def add(self, line):
        # Match engine receipts by their specific logger/text, not mere
        # availability advertisements or a third-party backend name.
        if m := BUILD.search(line):
            self.version, self.build = m.groups()
        if "host device: selected hardware adapter" in line:
            match = re.search(r'\bvendor=0x([0-9a-f]+) device=0x([0-9a-f]+) vram_mib=(\d+)', line, re.I)
            if match:
                self.adapter = {"pci": "%04x:%04x" % (int(match[1], 16), int(match[2], 16)),
                                "dedicated_mib": int(match[3])}
                driver = re.search(r'\bdriver_umd=([\d.]+)', line)
                if driver:
                    self.adapter["driver_umd"] = driver[1]
        if "options set:" in line:
            for part in line.split("options set:", 1)[1].split(","):
                key, sep, val = part.strip().partition("=")
                if sep and key in SETTINGS and re.fullmatch(r'[A-Za-z0-9 ._%\-]{1,40}', val):
                    self.settings[key] = val
        if ("HelixSR Scaler" in line and "loaded" in line) or "OptiScaler working as " in line:
            self.proxy_loaded = True
        if m := PROXY.search(line):
            self.proxy_fg_config.append(dict(zip(("input", "output", "provider", "enabled"), m.groups())))
        if "mesh emulation runtime buffers ready" in line:
            self.mesh.append({k: v for k, v in kv(line).items() if k in MESH_FIELDS})
        if "larp_gpu::sessionwatch:" in line and "minute " in line:
            if m := WORLD.search(line):
                self.world.append(float(m[1]))
                self.world_gpu.append(float(m[2]))
            if m := LOCAL.search(line):
                used, budget = map(int, m.groups())
                if budget > 0:
                    self.local.append((used, budget))
        if "larp_gpu::ram: PC memory:" in line:
            v = kv(line)
            if "ram_free_mb" in v:
                self.ram_free.append(v["ram_free_mb"])
            if "commit_free_mb" in v:
                self.commit_free.append(v["commit_free_mb"])
        if "larp_gpu::host: hitch: frame interval exceeded threshold" in line:
            self.hitches += 1
            v = kv(line)
            if v.get("draws", 0) >= 500:
                self.draw_hitches.append(v)
        if "application swap-chain presents (not compositor/display FPS)" in line:
            self.present.append(kv(line))
        if "larp_gpu::dlssfg:" in line:
            if "DLSS frame generation: on," in line and "Streamline presents" in line:
                self.dlss_on += 1
            if "DLSS frame generation: running" in line:
                v = kv(line)
                if "presented_each" in v:
                    self.dlss_running[v["presented_each"]] += 1
            if "DLSS-G re-enable scheduled" in line:
                self.dlss_rearm += 1
            if "DLSS frame generation: paused for frame" in line:
                self.dlss_pause += 1
            if "frame generation interval counts (FSR plus shared presenter counters)" in line:
                self.fsr_intervals.append(kv(line))
        if "larp_gpu::xefg:" in line:
            if "XeSS frame generation: its swap chain presents" in line:
                self.xess_swapchain += 1
            if "XeSS frame generation: generating" in line:
                self.xess_generated += 1
            if re.search(r'XeSS frame generation: [\d.]+ presents a second', line):
                self.xess_meter += 1
                m = XESS_INPUT.search(line)
                self.xess_inputs.append({k: int(v) for k, v in re.findall(r'(\w+): (\d+)', m[1])} if m else {})
        self.errors += " ERROR " in line
        self.freeze += "larp_gpu::stall::freeze: freeze: frame " in line
        self.stall += "stall: no frame begun" in line
        self.disk_full += "(os error 112)" in line or "Windows error 112" in line
        self.device_codes.update(c.lower() for c in DEVICE_CODES.findall(line))
        self.title_shutdown |= "title: calling TerminateProcess" in line
        self.launcher_stopped |= line.strip() == "[launcher] Game stopped"

    def result(self):
        def total(rows, key):
            # Missing in any interval means the complete sum is unavailable.
            return sum(row[key] for row in rows) if rows and all(key in row for row in rows) else None

        def series(rows, key):
            return summary([row[key] for row in rows if key in row])

        return {
            "build_id": self.build, "version": self.version, "adapter": self.adapter,
            "saved_settings_not_actual_backend": self.settings,
            "external_proxy_load_observed": self.proxy_loaded,
            "external_fg_config_not_execution_proof": self.proxy_fg_config,
            "mesh_startup_receipts_not_actual_dispatch_counts": self.mesh,
            "world_minute_native_fps": summary(self.world),
            "world_minute_gpu_wait_ms": summary(self.world_gpu),
            "minute_local_memory_mb": {
                "used": summary([u for u, b in self.local]), "budget": summary([b for u, b in self.local]),
                "over_budget_samples": sum(u > b for u, b in self.local) if self.local else None},
            "pc_ram_free_mb": summary(self.ram_free), "pc_commit_free_mb": summary(self.commit_free),
            "interval_warning_count": self.hitches, "warnings_with_draws_ge_500_count": len(self.draw_hitches),
            "warning_only_draws_ge_500_ms": {key: series(self.draw_hitches, key) for key in HITCH_FIELDS},
            "application_presents_not_display_scanout": {
                "intervals": len(self.present),
                "native_present_ok": total(self.present, "native_present_ok"),
                "private_generated_present_ok": total(self.present, "generated_present_ok"),
                "present_nonzero": total(self.present, "present_nonzero"),
                "native_present_fps": series(self.present, "native_present_fps")},
            "actual_fg_receipts": {
                "streamline_dlss_on": self.dlss_on,
                "streamline_sdk_sparse_pictures_per_present_histogram": dict(self.dlss_running),
                "streamline_reenable_reports": self.dlss_rearm, "streamline_pause_reports": self.dlss_pause,
                "native_xess_swapchain_start": self.xess_swapchain, "native_xess_generating_log": self.xess_generated,
                "native_xess_meter_intervals": self.xess_meter,
                "native_xess_input_totals": {k: total(self.xess_inputs, k) for k in XESS_INPUT_FIELDS},
                "fsr_private_mixed_shared_intervals": len(self.fsr_intervals),
                "fsr_generated": total(self.fsr_intervals, "fsr_generated"),
                "fsr_failed": total(self.fsr_intervals, "fsr_failed"),
                "shared_dropped": total(self.fsr_intervals, "dropped"),
                "shared_private_generated_presented": total(self.fsr_intervals, "private_generated_presented"),
                "shared_resets": total(self.fsr_intervals, "resets"),
                "shared_drop_catch_up": total(self.fsr_intervals, "drop_catch_up"),
                "shared_drop_spacing": total(self.fsr_intervals, "drop_spacing"),
                "shared_drop_show_unavailable": total(self.fsr_intervals, "drop_show_unavailable")},
            "errors": self.errors, "freeze_reports": self.freeze, "stall_reports": self.stall,
            "disk_full_text_reports": self.disk_full, "dxgi_codes_seen_not_root_cause": sorted(self.device_codes),
            "title_shutdown_observed": self.title_shutdown, "launcher_stop_observed": self.launcher_stopped,
        }


def analyze(lines):
    """Separate launches before assigning metrics; retain partial sessions."""
    sessions = []
    current = None
    for line in lines:
        # A launcher header precedes proxy startup; standalone engine logs
        # can contain no launcher header. A second identity starts a new one.
        if line.startswith("[launcher] GPU:") or (BUILD.search(line) and current is not None and current.build):
            if current is not None:
                sessions.append(current.result())
            current = Session()
        if current is None and (BUILD.search(line) or "host device: selected hardware adapter" in line):
            current = Session()
        if current is not None:
            current.add(line)
    if current is not None:
        sessions.append(current.result())
    return {"schema": 1, "sessions": sessions,
            "limits": "Log receipts only; zero reports do not prove no event. Warning-only timings are not full-frame percentiles; application and SDK counts are not display scanout. No matched A/B or fault cause inferred."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    with args.log.open("r", encoding="utf-8-sig", errors="replace") as f:
        print(json.dumps(analyze(f), indent=2, ensure_ascii=False, allow_nan=False))


if __name__ == "__main__":
    main()
