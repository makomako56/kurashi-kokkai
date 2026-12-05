# Codex 向け作業ルール（法案、3行で頼む。）

## このリポジトリ
YouTube チャンネル「法案、3行で頼む。」の制作リポジトリ。国会の法案や政治の動きのうち生活に関係するものを、解説役と質問役の会話で中立に伝える 5〜8 分の動画を、毎日 19:00 に予約投稿する。動画工場は `makomako56/ai-money-channel` から流用している。

最初に読むもの：`tasks/指示ログ.md`、`tasks/board.md`、依頼書（`docs/作業依頼/NN_*.md`）。**読むのは依頼書に書かれたファイルだけ**（利用上限の節約）。

## 役割
- オーナー：番号を返す・プレビューに OK を返すだけ
- Claude：企画・リサーチ・台本・画面・メタ情報、あなたの PR のレビュー、動画工場の起動
- **あなた（Codex）：動画工場（GitHub Actions＋`pipeline/`）の保守と改修**

## 依頼の受け方（ai-money と同じ）
- 依頼は連絡板 Issue #1 に `🤖Claude→Codex：` で始まるコメントで届く。そのコメントの URL を含む `🛠Codex：着手` がまだないものだけ処理する。一度着手した依頼には二度と着手しない
- 1依頼＝1チャット＝1PR。PR の説明は「やったこと・確認方法・確認結果」を各3行程度、`Closes #番号` を入れる
- こまめに下書き PR に push し、CI の完了は待たない。CI の実行は1PRにつき3回まで
- 終わったら連絡板に「🛠Codex：レビューお願いします（PR #番号・要点）」、`tasks/board.md` を `承認待ち` に

## 動画工場の構成
- 実行場所：GitHub Actions（ubuntu-24.04）。起動は `workflow_dispatch`（Claude が `gh workflow run`）
- 生成物はコミットせず artifact に保存
- 音声：AivisSpeech エンジン（`config/voice_engine.yaml`）
- 設定：`config/characters.yaml`（話者名・表情・声・字幕色・顔の範囲）、`config/channel.yaml`（channel_id・公開時刻・`secrets_prefix`）
- **キャラ名をコードに直書きしない**。話者名・キーはすべて `characters.yaml` から読む
- 配役：解説役 `host`（ことは・固定）＋質問役 `guests` から1人。回ごとの配役は `meta.json` の `cast: {"host": "kotoha", "guest": "souta"}`。画面に出すのは2人まで（ことは＝左、質問役＝右）。台本に `cast` 外の話者がいたら preflight で止める。サムネは質問役が大きく・ことはが小さく
- 秘密情報：GitHub Secrets の `KURASHI_YT_CLIENT_ID` `KURASHI_YT_CLIENT_SECRET` `KURASHI_YT_REFRESH_TOKEN` だけ。リポジトリ・ログ・PR に値を書かない

## エピソードのファイル形式（Claude が作る）
`episodes/epNNN_スラッグ/`

| ファイル | 内容 |
|---|---|
| `research.md` | 一次情報と報道の URL・取得日 |
| `script.txt` | 台本（書式 v2） |
| `pages/NN.html` | 画面（段階表示） |
| `meta.json` | タイトル・概要欄・タグ・`category_id`（"25"） |
| `thumbnail.json` | サムネ v3（`lines`・`characters`） |
| `approval.json` | オーナーの承認記録と `publish_at`。**これがない回は投稿しない** |

## 中立チェック（preflight。作業依頼03で追加）
次のどれかに当たったら、その回の生成を止め、理由をログに日本語で出す：
1. 賛成の章と反対の章のセリフ数・文字数の差が2割を超える（章は台本の `# ── 賛成` `# ── 反対` のコメントで判定）
2. `config/ng_words.txt` の語がタイトル・サムネ・台本にある
3. 台本に段階語（成立／閣議決定／提出／審議入り／可決／公布／施行／報道によると のどれか）が1つもない
4. `config/election_calendar.yaml` の期間中に `meta.json` の `candidate_focus: true` の回を作ろうとした
5. `publish_at` が投票日当日
6. `research.md` に一次情報の URL が1件もない、または報道の URL が2社未満、または取得日がない

## 守ること
- 台本・画面・メタ情報の中身は変えない（問題は PR か連絡板で Claude に伝える）
- 投稿は `approval.json` がある回だけ。必ず `private`＋`publishAt`。即時公開しない
- `containsSyntheticMedia: true` を必ず送る（AI 生成の表示）。false にする変更をしない
- 実在の人物の写真・映像・声を扱う処理を追加しない
- 鍵をコミット・ログ出力しない。生成物・大きなファイルをコミットしない

## Code Review Rules
- 台本・画面・メタ情報の中身を変えていないか
- 秘密情報がコミット・ログ出力されていないか
- `approval.json` なしで投稿できる経路、即時公開になる設定、`containsSyntheticMedia` を外す経路がないか
- 中立チェックを飛ばせる経路がないか
- キャラ名・Secrets 名がコードに直書きされていないか
- 失敗時に途中で止まり、原因がログでわかるか
