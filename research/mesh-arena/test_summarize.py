import unittest
from summarize import summarize

class SummaryTest(unittest.TestCase):
    def test_join_and_preserve_sessions(self):
        stamp='[stderr] 2026-12-25T19:06:48.'
        raw='\n'.join([
            stamp+'000000Z INFO larp_gpu::host: 13.8 fps, 72.4 ms/frame (8 ms), 8695 draws/frame;',
            stamp+'010000Z INFO larp_gpu::mesh_emu: mesh_emu/frame: direct=5762 (batch 5282, imm 480), indirect=30790 (batch 30446, imm 345), flushes=7080 (avg_batch=5.0, arena_ovf=6336), hwm_seen=1146 (gt1k=0, max=914)',
            stamp+'020000Z INFO larp_gpu::mesh_emu: mesh flush reasons/frame: slot_reuse=452.64, item_limit=0.00, arena_full=6335.57, ordering=292.29',
            stamp+'999999Z INFO larp_gpu::host: 20.0 fps, 50.0 ms/frame (8 ms), 9000 draws/frame;',
        ]).encode()
        result=summarize(raw)
        self.assertEqual(result['aligned'],1)
        self.assertEqual(result['second_late_dense']['samples'],1)
        self.assertEqual(result['second_late_dense']['arena_full'],6335.57)
        self.assertEqual(result['second_late_dense']['hwm_max'],914)
        self.assertEqual(result['first_session_dense']['samples'],0)

    def test_empty(self):
        self.assertEqual(summarize(b'') ['aligned'],0)

if __name__=='__main__': unittest.main()
