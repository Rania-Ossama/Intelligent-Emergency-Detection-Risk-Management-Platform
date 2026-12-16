import unittest

from arabic_metrics import (
    compute_cer,
    compute_wer,
    evaluate_predictions,
    normalize_arabic_text,
)


class ArabicMetricsTests(unittest.TestCase):
    def test_normalize_arabic_text_handles_egyptian_variants(self):
        raw = "فِي حَريقَة كِبيرَة أَوْ إِصابَة في شَارِع التَّحرير، الدُّقي!"
        expected = "في حريقه كبيره او اصابه في شارع التحرير الدقي"
        self.assertEqual(normalize_arabic_text(raw), expected)

    def test_exact_match_after_normalization_gives_zero_error(self):
        ref = "أرجوك ابعت إسعاف بسرعة في المعادي"
        hyp = "ارجوك ابعت اسعاف بسرعه في المعادي."
        self.assertEqual(compute_wer(ref, hyp), 0.0)
        self.assertEqual(compute_cer(ref, hyp), 0.0)

    def test_wer_and_cer_on_partial_mismatch(self):
        ref = "في حادثة عربية في الدقي"
        hyp = "في حادثة كبيرة في الدقي"
        # one word substitution out of 5 words gives 0.2
        self.assertAlmostEqual(compute_wer(ref, hyp), 0.2)
        self.assertGreater(compute_cer(ref, hyp), 0.0)
        self.assertLess(compute_cer(ref, hyp), 0.3)

    def test_evaluate_predictions_aggregates_corpus_metrics(self):
        rows = [
            {
                "reference": "في حريقة في المطبخ",
                "hypothesis": "في حريقه في المطبخ",
                "latency_sec": 0.4,
            },
            {
                "reference": "شخص أغمى عليه في الشارع",
                "hypothesis": "شخص وقع في الشارع",
                "latency_sec": 0.6,
            },
        ]
        summary = evaluate_predictions(rows)
        self.assertEqual(summary["samples"], 2)
        self.assertAlmostEqual(summary["avg_latency_sec"], 0.5)
        self.assertGreater(summary["corpus_wer"], 0.0)
        self.assertLess(summary["corpus_wer"], 0.5)
        self.assertEqual(len(summary["details"]), 2)


if __name__ == "__main__":
    unittest.main()
