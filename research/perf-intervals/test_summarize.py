import unittest
from summarize import summarize, stamp

T = "2026-12-25T12:00:"
def event(sec, body):
    return f"{T}{sec}Z INFO {body}\n"
def host(sec, fps=20, draws=6000):
    return event(sec, f"larp_gpu::host: {fps}.0 fps, 50.0 ms/frame (2.0 ms preparing: copies 1.0 ms 3.0 MB; 4.0 ms on the GPU; 5.0 ms copying back 6.0 MB), {draws} draws/frame; dropped per frame: 7 without a host pipeline (8 being made), 9 indirect executions")
def mesh(sec):
    return event(sec, "larp_gpu::mesh_emu: mesh_emu/frame: direct=12 (batch 10, imm 2), indirect=14 (batch 14, imm 0), flushes=4 (avg_batch=3.0, arena_ovf=2), hwm_seen=7 (gt1k=0, max=128), shadow_skip=3, global_barriers=8")
def trace(sec):
    return event(sec,"larp_gpu::mesh_emu: mesh HWM CPU trace interval frames=20 claims=40 busy=60 polls=100 samples=20 words=2000 wait_ns=2000000 poll_ns=4000000")

class IntervalTests(unittest.TestCase):
    def test_wrapped_old_ansi_and_absent_metrics(self):
        s=host("00.050").replace("preparing", "prep\naring").replace("without", "witho\r\nut")
        s=s.replace("larp_gpu::host:", "\x1b[2mlarp_gpu::host\x1b[0m\x1b[2m:\x1b[0m")
        r=summarize(s.encode())["sessions"][0]
        self.assertEqual(r["host_samples"],1)
        self.assertEqual(r["host"]["submission_gpu_wait_ms"]["median"],4.0)
        self.assertEqual(r["mesh"],{})
        self.assertIsNone(r["hwm_cpu"])

    def test_escaped_ansi_exact_pair_and_cpu_units(self):
        s=host("01.050")+mesh("01.100")+trace("01.000")
        s=s.replace("larp_gpu::host:",r"\u001b[2mlarp_gpu::host\u001b[0m\u001b[2m:\u001b[0m")
        r=summarize(s.encode())["sessions"][0]
        self.assertEqual(r["mesh_aligned_samples"],1)
        self.assertEqual(r["mesh"]["arena_ovf"]["median"],2)
        self.assertEqual(r["hwm_cpu"]["words_per_reported_frame"],100)
        self.assertAlmostEqual(r["hwm_cpu"]["cpu_lock_wait_ms_per_reported_frame"],.1)
        self.assertAlmostEqual(r["hwm_cpu"]["cpu_poll_wall_ms_per_reported_frame"],.2)

    def test_no_reuse_and_no_cross_session_pair(self):
        s=host("10.000")+mesh("10.100")+host("10.200")
        s+=event("10.210","vodka: vodka build build=\"VODKA-BUILD-ID:abcdef01234-20261225010000;\"")
        s+=trace("10.220")+host("12.000")
        rs=summarize(s.encode())["sessions"]
        self.assertEqual(len(rs),2)
        self.assertEqual(rs[0]["mesh_aligned_samples"],0)
        self.assertIsNone(rs[1]["hwm_cpu"])
        self.assertEqual(rs[1]["build"],"abcdef01234-20261225010000")

    def test_invalid_partial_trace_and_draw_filter(self):
        s=host("01.000",draws=2)+host("02.000",draws=8000)
        s+=event("02.000","larp_gpu::mesh_emu: mesh HWM CPU trace interval frames=30 words=100")
        r=summarize(s.encode("utf-16"),min_draws=5000,start=stamp(T+"01.500Z"))["sessions"][0]
        self.assertEqual(r["host_samples"],1)
        self.assertIsNone(r["hwm_cpu"])
        self.assertEqual(summarize(b"")["sessions"],[])

if __name__ == "__main__":
    unittest.main()
