import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

from pipeline.make_thumbnail import MAX_BYTES, ROOT, render, validate_input, verify_png
from pipeline.publish_review import validate_source
from pipeline.script_parser import load_characters


class ThumbnailTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        image = self.root / "assets/characters/souta/transparent/souta_surprised.png"
        image.parent.mkdir(parents=True)
        image.write_bytes(b"image")
        sub_image = self.root / "assets/characters/kotoha/transparent/kotoha_smile.png"
        sub_image.parent.mkdir(parents=True)
        sub_image.write_bytes(b"image")
        default_sub_image = sub_image.with_name("kotoha_normal.png")
        default_sub_image.write_bytes(b"image")
        font = self.root / "assets/fonts/font.woff2"
        font.parent.mkdir(parents=True)
        font.write_bytes(b"font")
        self.characters = {
            "ことは": {"key": "kotoha", "role": "host", "asset_dir": "kotoha",
                    "face_area": [95, 25, 245, 215],
                    "expressions": {"通常": default_sub_image.name, "笑顔": sub_image.name}},
            "そうた": {"key": "souta", "role": "guest", "asset_dir": "souta",
                    "face_area": [90, 20, 250, 210], "expressions": {"驚き": image.name}},
        }
        self.style = {
            "font_file": "assets/fonts/font.woff2",
            "colors": {"background_top": "#050507", "background_bottom": "#320713",
                       "text": "#ffffff", "stroke": "#070509"},
            "layout": {"text_x": 64, "main_y": 160, "sub_y": 574, "text_width": 780,
                       "main_font_max": 108, "main_font_min": 64, "sub_font_size": 44,
                       "character_width": 650, "character_right": -28, "character_bottom": -45,
                       "sub_character_width": 488, "sub_character_right": 370,
                       "sub_character_bottom": -45},
        }
        self.data = {"main_text": "AIが混む裏で\n稼ぐ日本企業", "sub_text": "ディスコって何者？",
                     "character": "souta", "expression": "驚き", "accent": "#e5322d"}

    def test_input_validation_and_asset_lookup(self):
        result = validate_input(self.data, self.characters, self.style, self.root)
        self.assertEqual(result["main_lines"], ["AIが混む裏で", "稼ぐ日本企業"])
        self.assertEqual(result["image_url"], "/assets/characters/souta/transparent/souta_surprised.png")
        self.assertEqual(result["character_faces"],
                         [[90, 20, 250, 210], [95, 25, 245, 215]])
        self.assertEqual(result["character_urls"][1],
                         "/assets/characters/kotoha/transparent/kotoha_normal.png")
        self.assertIsNone(result["sub_image_url"])
        for changed in ({"accent": "red"}, {"expression": "未定義"},
                        {"main_text": "長" * 11}, {"sub_text": ""}, {"character": "../souta"},
                        {"character": []}, {"expression": []}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_input({**self.data, **changed}, self.characters, self.style, self.root)
        image = self.root / "assets/characters/souta/transparent/souta_surprised.png"
        image.unlink()
        with self.assertRaisesRegex(ValueError, "素材がありません"):
            validate_input(self.data, self.characters, self.style, self.root)

    def test_optional_second_character(self):
        data = {**self.data, "sub_character": "kotoha", "sub_expression": "笑顔"}
        result = validate_input(data, self.characters, self.style, self.root)
        self.assertEqual(
            result["sub_image_url"],
            "/assets/characters/kotoha/transparent/kotoha_smile.png")
        self.assertEqual(result["character_faces"],
                         [[90, 20, 250, 210], [95, 25, 245, 215]])

    def test_v3_face_areas_follow_character_order(self):
        data = {
            **self.data,
            "lines": [
                {"segments": [{"text": "AIの返事が"}]},
                {"segments": [{"text": "この会社が"}]},
                {"segments": [{"text": "儲かる!?", "color": "#ffe14a"}]},
            ],
            "characters": [
                {"character": "kotoha", "expression": "笑顔"},
                {"character": "souta", "expression": "驚き"},
            ],
        }
        result = validate_input(data, self.characters, self.style, self.root)
        self.assertEqual(result["character_faces"],
                         [[90, 20, 250, 210], [95, 25, 245, 215]])

    def test_invalid_second_character(self):
        for changed in (
                {"sub_character": "unknown", "sub_expression": "笑顔"},
                {"sub_character": "souta", "sub_expression": "驚き"},
                {"sub_character": "kotoha"}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_input({**self.data, **changed}, self.characters, self.style, self.root)

    def test_v4_input_supports_numbers_or_headline_without_characters(self):
        numbers = {"style": "v4", "kicker": "食料品の消費税", "from": "8%", "to": "1%",
                   "mark": "？", "tagline": "年収別にいくら変わる？", "badge": "参院で審議中"}
        result = validate_input(numbers, {}, self.style, self.root)
        self.assertEqual((result["from"], result["to"]), ("8%", "1%"))
        headline = {"style": "v4", "kicker": "暮らしの法案", "headline": "制度が\n変わる？",
                    "tagline": "生活への影響を確認", "badge": "国会に提出"}
        self.assertEqual(validate_input(headline, {}, self.style, self.root)["headline"], "制度が\n変わる？")

    def test_v4_rejects_missing_fields_and_character_fields(self):
        valid = {"style": "v4", "kicker": "食料品の消費税", "from": "8%", "to": "1%",
                 "tagline": "年収別にいくら変わる？", "badge": "参院で審議中"}
        invalid = (
            {k: v for k, v in valid.items() if k != "badge"},
            {**valid, "headline": "どちらも指定"},
            {**valid, "to": ""},
            {**valid, "character": "souta"},
            {**valid, "mark": "長すぎる"},
            {**valid, "badge": 1},
        )
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValueError):
                validate_input(data, {}, self.style, self.root)

    def test_v4_render_stops_on_text_overflow(self):
        available = subprocess.run(
            ["node", "-e", "require('playwright')"], capture_output=True, text=True).returncode == 0
        if not available:
            self.skipTest("Playwright is not installed")
        data = {"style": "v4", "kicker": "見出し", "headline": "長" * 80,
                "tagline": "生活への影響", "badge": "国会に提出"}
        payload = validate_input(data, {}, self.style, self.root)
        with self.assertRaisesRegex(RuntimeError, "はみ出し"):
            render(payload, self.root / "v4-overflow.png")

    def test_ep001_v4_keeps_reference_number_sizes(self):
        available = subprocess.run(
            ["node", "-e", "require('playwright')"], capture_output=True, text=True).returncode == 0
        if not available:
            self.skipTest("Playwright is not installed")
        episode = ROOT / "episodes/ep001_food_tax"
        data = yaml.safe_load((episode / "thumbnail.json").read_text())
        style = yaml.safe_load((ROOT / "config/thumbnail_style.yaml").read_text())
        payload = validate_input(data, {}, style)
        metrics = render(payload, self.root / "ep001-v4.png")
        self.assertEqual(metrics["fromFontSize"], 260)
        self.assertEqual(metrics["toFontSize"], 430)
        self.assertLessEqual(metrics["numsRight"], 1060)

    def test_v4_stops_when_to_ink_overlaps_mark(self):
        available = subprocess.run(
            ["node", "-e", "require('playwright')"], capture_output=True, text=True).returncode == 0
        if not available:
            self.skipTest("Playwright is not installed")
        data = {"style": "v4", "kicker": "食料品の消費税", "from": "8%", "to": "100%",
                "mark": "？", "tagline": "年収別にいくら変わる？", "badge": "参院で審議中"}
        payload = validate_input(data, {}, self.style, self.root)
        with self.assertRaisesRegex(RuntimeError, "number to × mark"):
            render(payload, self.root / "v4-number-mark-overlap.png")

    def test_review_copy_allows_only_small_thumbnail(self):
        review = self.root / "review"
        review.mkdir()
        image = review / "thumbnail.png"
        image.write_bytes(b"png")
        self.assertEqual(validate_source(review, "ep001_disco", "thumbnail"), review.resolve())
        extra = review / "extra.json"
        extra.write_text("{}")
        with self.assertRaises(ValueError):
            validate_source(review, "ep001_disco", "thumbnail")
        extra.unlink()
        with image.open("ab") as stream:
            stream.truncate(MAX_BYTES)
        with self.assertRaisesRegex(ValueError, "2MB未満"):
            validate_source(review, "ep001_disco", "thumbnail")

    def test_png_dimensions_and_size_limit(self):
        image = self.root / "thumbnail.png"
        header = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"
        image.write_bytes(header + struct.pack(">II", 1280, 720) + b"padding")
        verify_png(image)
        image.write_bytes(header + struct.pack(">II", 640, 360) + b"padding")
        with self.assertRaisesRegex(ValueError, "1280x720"):
            verify_png(image)
        image.write_bytes(header + struct.pack(">II", 1280, 720) + b"padding")
        with image.open("ab") as stream:
            stream.truncate(MAX_BYTES)
        with self.assertRaisesRegex(ValueError, "2MB未満"):
            verify_png(image)

    def test_render_fails_for_overlapping_faces(self):
        available = subprocess.run(
            ["node", "-e", "require('playwright')"], capture_output=True, text=True).returncode == 0
        if not available:
            self.skipTest("Playwright is not installed")
        episode = ROOT / "episodes/ep000_sample"
        data = yaml.safe_load((episode / "thumbnail.json").read_text())
        characters = load_characters(ROOT / "config/characters.yaml", episode / "meta.json")
        style = yaml.safe_load((ROOT / "config/thumbnail_style.yaml").read_text())
        payload = validate_input(data, characters, style)
        payload["character_faces"] = [[0, 0, 2000, 2000], [0, 0, 2000, 2000]]
        output = self.root / "overlap.png"
        with self.assertRaisesRegex(RuntimeError, "顔の重なりを検出"):
            render(payload, output)


if __name__ == "__main__":
    unittest.main()
