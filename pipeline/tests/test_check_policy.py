from datetime import date
import json
from pathlib import Path
import tempfile
import unittest

import yaml

from pipeline.check_policy import PolicyError, check_policy


VALID_SCRIPT = """# ── 賛成
ことは「法案は提出され、負担が減るという意見です」
そうた「手続きも簡単になるという見方です」
# ── 反対
ことは「財源への懸念があるという意見です」
そうた「制度が複雑になるという見方です」
"""


class PolicyTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.episode = self.root / "episodes" / "ep001_test"
        (self.root / "config").mkdir()
        self.episode.mkdir(parents=True)
        (self.root / "config" / "ng_words.txt").write_text("売国\n絶対\n", encoding="utf-8")
        (self.root / "config" / "election_calendar.yaml").write_text("elections: []\n", encoding="utf-8")
        (self.episode / "script.txt").write_text(VALID_SCRIPT, encoding="utf-8")
        self.write_json("meta.json", {"title": "制度を解説"})
        self.write_json("thumbnail.json", {"lines": ["制度", "3行解説"]})
        (self.episode / "research.md").write_text(
            "取得日: 2026-12-06\n## 一次情報\nhttps://example.go.jp/source\n"
            "## 報道\nhttps://news-a.example/article\nhttps://news-b.example/article\n",
            encoding="utf-8")

    def tearDown(self):
        self.temporary.cleanup()

    def write_json(self, name, data):
        (self.episode / name).write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def write_election(self):
        calendar = {"elections": [{
            "name": "テスト選挙", "start": "2026-12-01", "vote": "2026-12-10"}]}
        (self.root / "config" / "election_calendar.yaml").write_text(
            yaml.safe_dump(calendar, allow_unicode=True), encoding="utf-8")

    def assert_policy_error(self, message):
        return self.assertRaisesRegex(PolicyError, message)

    def test_valid_episode_passes(self):
        check_policy(self.episode, self.root)

    def test_stops_when_pros_and_cons_are_unbalanced(self):
        script = VALID_SCRIPT.replace("そうた「制度が複雑になるという見方です」\n", "")
        (self.episode / "script.txt").write_text(script, encoding="utf-8")
        with self.assert_policy_error("セリフ数の差が2割"):
            check_policy(self.episode, self.root)

    def test_stops_on_ng_word(self):
        self.write_json("thumbnail.json", {"lines": ["絶対お得"]})
        with self.assert_policy_error("NGワード「絶対」"):
            check_policy(self.episode, self.root)

    def test_stops_on_ng_word_in_v4_field(self):
        self.write_json("thumbnail.json", {
            "style": "v4", "kicker": "制度", "headline": "暮らしが変わる？",
            "tagline": "影響を確認", "badge": "絶対成立"})
        with self.assert_policy_error("NGワード「絶対」"):
            check_policy(self.episode, self.root)

    def test_stops_without_stage_word(self):
        script = VALID_SCRIPT.replace("提出され、", "検討され、")
        (self.episode / "script.txt").write_text(script, encoding="utf-8")
        with self.assert_policy_error("段階語"):
            check_policy(self.episode, self.root)

    def test_stops_candidate_focus_during_election(self):
        self.write_json("meta.json", {"title": "制度を解説", "candidate_focus": True})
        self.write_election()
        with self.assert_policy_error("candidate_focus"):
            check_policy(self.episode, self.root, today=date(2026, 12, 6))

    def test_stops_publish_on_vote_day_in_japan(self):
        self.write_election()
        self.write_json("approval.json", {"publish_at": "2026-12-09T15:00:00Z"})
        with self.assert_policy_error("投票日当日"):
            check_policy(self.episode, self.root)

    def test_stops_when_research_has_no_primary_source(self):
        (self.episode / "research.md").write_text(
            "取得日: 2026-12-06\n## 報道\nhttps://news-a.example/a\nhttps://news-b.example/b\n",
            encoding="utf-8")
        with self.assert_policy_error("一次情報のURLが1件も"):
            check_policy(self.episode, self.root)

    def test_stops_when_research_has_fewer_than_two_news_sources(self):
        (self.episode / "research.md").write_text(
            "取得日: 2026-12-06\n## 一次情報\nhttps://example.go.jp/source\n"
            "## 報道\nhttps://news-a.example/a\nhttps://news-a.example/b\n", encoding="utf-8")
        with self.assert_policy_error("報道URLが2社未満"):
            check_policy(self.episode, self.root)

    def test_passes_without_news_sources(self):
        (self.episode / "research.md").write_text(
            "取得日: 2026-12-06\n## 一次情報\nhttps://example.go.jp/source\n",
            encoding="utf-8")
        check_policy(self.episode, self.root)

    def test_research_sections_change_only_at_level_two_headings(self):
        (self.episode / "research.md").write_text(
            "取得日: 2026-12-06\n"
            "## 法案の段階\n"
            "- 報道だけの段階かを一次資料で確認\n"
            "https://example.go.jp/status\n"
            "## 出典（一次情報）\n"
            "https://example.go.jp/source\n"
            "## 報道\n"
            "- 出典（一次情報）との違いを確認\n"
            "https://news-a.example/a\n"
            "https://news-b.example/b\n",
            encoding="utf-8")
        check_policy(self.episode, self.root)

    def test_stops_when_research_has_no_acquired_date(self):
        (self.episode / "research.md").write_text(
            "## 一次情報\nhttps://example.go.jp/source\n"
            "## 報道\nhttps://news-a.example/a\nhttps://news-b.example/b\n", encoding="utf-8")
        with self.assert_policy_error("取得日の記載"):
            check_policy(self.episode, self.root)


if __name__ == "__main__":
    unittest.main()
