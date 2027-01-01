import unittest
from analyze_xefg import analyze

STAMP='INFO vodka: vodka build version="0.10.2" build="VODKA-BUILD-ID:31f52fbb7c9f-20261231212525;"'
def meter(base=10,shown=18,missing=0,pause=0,extra=''):
    return f'INFO larp_gpu::xefg: XeSS frame generation: {base:.1f} presents a second, {shown:.1f} pictures shown; between presents longest 145.2 ms, 4 over 50 ms, 1 over 100 ms; {missing} without inputs, {pause} paused; {extra}'
R='input_receipts=InputReceipts { accepted: 50, history_reset: 10, explicit_missing: 0, sdk_present_failed: 0 }'
P='paired_tag_outcomes_one_extra_unknown=PairedOutcomes { continuous: [1, 37, 2], input_reset: [9, 1, 0], reenable: [0, 0, 0], both_reset: [0, 0, 0], no_matching_tag: 0 }'
def parse(*lines):return analyze('\n'.join(lines).encode('utf-8'))

class AnalysisTests(unittest.TestCase):
    def test_split_and_exclude_unidentified_prefix(self):
        a=parse(meter(),STAMP,meter(),STAMP,meter(shown=20))
        self.assertEqual(a['excluded_unidentified_prefix_windows'],1)
        self.assertEqual([s['continuous_input_windows']['shown_per_present'] for s in a['sessions']],[1.8,2.0])
    def test_eligibility_and_unknown_old_receipts(self):
        a=parse(STAMP,'larp_gpu::host: 10.1 fps, 100 ms/frame, 7012 draws/frame',
                meter(),meter(missing=1),meter(pause=1),meter(base=0))
        s=a['sessions'][0]
        self.assertEqual(s['continuous_input_windows']['windows'],1)
        self.assertEqual(s['all_meter_windows']['windows'],3)
        self.assertEqual(s['zero_rate'],1)
        self.assertEqual(s['continuous_draws_6000_8500']['windows'],1)
        self.assertIsNone(s['continuous_input_windows']['receipt_totals'])
    def test_only_safe_metadata_and_native_extents(self):
        s=parse(STAMP,'[stdout] settings C:/private/secret.ini: 3 of 4 options set: frame_rate=30, upscaler=off, frame_generation=2x; fixed by the environment: resolution=1920x1080 (LARP_RESOLUTION)',
                'larp_gpu::draw: TAAU XeSS FG: native resolve inputs validated render=[1109, 624] output=[1664, 936]',meter())['sessions'][0]
        self.assertIn(('frame_rate','30'),s['settings'])
        self.assertIn(('1109','624','1664','936'),s['native_extents'])
        self.assertNotIn('secret.ini',str(s))
    def test_counts_and_pairs(self):
        s=parse(STAMP,meter(extra=R+' '+P))['sessions'][0]['continuous_input_windows']
        self.assertEqual(s['receipt_totals']['accepted'],50)
        self.assertEqual(s['history_reset_per_accepted'],.2)
        self.assertEqual(s['paired_outcomes']['continuous'],[1,37,2])
        self.assertEqual(s['paired_extra_fraction_known']['continuous'],round(37/38,4))
        self.assertIsNone(s['paired_extra_fraction_known']['reenable'])
    def test_no_zero_fill_mixed_receipts(self):
        s=parse(STAMP,meter(extra=R),meter())['sessions'][0]['continuous_input_windows']
        self.assertEqual(s['receipt_windows'],1)
        self.assertIsNone(s['receipt_totals'])
    def test_duplicates_and_conflicting_meter(self):
        t='2027-01-01T00:01:02.000Z '
        s=parse(STAMP,t+meter(),t+meter(),t+meter(shown=19))['sessions'][0]
        self.assertEqual(s['duplicates'],1); self.assertEqual(s['conflicts'],1)
        self.assertEqual(s['continuous_input_windows']['windows'],1)
if __name__=='__main__':unittest.main()
