import tempfile, unittest
from pathlib import Path
from PIL import Image
from rank_preview_targets import rank

class RankTest(unittest.TestCase):
    def test_dark_stale_candidates_and_exact_address(self):
        with tempfile.TemporaryDirectory() as path:
            p=Path(path)
            for frame in [11,12]:
                Image.new('RGB',(256,256),(0,0,0)).save(p/f'frame-{frame}-00-0x12-512x512-f28.png')
                Image.new('RGB',(256,256),(frame,50,100)).save(p/f'frame-{frame}-01-0x123-512x512-f28.png')
                # A depth map and non-square main target are not camera-color candidates.
                Image.new('RGB',(256,256),(0,0,0)).save(p/f'frame-{frame}-02-0x15-512x512-f40.png')
                Image.new('RGB',(480,272),(0,0,0)).save(p/f'frame-{frame}-03-0x16-960x544-f28.png')
                (p/f'frame-{frame}-ops.txt').write_text('draw reads 0x123\nclear 0x12\n')
            rows=rank(p)
            self.assertEqual(len(rows),2)
            a,b=rows
            self.assertTrue(a['all_dark'] and a['same_rgb'])
            self.assertFalse(b['all_dark'] or b['same_rgb'])
            self.assertEqual(a['frames'],2)
            self.assertEqual(a['samples'][0]['ops']['mentions'],1)
            self.assertEqual(a['samples'][0]['ops']['sample'][0]['line'],2)

if __name__=='__main__': unittest.main()
