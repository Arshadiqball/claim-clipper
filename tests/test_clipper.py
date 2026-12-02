import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "claim-clipper" / "scripts"))
import clipper


SOURCE = "Retention fell at the forty second mark because the intro was still the welcome."


def packet(clips):
    return {
        "transcript": [
            {"start": "00:00:40", "end": "00:00:48", "text": SOURCE},
            {"start": "00:01:10", "end": "00:01:16", "text": "The next point is about titles, not the intro."},
        ],
        "clips": clips,
    }


def clip(**overrides):
    item = {
        "start": "00:00:40",
        "end": "00:00:48",
        "claim": "Retention fell at the forty second mark because the intro was still the welcome.",
        "source": SOURCE,
        "first_sentence": "Your intro is still saying hello when people leave.",
        "caption": "The intro was still the welcome.",
    }
    item.update(overrides)
    return item


class ClipperTests(unittest.TestCase):
    def test_sourced_clip_stays(self):
        result = clipper.check(packet([clip()]))
        self.assertTrue(result["pass"], result)
        self.assertEqual(len(result["clips"]), 1)
        self.assertTrue(result["clips"][0]["supported"])
        example = ROOT / "skills" / "claim-clipper" / "examples" / "clips.json"
        self.assertTrue(clipper.check(json.loads(example.read_text(encoding="utf-8")))["pass"])

    def test_missing_source_never_enters(self):
        result = clipper.check(packet([clip(source="")]))
        self.assertFalse(result["pass"])
        self.assertEqual(result["clips"], [])
        self.assertIn("a sentence with no source span never enters the clip", result["rejected"][0]["reasons"])

    def test_source_must_be_in_the_transcript(self):
        result = clipper.check(packet([clip(source="This line was never spoken in the video at all.")]))
        self.assertIn("source span is not in the transcript", result["rejected"][0]["reasons"])

    def test_invented_number_is_rejected(self):
        result = clipper.check(packet([clip(claim="Retention fell by 80 percent at the forty second mark.")]))
        self.assertIn("claim adds a number that is not in the source", result["rejected"][0]["reasons"])
        self.assertEqual(result["clips"], [])

    def test_unrelated_claim_is_rejected(self):
        result = clipper.check(packet([clip(claim="Buy the course with the link in the description today.")]))
        self.assertIn("claim is not supported by the source span", result["rejected"][0]["reasons"])

    def test_first_sentence_must_be_new(self):
        result = clipper.check(packet([clip(first_sentence=SOURCE)]))
        self.assertIn("first sentence must be new", result["rejected"][0]["reasons"])

    def test_timestamp_must_cover_the_source(self):
        result = clipper.check(packet([clip(start="00:01:10", end="00:01:16")]))
        self.assertIn("timestamp does not cover the source line", result["rejected"][0]["reasons"])

    def test_bad_clip_does_not_drop_a_good_one(self):
        result = clipper.check(packet([clip(source=""), clip()]))
        self.assertTrue(result["pass"])
        self.assertEqual(len(result["clips"]), 1)
        self.assertEqual(len(result["rejected"]), 1)

    def test_cli_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(clipper.main([]), 2)


if __name__ == "__main__":
    unittest.main()
