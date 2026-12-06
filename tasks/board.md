# タスクボード

状態：未着手 / 作業中 / 完了 / 差し戻し / 承認待ち

| ID | 作業 | 担当 | 状態 | 次 | メモ |
|---|---|---|---|---|---|
| K001 | YouTube チャンネル作成 | 人 | 完了 | | 2026-12-05。@houan-3gyou／UCuqt-jJR6nKBdmksn4oBpPA（Analysis teniss のブランドアカウント）。アイコン・バナー・透かし・説明は assets/channel/ |
| K002 | GitHub リポジトリ作成・Claude の許可 | 人 | 完了 | Claude | 2026-12-05。Public |
| K003 | 下書き一式と動画工場（ai-money から流用）を入れる | Claude | 完了 | Codex | 2026-12-05 最初のコミット。CI は作業依頼01が終わるまで失敗する見込み（キャラ名が直書きのため） |
| K004 | 連絡板の Issue を作る | Claude | 完了 | 人 | Issue #1。作業依頼01・02・04を投稿済み（03は01の後）。 Codex が読みに来る仕組み（予定済みタスク）はオーナーが Codex アプリで設定 |
| K005 | 作業依頼01：キャラの設定化と配役 | Codex | 承認待ち | Claude | docs/作業依頼/01。PR #2。2026-12-06 修正済み（回ごとの録画用 characters.json）。board.md の衝突で CI が動かなかったため Claude が main を取り込み、CI 待ち |
| K006 | 作業依頼02：Secrets 名の設定化 | Codex | 承認待ち | Claude | docs/作業依頼/02。PR #3。2026-12-06 レビュー済み・中身 OK。CI 失敗は main のキャラ名直書きが原因 → PR #2 マージ後に追従して再実行→マージ→upload_check |
| K007 | 作業依頼03：中立チェック | Codex | 未着手 | Claude | docs/作業依頼/03（01の後） |
| K008 | 作業依頼04：画面部品 | Codex | 差し戻し | Claude | docs/作業依頼/04。PR #4。2026-12-06 レビュー：テンプレート OK。サンプルの show 外し・ファイル名 NN.html・出典を「サンプル（架空）」に、PR #2 マージ後に台本へ組み込み静止画確認 |
| K009 | 立ち絵：4人の基本画像 | 人 | 完了 | Claude | 2026-12-05。透過済み assets/characters/*/transparent/ |
| K010 | 立ち絵：口開き・まばたき・主な表情 | 人 | 未着手 | Claude | docs/Gemini指示_キャラクター.md の優先順位どおり |
| K011 | 声の聞き比べ（stage=voice_samples） | Claude | 未着手 | 人 | 01の後。候補は docs/利用規約メモ.md |
| K012 | YouTube の鍵（OAuth）を新しい Google Cloud プロジェクトで作り Secrets に登録 | 人 | 完了 | Claude | 名前は KURASHI_YT_CLIENT_ID / KURASHI_YT_CLIENT_SECRET / KURASHI_YT_REFRESH_TOKEN。手順 docs/YouTube_API準備.md | 2026-12-05 オーナーが登録（Analysis teniss の Google Cloud「My First Project」、OAuth アプリ kurashi-kokkai・本番環境。Playground で「法案、3行で頼む。」@houan-3gyou を確認済み）。接続確認（upload_check）は作業依頼02のマージ後
| K013 | 試作1本（題材選び→制作→プレビュー） | Claude | 未着手 | 人 | 01〜04の後 |
| K015 | Claude の毎時の巡回（スケジュールタスク） | Claude | 完了 | | 2026-12-05 作成。毎時53分。手順 docs/自動連携_Claude巡回手順.md |
| K016 | Codex アプリのオートメーション（毎時・#1 を読む） | 人 | 完了 | Codex | 指示文は 2026-12-05 のチャットで渡した。2026-12-06 Codex が #1 で着手・PR 提出を始めたので動作を確認 |
| K014 | Aivis Project への問い合わせ（任意） | 人 | 未着手 | | 中立のニュース解説で ACML モデルを使ってよいか |
