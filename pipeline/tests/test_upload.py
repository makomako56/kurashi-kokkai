import contextlib
import io
import json
import os
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from pipeline import upload


NOW = datetime(2026, 10, 27, 0, 0, tzinfo=timezone.utc)


class FakeYouTube:
    token = "not-a-real-token"

    def __init__(self, *, channel="UCexpected", channels=None, titles=()):
        self.channel = channel
        self.channels = [channel] if channels is None else channels
        self.titles = titles
        self.calls = []

    def get_json(self, resource, **params):
        self.calls.append((resource, params))
        if resource == "channels":
            return {"items": [{"id": id_, "contentDetails": {"relatedPlaylists": {"uploads": "playlist"}}}
                              for id_ in self.channels]}
        if resource == "playlistItems":
            return {"items": [{"snippet": {"title": title}} for title in self.titles]}
        raise AssertionError("unexpected API call")


class UploadTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "config").mkdir()
        (self.root / "config/channel.yaml").write_text("channel_id: UCexpected  # public channel ID\n", encoding="utf-8")
        self.episode = self.root / "episodes/ep000_sample"
        self.episode.mkdir(parents=True)
        (self.episode / "meta.json").write_text(json.dumps({
            "title": "テスト動画", "description": "説明", "tags": ["AI"], "category_id": "27"
        }), encoding="utf-8")
        self.approval = self.episode / "approval.json"
        self.approval.write_text(json.dumps({
            "approved_by": "owner", "approved_at": "2026-10-27T09:00:00+09:00",
            "publish_at": "2026-10-28T18:00:00+09:00"
        }), encoding="utf-8")
        self.video = self.root / "video.mp4"
        self.video.write_bytes(b"test video")
        self.thumbnail = self.root / "thumbnail.png"
        self.thumbnail.write_bytes(b"test image")

    def test_missing_approval_stops_before_api(self):
        self.approval.unlink()
        client = FakeYouTube()
        with self.assertRaisesRegex(upload.UploadError, "approval.json"):
            upload.run(self.root, "ep000_sample", video=self.video,
                       thumbnail=self.thumbnail, youtube=client, now=NOW)
        self.assertEqual(client.calls, [])

    def test_past_publish_time_stops_before_api(self):
        self.approval.write_text(json.dumps({
            "approved_by": "owner", "approved_at": "2026-10-27T09:00:00+09:00",
            "publish_at": "2026-10-26T18:00:00+09:00"
        }), encoding="utf-8")
        client = FakeYouTube()
        with self.assertRaisesRegex(upload.UploadError, "過去"):
            upload.run(self.root, "ep000_sample", video=self.video,
                       thumbnail=self.thumbnail, youtube=client, now=NOW)
        self.assertEqual(client.calls, [])

    def test_wrong_channel_stops_before_upload(self):
        client = FakeYouTube(channel="UCwrong")
        with patch.object(upload, "_video_upload") as insert:
            with self.assertRaisesRegex(upload.UploadError, "チャンネルID"):
                upload.run(self.root, "ep000_sample", video=self.video,
                           thumbnail=self.thumbnail, youtube=client, now=NOW)
            insert.assert_not_called()

    def test_channel_error_lists_count_and_public_ids(self):
        client = FakeYouTube(channels=["UCwrong1", "UCwrong2"])
        with self.assertRaises(upload.UploadError) as caught:
            upload.check_channel(client, "UCexpected")
        message = str(caught.exception)
        self.assertIn("認証したチャンネル数: 2", message)
        self.assertIn("UCwrong1", message)
        self.assertIn("UCwrong2", message)

    def test_no_channel_explains_brand_account_selection(self):
        client = FakeYouTube(channels=[])
        with self.assertRaises(upload.UploadError) as caught:
            upload.check_channel(client, "UCexpected")
        message = str(caught.exception)
        self.assertIn("認証したチャンネル数: 0", message)
        self.assertIn("見つかったチャンネルID: なし", message)
        self.assertIn("このアカウントにはチャンネルがありません（Playgroundでブランドアカウントを選ぶ）", message)

    def test_duplicate_title_stops_before_upload(self):
        client = FakeYouTube(titles=["別の動画", "テスト動画"])
        self.assertTrue(upload.already_uploaded(client, "テスト動画"))
        with patch.object(upload, "_video_upload") as insert:
            with self.assertRaisesRegex(upload.UploadError, "二重投稿"):
                upload.run(self.root, "ep000_sample", video=self.video,
                           thumbnail=self.thumbnail, youtube=client, now=NOW)
            insert.assert_not_called()

    def test_thumbnail_failure_keeps_video_id_and_marks_result_failed(self):
        client = FakeYouTube()
        with patch.object(upload, "_video_upload", return_value="video-123"), \
                patch.object(upload, "_set_thumbnail", side_effect=upload.UploadError("thumbnail failed")):
            with self.assertRaisesRegex(upload.UploadError, "thumbnail failed"):
                upload.run(self.root, "ep000_sample", video=self.video,
                           thumbnail=self.thumbnail, youtube=client, now=NOW)
        result = json.loads((self.root / "output/ep000_sample/upload/upload_result.json").read_text())
        self.assertEqual(result["video_id"], "video-123")
        self.assertEqual(result["thumbnail"], "failed")

    def test_thumbnail_set_does_not_upload_video(self):
        client = FakeYouTube()
        with patch.object(upload, "_video_upload") as video_upload, \
                patch.object(upload, "_set_thumbnail") as thumbnail_set:
            result = upload.set_thumbnail(self.root, "ep000_sample", "video-123",
                                          self.thumbnail, youtube=client)
        video_upload.assert_not_called()
        thumbnail_set.assert_called_once_with(client, "video-123", self.thumbnail)
        self.assertEqual(result["thumbnail"], "success")
        self.assertEqual([name for name, _ in client.calls], ["channels"])

    def test_existing_result_stops_before_api(self):
        target = self.root / "output/ep000_sample/upload/upload_result.json"
        target.parent.mkdir(parents=True)
        target.write_text(json.dumps({"video_id": "video-123", "url": "https://example.invalid"}),
                          encoding="utf-8")
        self.approval.unlink()
        client = FakeYouTube()
        result = upload.run(self.root, "ep000_sample", video=self.video,
                            thumbnail=self.thumbnail, youtube=client, now=NOW)
        self.assertEqual(result["video_id"], "video-123")
        self.assertEqual(result["status"], "already_uploaded")
        self.assertEqual(client.calls, [])

    def test_do_upload_false_does_not_call_run(self):
        stdout = io.StringIO()
        with patch.object(upload, "run", side_effect=AssertionError("upload called")), \
                contextlib.redirect_stdout(stdout):
            code = upload.main(["--root", str(self.root), "--episode", "ep000_sample",
                                "--do-upload", "false"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stdout.getvalue()), {"status": "not_run"})

    def test_dry_run_is_private_utc_and_never_calls_api(self):
        with patch.object(upload, "access_token", side_effect=AssertionError("API called")):
            result = upload.run(self.root, "ep000_sample", dry_run=True, now=NOW)
            self.assertEqual(result["request"]["status"]["privacyStatus"], "private")
            self.assertEqual(result["request"]["status"]["publishAt"], "2026-10-28T09:00:00Z")
            self.assertIs(result["request"]["status"]["selfDeclaredMadeForKids"], False)
            self.assertIs(result["request"]["status"]["containsSyntheticMedia"], True)

    def test_check_only_authenticates_and_checks_channel(self):
        self.approval.unlink()
        client = FakeYouTube()
        self.assertEqual(upload.run(self.root, "ep000_sample", upload_check=True, youtube=client),
                         {"channel_id": "UCexpected", "status": "ok"})
        self.assertEqual([name for name, _ in client.calls], ["channels"])

    def test_missing_secrets_names_only(self):
        with patch.object(upload, "_request") as request:
            with self.assertRaises(upload.UploadError) as context:
                upload.access_token({"YT_CLIENT_SECRET": "not-a-real-token"})
        request.assert_not_called()
        self.assertEqual(str(context.exception),
                         "GitHub Secretsがありません: YT_CLIENT_ID, YT_REFRESH_TOKEN")

    def test_cli_dry_run_output(self):
        approval = json.loads(self.approval.read_text(encoding="utf-8"))
        approval["publish_at"] = "2099-10-28T18:00:00+09:00"
        self.approval.write_text(json.dumps(approval), encoding="utf-8")
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = upload.main(["--root", str(self.root), "--episode", "ep000_sample", "--dry-run"])
        self.assertEqual(code, 0)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["request"]["status"]["privacyStatus"], "private")
        self.assertTrue(result["request"]["status"]["publishAt"].endswith("Z"))

    def test_github_actions_error_annotation_contains_only_upload_error(self):
        self.approval.unlink()
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = upload.main(["--root", str(self.root), "--episode", "ep000_sample", "--dry-run"])
        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "::error::エラー: 必須ファイルがありません: approval.json\n")
        self.assertEqual(stderr.getvalue(), "エラー: 必須ファイルがありません: approval.json\n")
        self.assertNotIn("not-a-real-token", stdout.getvalue())

    def test_generic_error_does_not_show_exception_or_annotation(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"GITHUB_ACTIONS": "true"}), \
                patch.object(upload, "run", side_effect=OSError("secret response body")), \
                contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = upload.main(["--root", str(self.root), "--episode", "ep000_sample", "--dry-run"])
        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertNotIn("secret response body", stderr.getvalue())

    def test_youtube_error_logs_reason_without_response_body(self):
        response = json.dumps({
            "error": {"errors": [{"reason": "forbidden", "message": "private server detail"}]},
            "secret": "must-not-be-logged",
        }).encode()
        error = urllib.error.HTTPError("https://example.invalid", 403, "Forbidden", {}, io.BytesIO(response))
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(upload.UploadError) as caught:
                upload._request("https://www.googleapis.com/upload/youtube/v3/thumbnails/set")
        message = str(caught.exception)
        self.assertIn("reason: forbidden", message)
        self.assertIn("https://www.youtube.com/verify", message)
        self.assertNotIn("private server detail", message)
        self.assertNotIn("must-not-be-logged", message)


if __name__ == "__main__":
    unittest.main()
