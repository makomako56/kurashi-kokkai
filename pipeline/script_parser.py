"""Parse the production script without changing dialogue text."""
import argparse
import json
import re
import warnings
from pathlib import Path

import yaml


MOTIONS = {"ぴょん", "びくっ", "うんうん", "かしげ", "ずいっ", "しょんぼり"}


class ScriptError(ValueError):
    """Invalid script, with source path and line number."""


def _character(key, item, role, common_expressions=None):
    if not isinstance(item, dict):
        raise ValueError(f"{key}: キャラ設定はマッピングが必要です")
    display_name = item.get("display_name")
    expressions = item.get("expressions", common_expressions)
    if not isinstance(display_name, str) or not display_name.strip():
        raise ValueError(f"{key}: display_name が必要です")
    if isinstance(expressions, list):
        expressions = {name: None for name in expressions}
    if not isinstance(expressions, dict) or "通常" not in expressions:
        raise ValueError(f"{key}: expressions.通常 が必要です")
    color = item.get("color")
    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError(f"{key}: color は #RRGGBB 形式が必要です")
    result = dict(item)
    result.update(key=key, role=role, expressions=expressions)
    return display_name, result


def load_characters(path, meta_path):
    with Path(path).open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: キャラ設定はマッピングが必要です")
    hosts, guests = data.get("host"), data.get("guests")
    if not isinstance(hosts, dict) or not isinstance(guests, dict):
        raise ValueError(f"{path}: host と guests が必要です")
    try:
        meta = json.loads(Path(meta_path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{meta_path}: JSONが不正です") from exc
    cast = meta.get("cast") if isinstance(meta, dict) else None
    if not isinstance(cast, dict) or set(cast) != {"host", "guest"}:
        raise ValueError(f"{meta_path}: cast には host と guest が必要です")
    host_key, guest_key = cast["host"], cast["guest"]
    if host_key not in hosts:
        raise ValueError(f"{meta_path}: host の配役が未定義です: {host_key}")
    if guest_key not in guests:
        raise ValueError(f"{meta_path}: guest の配役が未定義です: {guest_key}")
    selected = (
        _character(host_key, hosts[host_key], "host"),
        _character(guest_key, guests[guest_key], "guest", data.get("guest_expressions")),
    )
    if selected[0][0] == selected[1][0]:
        raise ValueError(f"{path}: 配役2人の display_name が重複しています")
    return dict(selected)


def parse_script(path, characters, *, check_slides=True):
    """Return dialogue dicts; slide directives apply to following dialogue.

    slide is a zero-padded string, or None before the first directive.
    Expressions with null image assets are valid declared expressions.
    """
    path = Path(path)
    result = []
    slide = None
    for line_number, raw in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue

        def fail(message):
            raise ScriptError(f"{path}:{line_number}: {message}")

        match = re.fullmatch(r"\[(スライド|画面):\s*([0-9]+)\]", line)
        if match:
            kind, digits = match.groups()
            number = int(digits)
            if number < 1:
                fail(f"{kind}番号は1以上にしてください")
            slide = f"{number:02d}"
            asset = (Path("slides") / f"{slide}.png" if kind == "スライド"
                     else Path("pages") / f"{slide}.html")
            if check_slides and not (path.parent / asset).is_file():
                fail(f"{kind}ファイルがありません: {asset}")
            continue
        if line == "[表示]":
            continue
        match = re.fullmatch(r"([^「]+)「(.+)」(?:\{([^{}]+)\})?", line)
        if not match:
            fail("形式が不正です。話者「セリフ」{表情} または [スライド: 03] を使ってください")
        speaker, text, tag = match.groups()
        expression = tag or "通常"
        if "|" in expression:
            expression, motion = expression.split("|", 1)
            if motion not in MOTIONS:
                fail(f"未定義の動き: {motion}")
        if speaker not in characters:
            cast_names = "、".join(characters)
            fail(f"配役外の話者です: {speaker}（この回の配役: {cast_names}）")
        if not text.strip():
            fail("セリフが空です")
        if expression not in characters[speaker]["expressions"]:
            fail(f"{speaker} の未定義の表情: {expression}")
        if len(text) > 40:
            warnings.warn(f"{path}:{line_number}: セリフが40字を超えています（{len(text)}字）", stacklevel=2)
        result.append(dict(line=line_number, speaker=speaker, text=text, expression=expression, slide=slide))
    if not result:
        raise ScriptError(f"{path}:1: セリフがありません")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path)
    parser.add_argument("--characters", type=Path, default=Path("config/characters.yaml"))
    parser.add_argument("--no-slide-check", action="store_true")
    args = parser.parse_args()
    try:
        lines = parse_script(
            args.script,
            load_characters(args.characters, args.script.parent / "meta.json"),
            check_slides=not args.no_slide_check,
        )
    except (OSError, ValueError, yaml.YAMLError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print(json.dumps(lines, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
