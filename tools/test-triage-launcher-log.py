"""Synthetic receipts only: no player attachments or personal paths."""
import json
from pathlib import Path
import runpy
import unittest

analyze = runpy.run_path(str(Path(__file__).with_name("triage-launcher-log.py")))["analyze"]


def parse(*lines):
    return analyze([line + "\n" for line in lines])["sessions"]


BUILD = '[stderr] INFO vodka: vodka build version="0.10.1" build="VODKA-BUILD-ID:123456789abc-20261231000000;"'
GPU = '[launcher] GPU: sample adapter'
ADAPTER = 'INFO larp_gpu::host: host device: selected hardware adapter vendor=0x1002 device=0x67df vram_mib=8135 driver_umd=31.0.1.2'
FSR = 'INFO larp_gpu::dlssfg: fsr_generated=21 fsr_failed=1 dropped=5 frame generation interval counts (FSR plus shared presenter counters)'
WORLD = 'INFO larp_gpu::sessionwatch: minute 1: in the world 12.4 fps with 2.0 ms a frame waiting for the GPU; the card\'s own in use 6000, its budget 7000'
HITCH = 'WARN larp_gpu::host: hitch: frame interval exceeded threshold dt_ms=75.0 thin_wait_ms=30.0 gpu_wait_ms=0.0 draws=600'


class TriageTests(unittest.TestCase):
    def test_external_configuration_is_not_native_execution(self):
        s, = parse(GPU, '[stdout] HelixSR Scaler v2.3.1 loaded',
                   '[stdout] LogFrameGenSettings HelixSR Scaler: input=Upscaler, output=XeFG, provider=Nukems, enabled=true',
                   BUILD, '[stdout] dlss frame generation by FSR available: 2x')
        self.assertTrue(s["external_proxy_load_observed"])
        self.assertEqual(s["external_fg_config_not_execution_proof"][0]["output"], "XeFG")
        self.assertEqual(s["actual_fg_receipts"]["native_xess_swapchain_start"], 0)
        self.assertIsNone(s["actual_fg_receipts"]["fsr_generated"])
        self.assertIsNone(s["world_minute_native_fps"])

    def test_sessions_do_not_merge_by_identical_build(self):
        a, b = parse(GPU, BUILD, ADAPTER, WORLD, HITCH,
                     'INFO title: calling TerminateProcess',
                     GPU, BUILD, ADAPTER, FSR,
                     'INFO larp_gpu::dlssfg: DLSS frame generation: on, Streamline presents',
                     'INFO larp_gpu::dlssfg: DLSS frame generation: running status=0x0 presented_each=4',
                     'ERROR device 0x887A0005 / 0x887A0007', '[launcher] Game stopped')
        self.assertEqual(a["adapter"]["pci"], "1002:67df")
        self.assertEqual(a["world_minute_native_fps"]["median"], 12.4)
        self.assertEqual(a["warning_only_draws_ge_500_ms"]["dt_ms"]["median"], 75.0)
        self.assertTrue(a["title_shutdown_observed"])
        self.assertIsNone(b["world_minute_native_fps"])
        self.assertEqual(b["actual_fg_receipts"]["fsr_generated"], 21)
        self.assertEqual(b["actual_fg_receipts"]["streamline_sdk_sparse_pictures_per_present_histogram"], {4: 1})
        self.assertFalse(b["title_shutdown_observed"])
        self.assertTrue(b["launcher_stop_observed"])
        self.assertEqual(b["dxgi_codes_seen_not_root_cause"], ["0x887a0005", "0x887a0007"])

    def test_partial_counters_and_low_draw_warnings(self):
        s, = parse(BUILD, HITCH.replace("draws=600", "draws=8"),
                   'INFO application swap-chain presents (not compositor/display FPS) native_present_ok=10 generated_present_ok=0 native_present_fps=10.0',
                   'INFO application swap-chain presents (not compositor/display FPS) native_present_ok=4')
        self.assertEqual(s["interval_warning_count"], 1)
        self.assertEqual(s["warnings_with_draws_ge_500_count"], 0)
        p = s["application_presents_not_display_scanout"]
        self.assertEqual(p["native_present_ok"], 14)
        self.assertIsNone(p["private_generated_present_ok"])
        self.assertEqual(p["native_present_fps"]["samples"], 1)
        self.assertIsNone(s["minute_local_memory_mb"]["over_budget_samples"])

    def test_standalone_identity_partial_and_privacy(self):
        a, b = parse(BUILD, 'INFO settings C:\\Users\\PrivateUser\\settings.ini: options set: upscaler=fsr, personal_path=PrivateUser',
                     'INFO larp_gpu::xefg: XeSS frame generation: its swap chain presents',
                     'INFO larp_gpu::xefg: XeSS frame generation: generating',
                     BUILD, 'WARN larp_gpu::stall::freeze: freeze: frame 1 took 2208 ms')
        self.assertEqual(a["saved_settings_not_actual_backend"], {"upscaler": "fsr"})
        self.assertNotIn("PrivateUser", json.dumps(a))
        self.assertEqual(a["actual_fg_receipts"]["native_xess_generating_log"], 1)
        self.assertEqual(b["freeze_reports"], 1)
        self.assertFalse(b["title_shutdown_observed"])

    def test_xess_aggregate_only_complete_receipts(self):
        prefix = "INFO larp_gpu::xefg: XeSS frame generation: 20.0 presents a second"
        s, = parse(BUILD, prefix + " input_receipts=InputReceipts { accepted: 20, explicit_missing: 2 }",
                   prefix + " input_receipts=InputReceipts { accepted: 15 }")
        fg = s["actual_fg_receipts"]
        self.assertEqual(fg["native_xess_meter_intervals"], 2)
        self.assertEqual(fg["native_xess_input_totals"]["accepted"], 35)
        self.assertIsNone(fg["native_xess_input_totals"]["explicit_missing"])

    def test_memory_and_empty_input(self):
        self.assertEqual(parse("garbage"), [])
        s, = parse(BUILD, WORLD, WORLD.replace("6000", "7100"),
                   'INFO larp_gpu::ram: PC memory: ram_free_mb=300 commit_free_mb=7900')
        self.assertEqual(s["minute_local_memory_mb"]["over_budget_samples"], 1)
        self.assertEqual(s["pc_commit_free_mb"]["min"], 7900)


if __name__ == "__main__":
    unittest.main()
