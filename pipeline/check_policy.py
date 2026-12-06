"""動画を生成する前に、中立性と選挙期間のポリシーを検査する。"""

from datetime import date, datetime
import json
from pathlib import Path
import re
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import yaml


JST = ZoneInfo("Asia/Tokyo")
STAGE_WORDS = ("成立", "閣議決定", "提出", "審議入り", "可決", "公布", "施行", "報道によると")
SECTION_HEADERS = {"# ── 賛成": "賛成", "# ── 反対": "反対"}
DIALOGUE = re.compile(r"^[^「]+「(.+)」(?:\{[^{}]+\})?$")
URL = re.compile(r"https?://[^\s)>】]+")


class PolicyError(ValueError):
    """中立性または選挙期間のポリシー違反。"""


def _read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except OSError as exc:
        raise PolicyError(f"{Path(path).name} を読めません（{exc}）") from exc


def _read_json(path):
    try:
        data = json.loads(_read_text(path))
    except json.JSONDecodeError as exc:
        raise PolicyError(f"{Path(path).name} のJSONが不正です（{exc}）") from exc
    if not isinstance(data, dict):
        raise PolicyError(f"{Path(path).name} はオブジェクトにしてください")
    return data


def _all_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _all_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _all_strings(item)


def _section_totals(script):
    totals = {"賛成": [0, 0], "反対": [0, 0]}
    section = None
    for raw in script.splitlines():
        line = raw.strip()
        matched_header = next((name for marker, name in SECTION_HEADERS.items()
                               if line.startswith(marker)), None)
        if matched_header:
            section = matched_header
            continue
        if line.startswith("# ──"):
            section = None
            continue
        if section:
            match = DIALOGUE.fullmatch(line)
            if match:
                totals[section][0] += 1
                totals[section][1] += len(match.group(1))
    return totals


def _check_balance(script):
    totals = _section_totals(script)
    for index, label in ((0, "セリフ数"), (1, "文字数")):
        agree, disagree = totals["賛成"][index], totals["反対"][index]
        larger = max(agree, disagree)
        if larger and abs(agree - disagree) / larger > 0.2:
            raise PolicyError(
                f"賛成・反対の{label}の差が2割を超えています"
                f"（賛成{agree}、反対{disagree}）")


def _load_elections(path):
    try:
        data = yaml.safe_load(_read_text(path))
    except yaml.YAMLError as exc:
        raise PolicyError(f"election_calendar.yaml が不正です（{exc}）") from exc
    if not isinstance(data, dict) or not isinstance(data.get("elections"), list):
        raise PolicyError("election_calendar.yaml: elections の配列が必要です")
    return data["elections"]


def _as_date(value, field):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise PolicyError(f"election_calendar.yaml: {field} は YYYY-MM-DD 形式にしてください") from exc
    raise PolicyError(f"election_calendar.yaml: {field} が必要です")


def _election_dates(election):
    if not isinstance(election, dict):
        raise PolicyError("election_calendar.yaml: 各選挙はオブジェクトにしてください")
    return _as_date(election.get("start"), "start"), _as_date(election.get("vote"), "vote")


def _publish_date(value):
    if not isinstance(value, str) or not value.strip():
        raise PolicyError("approval.json: publish_at が不正です")
    try:
        published = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise PolicyError("approval.json: publish_at が不正です") from exc
    if published.tzinfo is None:
        published = published.replace(tzinfo=JST)
    return published.astimezone(JST).date()


def _research_urls(research):
    primary, reports = [], []
    section = None
    for raw in research.splitlines():
        line = raw.strip()
        if "一次情報" in line:
            section = "primary"
        elif "報道" in line:
            section = "reports"
        urls = URL.findall(line)
        if section == "primary":
            primary.extend(urls)
        elif section == "reports":
            reports.extend(urls)
    report_domains = {urlparse(url).hostname for url in reports if urlparse(url).hostname}
    return primary, report_domains


def check_policy(episode_dir, root, *, today=None):
    """1回分を検査し、違反があれば ``PolicyError`` を送出する。"""
    episode_dir, root = Path(episode_dir), Path(root)
    script = _read_text(episode_dir / "script.txt")
    meta = _read_json(episode_dir / "meta.json")
    thumbnail = _read_json(episode_dir / "thumbnail.json")

    _check_balance(script)

    ng_words = [line.strip() for line in _read_text(root / "config" / "ng_words.txt").splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    targets = (("タイトル", str(meta.get("title", ""))),
               ("サムネ", "\n".join(_all_strings(thumbnail))),
               ("台本", script))
    for word in ng_words:
        for target_name, target in targets:
            if word in target:
                raise PolicyError(f"NGワード「{word}」が{target_name}に含まれています")

    if not any(word in script for word in STAGE_WORDS):
        raise PolicyError("台本に段階語（成立・提出・審議入りなど）がありません")

    elections = _load_elections(root / "config" / "election_calendar.yaml")
    today = today or datetime.now(JST).date()
    if meta.get("candidate_focus") is True:
        for election in elections:
            start, vote = _election_dates(election)
            if start <= today <= vote:
                raise PolicyError("選挙期間中は candidate_focus: true の回を生成できません")

    approval_path = episode_dir / "approval.json"
    if approval_path.exists():
        publish_at = _read_json(approval_path).get("publish_at")
        publish_date = _publish_date(publish_at)
        for election in elections:
            _, vote = _election_dates(election)
            if publish_date == vote:
                raise PolicyError(f"投票日当日（{vote.isoformat()}）には公開できません")

    research = _read_text(episode_dir / "research.md")
    primary_urls, report_domains = _research_urls(research)
    if not primary_urls:
        raise PolicyError("research.md に一次情報のURLが1件もありません")
    if len(report_domains) < 2:
        raise PolicyError("research.md の報道URLが2社未満です")
    if "取得日" not in research:
        raise PolicyError("research.md に取得日の記載がありません")

