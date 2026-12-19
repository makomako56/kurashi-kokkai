"""Render a 1280x720 episode thumbnail from thumbnail.json with Playwright."""
import argparse
import json
import re
import struct
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import yaml

from pipeline.script_parser import load_characters

ROOT = Path(__file__).resolve().parent.parent
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 2_000_000
WIDTH, HEIGHT = 1280, 720
REQUIRED_FIELDS = {"main_text", "sub_text", "character", "expression", "accent"}
OPTIONAL_FIELDS = {"sub_character", "sub_expression"}
V3_FIELDS = {"lines", "characters"}
V4_FIELDS = {"style", "kicker", "from", "to", "headline", "mark", "tagline", "badge"}
V4_CHARACTER_FIELDS = {"character", "expression", "sub_character", "sub_expression", "characters"}
COLOR = re.compile(r"#[0-9a-fA-F]{6}\Z")
EPISODE = re.compile(r"ep[0-9]+_[\w-]+\Z")


def asset_url(root, relative):
    if not isinstance(relative, str):
        raise ValueError("素材のファイル名が不正です")
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"素材のパスが不正です: {relative}")
    absolute = (root / path).resolve()
    if not absolute.is_relative_to(root.resolve()) or not absolute.is_file():
        raise ValueError(f"素材がありません: {relative}")
    return "/" + path.as_posix()


def validate_input(data, characters, style, root=ROOT):
    if isinstance(data, dict) and data.get("style") == "v4":
        if V4_CHARACTER_FIELDS.intersection(data):
            raise ValueError("v4 ではキャラ欄は使わないでください")
        if not set(data).issubset(V4_FIELDS):
            raise ValueError("v4 の thumbnail.json に未定義の欄があります")
        if any(not isinstance(value, str) for value in data.values()):
            raise ValueError("v4 の全入力欄は文字列で指定してください")
        for field in ("kicker", "tagline", "badge"):
            if not data.get(field) or data[field] != data[field].strip() or "\n" in data[field]:
                raise ValueError(f"v4 の {field} は空白のない1行の文字列が必要です")
        mark = data.get("mark", "")
        if mark and (mark != mark.strip() or "\n" in mark or not 1 <= len(mark) <= 2):
            raise ValueError("v4 の mark は1〜2字の文字列で指定してください")
        has_numbers = bool(data.get("from") or data.get("to"))
        has_headline = bool(data.get("headline"))
        if has_numbers == has_headline:
            raise ValueError("v4 は from / to または headline のどちらか一方が必要です")
        if has_numbers:
            if not data.get("from") or not data.get("to"):
                raise ValueError("v4 の from と to は両方指定してください")
            for field in ("from", "to"):
                if data[field] != data[field].strip() or "\n" in data[field]:
                    raise ValueError(f"v4 の {field} は空白のない1行の文字列が必要です")
        else:
            headline = data["headline"]
            if "\r" in headline:
                raise ValueError("v4 の headline は1〜2行の文字列が必要です")
            headline_lines = headline.split("\n")
            if (not 1 <= len(headline_lines) <= 2 or
                    any(not line or line != line.strip() for line in headline_lines)):
                raise ValueError("v4 の headline は1〜2行の文字列が必要です")
        if not isinstance(style, dict) or not isinstance(style.get("font_file"), str):
            raise ValueError("thumbnail_style.yaml の font_file が必要です")
        font_url = asset_url(root, style["font_file"])
        if not font_url.endswith(".woff2"):
            raise ValueError("サムネのフォントは woff2 が必要です")
        return {field: data.get(field, "") for field in V4_FIELDS} | {
            "style": "v4", "font_url": font_url}

    by_key = {item["key"]: item for item in characters.values()}
    host = next((item for item in characters.values() if item["role"] == "host"), None)
    guest = next((item for item in characters.values() if item["role"] == "guest"), None)
    if not host or not guest or len(characters) != 2:
        raise ValueError("配役は host と guest の2人が必要です")

    def character_asset(item, image_name):
        asset_dir = item.get("asset_dir", item["key"])
        transparent_dir = item.get("transparent_dir", "transparent")
        return asset_url(root, f"assets/characters/{asset_dir}/{transparent_dir}/{image_name}")

    def face_area(item):
        area = item.get("face_area")
        if (not isinstance(area, list) or len(area) != 4 or
                any(type(value) is not int or value < 0 for value in area)):
            raise ValueError(f'{item["key"]}: face_area は非負整数4個が必要です')
        return area

    if (not isinstance(data, dict) or not REQUIRED_FIELDS.issubset(data) or
            not set(data).issubset(REQUIRED_FIELDS | OPTIONAL_FIELDS | V3_FIELDS)):
        raise ValueError("thumbnail.json には main_text、sub_text、character、expression、accent が必要です")
    if ("sub_character" in data) != ("sub_expression" in data):
        raise ValueError("sub_character と sub_expression は両方指定してください")
    main = data["main_text"]
    if not isinstance(main, str) or "\r" in main:
        raise ValueError("main_text は1〜2行の文字列が必要です")
    lines = main.split("\n")
    if not 1 <= len(lines) <= 2 or any(not 1 <= len(line.strip()) <= 10 or line != line.strip() for line in lines):
        raise ValueError("main_text は1〜2行、各行1〜10文字で指定してください")
    sub = data["sub_text"]
    if not isinstance(sub, str) or not 1 <= len(sub) <= 18 or sub != sub.strip() or "\n" in sub:
        raise ValueError("sub_text は1〜18文字の1行で指定してください")
    accent = data["accent"]
    if not isinstance(accent, str) or not COLOR.fullmatch(accent):
        raise ValueError("accent は #RRGGBB 形式が必要です")
    character = data["character"]
    if not isinstance(character, str) or character not in by_key:
        raise ValueError(f"未定義のキャラです: {character}")
    if character != guest["key"]:
        raise ValueError("サムネのメインキャラはこの回の guest を指定してください")
    expression = data["expression"]
    images = by_key[character].get("expressions", {})
    if not isinstance(expression, str) or expression not in images or not isinstance(images[expression], str):
        raise ValueError(f"未定義の表情または画像です: {expression}")
    image_name = images[expression]
    if Path(image_name).name != image_name or not image_name.endswith(".png"):
        raise ValueError("キャラ画像名が不正です")
    image_url = character_asset(by_key[character], image_name)
    sub_image_url = None
    if "sub_character" in data:
        sub_character = data["sub_character"]
        if (not isinstance(sub_character, str) or sub_character not in by_key or
                sub_character != host["key"]):
            raise ValueError(f"未定義またはメインと同じサブキャラです: {sub_character}")
        sub_expression = data["sub_expression"]
        sub_images = by_key[sub_character].get("expressions", {})
        if (not isinstance(sub_expression, str) or sub_expression not in sub_images or
                not isinstance(sub_images[sub_expression], str)):
            raise ValueError(f"未定義のサブキャラ表情または画像です: {sub_expression}")
        sub_image_name = sub_images[sub_expression]
        if Path(sub_image_name).name != sub_image_name or not sub_image_name.endswith(".png"):
            raise ValueError("サブキャラ画像名が不正です")
        sub_image_url = character_asset(by_key[sub_character], sub_image_name)
    has_v3_lines = "lines" in data
    has_v3_characters = "characters" in data
    if has_v3_lines != has_v3_characters:
        raise ValueError("v3 の lines と characters は両方指定してください")
    v3_lines = None
    character_urls = [image_url]
    character_faces = [face_area(by_key[character])]
    if sub_image_url:
        character_urls.append(sub_image_url)
        character_faces.append(face_area(by_key[data["sub_character"]]))
    else:
        # v3 thumbnails always show both people. Keep old thumbnail.json files
        # compatible by supplying the other character's default expression.
        partner = host["key"]
        partner_images = host.get("expressions", {})
        partner_image = partner_images.get("通常")
        if not isinstance(partner_image, str):
            raise ValueError(f"既定の表情がありません: {partner}")
        if Path(partner_image).name != partner_image or not partner_image.endswith(".png"):
            raise ValueError("既定のキャラ画像名が不正です")
        character_urls.append(character_asset(host, partner_image))
        character_faces.append(face_area(host))
    if has_v3_lines:
        raw_lines = data["lines"]
        if not isinstance(raw_lines, list) or not 3 <= len(raw_lines) <= 4:
            raise ValueError("lines は3〜4段で指定してください")
        v3_lines = []
        for line in raw_lines:
            if not isinstance(line, dict) or set(line) != {"segments"}:
                raise ValueError("lines の各段には segments だけを指定してください")
            segments = line["segments"]
            if not isinstance(segments, list) or not 1 <= len(segments) <= 6:
                raise ValueError("各段の segments は1〜6個で指定してください")
            normalized = []
            total_length = 0
            for segment in segments:
                if (not isinstance(segment, dict) or "text" not in segment or
                        not set(segment).issubset({"text", "color"})):
                    raise ValueError("segment には text と任意の color を指定してください")
                text = segment["text"]
                color = segment.get("color")
                if (not isinstance(text, str) or not text or text != text.strip() or
                        "\n" in text or "\r" in text):
                    raise ValueError("segment の text は空白のない1行で指定してください")
                if color is not None and (not isinstance(color, str) or not COLOR.fullmatch(color)):
                    raise ValueError("segment の color は #RRGGBB 形式が必要です")
                total_length += len(text)
                normalized.append({"text": text, "color": color})
            if not 1 <= total_length <= 18:
                raise ValueError("各段の文字は合計1〜18文字で指定してください")
            v3_lines.append(normalized)

        specs = data["characters"]
        if not isinstance(specs, list) or len(specs) != 2:
            raise ValueError("characters は異なる2人を指定してください")
        selected = {}
        for spec in specs:
            if not isinstance(spec, dict) or set(spec) != {"character", "expression"}:
                raise ValueError("characters には character と expression を指定してください")
            name, face = spec["character"], spec["expression"]
            if not isinstance(name, str) or name not in by_key:
                raise ValueError(f"未定義のキャラです: {name}")
            images = by_key[name].get("expressions", {})
            if not isinstance(face, str) or face not in images or not isinstance(images[face], str):
                raise ValueError(f"未定義の表情または画像です: {face}")
            image_name = images[face]
            if Path(image_name).name != image_name or not image_name.endswith(".png"):
                raise ValueError("キャラ画像名が不正です")
            selected[name] = image_name
        if set(selected) != {host["key"], guest["key"]}:
            raise ValueError("characters はこの回の host と guest を指定してください")
        # The guest is always the large main figure; the host is the smaller support figure.
        character_urls = [character_asset(guest, selected[guest["key"]]),
                          character_asset(host, selected[host["key"]])]
        character_faces = [face_area(guest), face_area(host)]
    if not isinstance(style, dict) or not isinstance(style.get("font_file"), str):
        raise ValueError("thumbnail_style.yaml の font_file が必要です")
    font_url = asset_url(root, style["font_file"])
    if not font_url.endswith(".woff2"):
        raise ValueError("サムネのフォントは woff2 が必要です")
    colors, layout = style.get("colors"), style.get("layout")
    color_keys = ("background_top", "background_bottom", "text", "stroke")
    layout_keys = ("text_x", "main_y", "sub_y", "text_width", "main_font_max",
                   "main_font_min", "sub_font_size", "character_width",
                   "character_right", "character_bottom", "sub_character_width",
                   "sub_character_right", "sub_character_bottom")
    if not isinstance(colors, dict) or any(not isinstance(colors.get(key), str) or
                                            not COLOR.fullmatch(colors[key]) for key in color_keys):
        raise ValueError("thumbnail_style.yaml の colors が不正です")
    if not isinstance(layout, dict) or any(type(layout.get(key)) is not int or
                                            abs(layout[key]) > 2000 for key in layout_keys):
        raise ValueError("thumbnail_style.yaml の layout が不正です")
    if not 1 <= layout["main_font_min"] <= layout["main_font_max"] or not 1 <= layout["sub_font_size"]:
        raise ValueError("thumbnail_style.yaml の文字サイズが不正です")
    if (not 1 <= layout["text_width"] <= WIDTH or
            not 1 <= layout["character_width"] <= WIDTH or
            not 1 <= layout["sub_character_width"] <= WIDTH):
        raise ValueError("thumbnail_style.yaml の幅が不正です")
    return {"main_lines": lines, "sub_text": sub, "accent": accent,
            "image_url": image_url, "sub_image_url": sub_image_url, "font_url": font_url,
            "lines": v3_lines, "character_urls": character_urls,
            "character_faces": character_faces,
            "colors": {key: colors[key] for key in color_keys},
            "layout": {key: layout[key] for key in layout_keys}}


def verify_png(path):
    path = Path(path)
    size = path.stat().st_size
    if not 24 <= size < MAX_BYTES:
        raise ValueError(f"サムネ画像は2MB未満が必要です（{size} bytes）")
    with path.open("rb") as stream:
        header = stream.read(24)
    if header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise ValueError("サムネ画像がPNGではありません")
    width, height = struct.unpack(">II", header[16:24])
    if (width, height) != (WIDTH, HEIGHT):
        raise ValueError(f"サムネ画像は1280x720が必要です（{width}x{height}）")


NODE_SCRIPT = r"""
const fs = require("fs");
const { chromium } = require("playwright");
(async () => {
  const [port, output] = process.argv.slice(1);
  const payload = JSON.parse(fs.readFileSync(0, "utf8"));
  const browser = await chromium.launch({headless:true});
  try {
    const context = await browser.newContext({viewport:{width:1280,height:720},deviceScaleFactor:1});
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:" + port + "/", {waitUntil:"load"});
    await page.setContent(`<!doctype html><html lang="ja"><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}html,body{width:1280px;height:720px;overflow:hidden}
body{position:relative;font-family:Maru,sans-serif;font-weight:900;background:#24345c}
.card{position:absolute;left:14px;top:14px;width:1196px;height:692px;border-radius:26px;overflow:hidden;background:radial-gradient(ellipse 80% 90% at 70% 60%,#2b3f7a 0%,#141c3a 70%)}
.grid{position:absolute;inset:0;background:linear-gradient(rgba(120,170,255,.10) 2px,transparent 2px) 0 0/48px 48px,linear-gradient(90deg,rgba(120,170,255,.10) 2px,transparent 2px) 0 0/48px 48px}
.glow{position:absolute;right:-80px;bottom:-120px;width:760px;height:760px;border-radius:50%;background:radial-gradient(circle,rgba(255,170,60,.45),transparent 62%)}
.side{position:absolute;right:0;top:0;width:70px;height:720px;display:flex;align-items:center;justify-content:center}.side span{writing-mode:vertical-rl;color:#fff;font-size:30px;letter-spacing:.12em;white-space:nowrap}.side b{color:#ffb35c}
.character{position:absolute;filter:drop-shadow(4px 0 0 #fff) drop-shadow(-4px 0 0 #fff) drop-shadow(0 -4px 0 #fff) drop-shadow(0 10px 18px rgba(0,0,0,.5))}.main{left:826px;top:45px;height:800px}.sub-character{left:650px;top:330px;height:400px}
.box{position:absolute;left:30px;transform:skew(-7deg);white-space:nowrap;line-height:1;z-index:2}.box>span{display:inline-block;transform:skew(7deg)}
.b1{top:34px;background:#fff;padding:12px 24px 16px;font-size:66px;color:#141c3a;border-radius:6px}.b2{top:150px;padding:0 10px;font-size:130px;color:#fff;letter-spacing:-.05em;paint-order:stroke fill;-webkit-text-stroke:20px #141c3a;filter:drop-shadow(0 8px 0 #000)}
.b3{top:318px;font-size:150px;color:#fff;letter-spacing:-.05em;padding:0 10px;paint-order:stroke fill;-webkit-text-stroke:20px #141c3a;filter:drop-shadow(0 8px 0 #000)}.b4{top:540px;background:#141c3a;border:5px solid #fff;padding:12px 22px 16px;font-size:48px;color:#fff;border-radius:8px}.b4>span>span+span{margin-left:.25em}
</style><body><div class="card"><div class="grid"></div><div class="glow"></div><img id="person1" class="character main" alt=""><img id="person2" class="character sub-character" alt=""><div id="copy"></div></div><div class="side"><span>法案、<b>3行</b>で頼む。</span></div></body></html>`, {waitUntil:"load"});
    await page.evaluate(async data => {
      const font=new FontFace("Maru",'url("'+data.font_url+'")',{weight:"900"});
      document.fonts.add(await font.load());await document.fonts.ready;
      const fallback=[...data.main_lines.map(text=>[{text,color:null}]),[{text:data.sub_text,color:data.accent}]];
      const lines=data.lines || fallback;
      const copy=document.getElementById("copy");
      const classes=data.lines ? lines.map((_,index)=>"b"+(index+1)) :
        (data.main_lines.length===2 ? ["b1","b2","b4"] : ["b2","b4"]);
      lines.forEach((segments,index)=>{
        const box=document.createElement("div");box.className="box "+classes[index];
        const row=document.createElement("span");
        segments.forEach(segment=>{const span=document.createElement("span");span.textContent=segment.text;if(segment.color)span.style.color=segment.color;row.appendChild(span)});
        box.appendChild(row);copy.appendChild(box);
      });
      const people=data.character_urls;
      for(let i=0;i<2;i++){
        const image=document.getElementById("person"+(i+1));
        if(people[i]){image.src=people[i];await image.decode()}else{image.hidden=true}
      }
      await new Promise(resolve=>requestAnimationFrame(()=>resolve()));
      const faces=[...document.querySelectorAll(".character:not([hidden])")].map((image,index)=>{
        const rect=image.getBoundingClientRect(),scale=rect.height/image.naturalHeight;
        const [left,top,right,bottom]=data.character_faces[index];
        return {name:image.className,x1:rect.left+left*scale,y1:rect.top+top*scale,
          x2:rect.left+right*scale,y2:rect.top+bottom*scale};
      });
      const intersects=(a,b)=>a.x1<b.x2&&b.x1<a.x2&&a.y1<b.y2&&b.y1<a.y2;
      const bounds=document.querySelector(".card").getBoundingClientRect();
      const boxRect=box=>{const rect=box.getBoundingClientRect();return {
        name:box.textContent,x1:rect.left,y1:rect.top,x2:rect.right,y2:rect.bottom};};
      const minimum={b1:36,b2:56,b3:56,b4:28};
      [...document.querySelectorAll(".box")].forEach(box=>{
        const kind=[...box.classList].find(name=>minimum[name]);
        let size=parseFloat(getComputedStyle(box).fontSize);
        let rect=boxRect(box);
        while((rect.x2>bounds.right-20 || faces.some(face=>intersects(face,rect))) && size>minimum[kind]){
          size=Math.max(minimum[kind],size-2);box.style.fontSize=size+"px";rect=boxRect(box);
        }
      });
      const boxes=[...document.querySelectorAll(".box")].map(box=>{
        const rect=box.getBoundingClientRect();
        return {name:box.textContent,x1:rect.left,y1:rect.top,x2:rect.right,y2:rect.bottom};
      });
      const overflow=boxes.filter(box=>box.x1<bounds.left || box.x2>bounds.right-20);
      if(overflow.length)throw new Error("文字のはみ出しを検出: "+overflow.map(box=>box.name).join(", "));
      const overlaps=[];
      faces.forEach((face,index)=>{
        faces.slice(index+1).forEach(other=>intersects(face,other)&&overlaps.push(face.name+" × "+other.name));
        boxes.forEach(box=>intersects(face,box)&&overlaps.push(face.name+" × "+box.name));
      });
      window.__overlaps=overlaps;
      if(overlaps.length)throw new Error("顔の重なりを検出: "+overlaps.join(", "));
    }, payload);
    await page.screenshot({path:output,type:"png",animations:"disabled"});
    await context.close();
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error.stack || error); process.exit(1); });
"""


NODE_SCRIPT_V4 = r"""
const fs = require("fs");
const { chromium } = require("playwright");
(async () => {
  const [port, output] = process.argv.slice(1);
  const data = JSON.parse(fs.readFileSync(0, "utf8"));
  const browser = await chromium.launch({headless:true});
  try {
    const context = await browser.newContext({viewport:{width:1280,height:720},deviceScaleFactor:1});
    const page = await context.newPage();
    await page.goto("http://127.0.0.1:" + port + "/", {waitUntil:"load"});
    await page.setContent(`<!doctype html><html lang="ja"><meta charset="utf-8"><style>
@font-face{font-family:ZenMaru;src:url("${data.font_url}");font-weight:900}
*{box-sizing:border-box;margin:0;padding:0}html,body{width:1280px;height:720px;overflow:hidden}
body{position:relative;background:#fbf7ee;color:#1f2a2e;font-family:"Noto Sans CJK JP","Noto Sans JP",sans-serif;font-weight:900}
.bar{position:absolute;left:0;top:0;bottom:0;width:26px;background:#3f8f6b}
.kicker{position:absolute;left:70px;top:46px;font-size:74px;line-height:1.15;letter-spacing:-.02em;white-space:nowrap}
.kicker span{background:linear-gradient(transparent 62%,#f2b632 62%)}
.nums{position:absolute;left:58px;top:150px;height:350px;display:flex;align-items:flex-end;white-space:nowrap}
.number{font-variant-numeric:lining-nums tabular-nums}.to small{font-size:.45em;letter-spacing:0}
.number-main{display:inline}
.from{font-size:260px;line-height:.8;color:#c9c3b4;letter-spacing:-.06em}
.to{font-size:430px;line-height:.78;color:#3f8f6b;letter-spacing:-.07em}
.arrow{width:150px;height:30px;background:#3f8f6b;margin:0 20px 110px;position:relative;flex:none}
.arrow:after{content:"";position:absolute;right:-40px;top:-30px;border-left:50px solid #3f8f6b;border-top:45px solid transparent;border-bottom:45px solid transparent}
.headline{position:absolute;left:70px;right:110px;top:165px;height:330px;display:flex;flex-direction:column;justify-content:center;font-size:150px;line-height:1.02;letter-spacing:-.055em;color:#3f8f6b}
.headline div{white-space:nowrap}
.mark{position:absolute;right:120px;top:160px;width:170px;height:170px;border-radius:50%;background:#f2b632;font-size:130px;line-height:1;display:flex;align-items:center;justify-content:center;transform:rotate(10deg)}
.foot{position:absolute;left:70px;bottom:44px;display:flex;gap:20px;align-items:center;white-space:nowrap}
.tagline{font-size:50px;line-height:1.15;background:#1f2a2e;color:#fbf7ee;padding:8px 26px}
.badge{font-size:36px;line-height:1.15;border:5px solid #1f2a2e;padding:6px 18px}
.channel{position:absolute;right:22px;top:0;bottom:0;writing-mode:vertical-rl;font-family:ZenMaru,sans-serif;font-size:30px;letter-spacing:.08em;display:flex;align-items:center;justify-content:center;color:#3f8f6b;white-space:nowrap}
</style><body><div class="bar"></div><div class="kicker"><span></span></div><div class="nums"><span class="number from"></span><span class="arrow"></span><span class="number to"></span></div><div class="headline"></div><div class="mark"></div><div class="foot"><span class="tagline"></span><span class="badge"></span></div><div class="channel">法案、3行で頼む。</div></body></html>`, {waitUntil:"load"});
    const metrics=await page.evaluate(async data => {
      await document.fonts.ready;
      document.querySelector(".kicker span").textContent=data.kicker;
      document.querySelector(".tagline").textContent=data.tagline;
      document.querySelector(".badge").textContent=data.badge;
      const mark=document.querySelector(".mark");
      mark.textContent=data.mark;if(!data.mark)mark.hidden=true;
      const split=value=>{const match=value.match(/^([0-9０-９.,]+)(.*)$/u);return match ? [match[1],match[2]] : [value,""]};
      const setToNumber=(element,value)=>{const [number,unit]=split(value);const main=document.createElement("span");main.className="number-main";main.textContent=number;element.replaceChildren(main);if(unit){const small=document.createElement("small");small.textContent=unit;element.appendChild(small)}};
      const nums=document.querySelector(".nums"),headline=document.querySelector(".headline");
      if(data.headline){
        nums.hidden=true;
        headline.replaceChildren(...data.headline.split("\n").map(text=>{const row=document.createElement("div");row.textContent=text;return row}));
        if(data.mark)headline.style.right="320px";
      }else{
        headline.hidden=true;document.querySelector(".from").textContent=data.from;setToNumber(document.querySelector(".to"),data.to);
      }
      const fit=(element,minSize,maxWidth,maxHeight)=>{
        let size=parseFloat(getComputedStyle(element).fontSize);
        while((element.scrollWidth>maxWidth || element.scrollHeight>maxHeight) && size>minSize){size=Math.max(minSize,size-2);element.style.fontSize=size+"px"}
      };
      fit(document.querySelector(".kicker"),36,1050,100);
      fit(document.querySelector(".tagline"),28,760,90);
      fit(document.querySelector(".badge"),24,340,90);
      if(data.headline)fit(headline,64,parseFloat(getComputedStyle(headline).width),330);
      else{
        const from=document.querySelector(".from"),to=document.querySelector(".to");
        let fromSize=parseFloat(getComputedStyle(from).fontSize),toSize=parseFloat(getComputedStyle(to).fontSize);
        const maxRight=1060,minFrom=90,minTo=140;
        while(nums.getBoundingClientRect().right>maxRight && (fromSize>minFrom || toSize>minTo)){
          fromSize=Math.max(minFrom,fromSize-2);toSize=Math.max(minTo,toSize-2);
          from.style.fontSize=fromSize+"px";to.style.fontSize=toSize+"px";
        }
      }
      await new Promise(resolve=>requestAnimationFrame(()=>resolve()));
      const selectors=[".kicker",".from",".to",".headline",".mark",".tagline",".badge",".channel"];
      const boxes=selectors.map(selector=>document.querySelector(selector)).filter(element=>!element.hidden).map(element=>{
        const rect=element.getBoundingClientRect();return {name:element.className,x1:rect.left,y1:rect.top,x2:rect.right,y2:rect.bottom};
      });
      const contentOverflow=[headline].filter(element=>
        !element.hidden && (element.scrollWidth>element.clientWidth+1 || element.scrollHeight>element.clientHeight+1));
      const overflow=boxes.filter(box=>box.x1<0 || box.y1<0 || box.x2>1280 || box.y2>720);
      const intersects=(a,b)=>a.x1<b.x2&&b.x1<a.x2&&a.y1<b.y2&&b.y1<a.y2;
      const isToMarkPair=(a,b)=>[a.name,b.name].includes("number to")&&[a.name,b.name].includes("mark");
      const overlaps=[];boxes.forEach((box,index)=>boxes.slice(index+1).forEach(other=>
        !isToMarkPair(box,other)&&intersects(box,other)&&overlaps.push(box.name+" × "+other.name)));
      const toElement=document.querySelector(".to");
      if(!toElement.hidden&&!mark.hidden){
        const markBox=boxes.find(box=>box.name==="mark");
        const canvas=document.createElement("canvas"),context=canvas.getContext("2d");
        const inkBoxes=[...toElement.querySelectorAll(".number-main, small")].map(part=>{
          const marker=document.createElement("i");
          marker.style.cssText="display:inline-block;width:0;height:0;padding:0;margin:0;border:0;vertical-align:baseline";
          part.prepend(marker);
          const origin=marker.getBoundingClientRect(),style=getComputedStyle(part),text=part.textContent;
          context.font=`${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
          const measured=context.measureText(text);
          marker.remove();
          return {x1:origin.left-measured.actualBoundingBoxLeft,y1:origin.top-measured.actualBoundingBoxAscent,
            x2:origin.left+measured.actualBoundingBoxRight,y2:origin.top+measured.actualBoundingBoxDescent};
        });
        if(inkBoxes.some(box=>intersects(box,markBox)))overlaps.push("number to × mark");
      }
      window.__overlaps=overlaps;
      if(overflow.length || contentOverflow.length)throw new Error("文字のはみ出しを検出: "+
        [...overflow.map(box=>box.name),...contentOverflow.map(element=>element.className)].join(", "));
      if(overlaps.length)throw new Error("文字の重なりを検出: "+overlaps.join(", "));
      return {fromFontSize:data.headline ? null : parseFloat(getComputedStyle(document.querySelector(".from")).fontSize),
        toFontSize:data.headline ? null : parseFloat(getComputedStyle(document.querySelector(".to")).fontSize),
        numsRight:data.headline ? null : document.querySelector(".nums").getBoundingClientRect().right};
    }, data);
    await page.screenshot({path:output,type:"png",animations:"disabled"});
    process.stdout.write(JSON.stringify(metrics));
    await context.close();
  } finally { await browser.close(); }
})().catch(error => { console.error(error.stack || error); process.exit(1); });
"""


def render(payload, output):
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

    handler = partial(QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        script = NODE_SCRIPT_V4 if payload.get("style") == "v4" else NODE_SCRIPT
        result = subprocess.run(
            ["node", "-e", script, str(server.server_address[1]), str(output)],
            input=json.dumps(payload, ensure_ascii=False), capture_output=True, text=True,
            cwd=ROOT, timeout=120)
        if result.returncode:
            raise RuntimeError("Playwrightのサムネ撮影に失敗: " + result.stderr[-2000:])
        if payload.get("style") == "v4":
            return json.loads(result.stdout)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--episode", required=True)
    args = parser.parse_args()
    if not EPISODE.fullmatch(args.episode):
        parser.error("episode の形式が不正です")
    episode = ROOT / "episodes" / args.episode
    output = ROOT / "output" / args.episode / "thumbnail"
    try:
        if episode.is_symlink() or not episode.is_dir():
            raise ValueError(f"エピソードがありません: {args.episode}")
        if output.exists():
            raise ValueError(f"出力先が既にあります: {output}")
        data = json.loads((episode / "thumbnail.json").read_text(encoding="utf-8"))
        characters = load_characters(ROOT / "config/characters.yaml", episode / "meta.json")
        style = yaml.safe_load((ROOT / "config/thumbnail_style.yaml").read_text(encoding="utf-8"))
        payload = validate_input(data, characters, style)
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".thumbnail-") as temporary:
            staging = Path(temporary) / "thumbnail"
            staging.mkdir()
            image = staging / "thumbnail.png"
            render(payload, image)
            verify_png(image)
            staging.rename(output)
        print(f"サムネ完成: {output / 'thumbnail.png'}")
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.TimeoutExpired,
            json.JSONDecodeError, yaml.YAMLError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    main()
