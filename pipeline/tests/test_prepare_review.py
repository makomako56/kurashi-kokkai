import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline.prepare_review import prepare


class PrepareReviewTests(unittest.TestCase):
    def test_voice_samples_copies_all_mp3s_and_legacy_mp3(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "output/ep000_sample/voice_samples"
            source.mkdir(parents=True)
            manifest = {
                "voices": [
                    {"mp3s": ["model_01.mp3", "model_02.mp3", "model_03.mp3"]},
                    {"mp3": "legacy.mp3"},
                ]
            }
            (source / "samples.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            (source / "engine.json").write_text("{}", encoding="utf-8")
            expected = {"model_01.mp3", "model_02.mp3", "model_03.mp3", "legacy.mp3"}
            for filename in expected:
                (source / filename).write_bytes(filename.encode())

            previous = Path.cwd()
            try:
                os.chdir(root)
                with patch("pipeline.prepare_review.subprocess.run") as run:
                    prepare("ep000_sample", "voice_samples")
            finally:
                os.chdir(previous)

            target = root / "output/review/ep000_sample/voice_samples"
            self.assertEqual({path.name for path in target.glob("*.mp3")}, expected)
            self.assertEqual(
                json.loads((target / "samples.json").read_text(encoding="utf-8")),
                manifest,
            )
            self.assertEqual(run.call_count, 4)


if __name__ == "__main__":
    unittest.main()
