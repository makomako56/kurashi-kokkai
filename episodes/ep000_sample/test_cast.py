"""配役設定の回帰テスト。"""
import tempfile
import unittest
from pathlib import Path

from pipeline.script_parser import ScriptError, load_characters, parse_script


ROOT = Path(__file__).resolve().parents[2]
CHARACTERS = ROOT / "config/characters.yaml"


class CastTest(unittest.TestCase):
    def test_three_sample_casts(self):
        expected = {
            "ep000_sample": {"ことは", "そうた"},
            "ep000_sample_keita": {"ことは", "けいた"},
            "ep000_sample_chiyo": {"ことは", "千代"},
        }
        for episode_name, names in expected.items():
            with self.subTest(episode=episode_name):
                episode = ROOT / "episodes" / episode_name
                cast = load_characters(CHARACTERS, episode / "meta.json")
                self.assertEqual(set(cast), names)
                lines = parse_script(episode / "script.txt", cast)
                self.assertEqual({line["speaker"] for line in lines}, names)

    def test_speaker_outside_cast_stops_preflight(self):
        episode = ROOT / "episodes/ep000_sample"
        cast = load_characters(CHARACTERS, episode / "meta.json")
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "script.txt"
            script.write_text('配役外「この行は停止対象です」\n', encoding="utf-8")
            with self.assertRaisesRegex(ScriptError, "配役外の話者"):
                parse_script(script, cast, check_slides=False)


if __name__ == "__main__":
    unittest.main()
