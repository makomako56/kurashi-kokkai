# タスクボード

状態：未着手 / 作業中 / 完了 / 差し戻し / 承認待ち

| ID | 作業 | 担当 | 状態 | 次 | メモ |
|---|---|---|---|---|---|
| K001 | YouTube チャンネル作成 | 人 | 完了 | | 2026-12-05。@houan-3gyou／UCuqt-jJR6nKBdmksn4oBpPA（Analysis teniss のブランドアカウント）。アイコン・バナー・透かし・説明は assets/channel/ |
| K002 | GitHub リポジトリ作成・Claude の許可 | 人 | 完了 | Claude | 2026-12-05。Public |
| K003 | 下書き一式と動画工場（ai-money から流用）を入れる | Claude | 完了 | Codex | 2026-12-05 最初のコミット。CI は作業依頼01が終わるまで失敗する見込み（キャラ名が直書きのため） |
| K004 | 連絡板の Issue を作る | Claude | 完了 | 人 | Issue #1。作業依頼01・02・04を投稿済み（03は01の後）。 Codex が読みに来る仕組み（予定済みタスク）はオーナーが Codex アプリで設定 |
| K005 | 作業依頼01：キャラの設定化と配役 | Codex | 完了 | | docs/作業依頼/01。PR #2 を 2026-12-06 マージ。3配役（そうた・けいた・千代）とも stage=all 成功、静止画でことは左・質問役右を確認 |
| K006 | 作業依頼02：Secrets 名の設定化 | Codex | 完了 | | docs/作業依頼/02。PR #3 を 2026-12-06 マージ。stage=upload_check 成功（YouTube 接続 OK） |
| K007 | 作業依頼03：中立チェック | Codex | 完了 | | docs/作業依頼/03。PR #5 を 2026-12-07 マージ。報道0件は通す／1社だけは止める、research.md は `## ` 見出しで区切る。CI（voice・all・aivis-samples）成功 |
| K008 | 作業依頼04：画面部品 | Codex | 完了 | | docs/作業依頼/04。PR #4 を 2026-12-06 マージ。stage=video run 47643179105 成功、静止画7枚ではみ出しなし（02 の強調行の白い四角はアニメ途中の撮影） |
| K009 | 立ち絵：4人の基本画像 | 人 | 完了 | Claude | 2026-12-05。透過済み assets/characters/*/transparent/ |
| K010 | 立ち絵：口開き・まばたき・主な表情 | 人 | 未着手 | Claude | docs/Gemini指示_キャラクター.md の優先順位どおり |
| K011 | 声の聞き比べ（stage=voice_samples） | 人 | 完了 | Codex | docs/作業依頼/05。PR #6 を 2026-12-07 マージ。2026-12-07 オーナーが決定：ことは＝花音、そうた＝にせ、けいた＝fumifumi。千代さんは未定（morioki はイメージと違う） |
| K017 | 作業依頼06：決まった声を characters.yaml に反映 | Codex | 完了 | | docs/作業依頼/06。PR #7 を 2026-12-07 マージ。ことは＝花音（ノーマル）、そうた＝にせ（ノーマル）、けいた＝fumifumi（ノーマル）。stage=voice 2件成功、timeline.json で声を確認。千代さんは未設定のまま |
| K018 | 千代さんの声 | 人 | 完了 | Codex | 2026-12-07 オーナー決定：morioki を「ゆっくり＋低く」加工した声（VOICEPEAK 等の他ソフトは使わない）。反映は作業依頼07 |
| K019 | 作業依頼07：千代さんの声（post_filter） | Codex | 完了 | | docs/作業依頼/07。PR #8 を 2026-12-07 マージ。千代さん＝morioki（ノーマル）＋生成後の加工（約3半音低く・0.88倍速・6.5kHz 以上カット）。stage=voice run 47874759476 成功、review-outputs/ep000_sample_chiyo で加工済み（高音域が小さい）を確認。ほかのキャラの音は変化なし |
| K020 | 作業依頼08：キャラなしのサムネの型（v4・C案） | Codex | 差し戻し | Claude | docs/作業依頼/08。2026-12-08 オーナーが C案を選択。PR #9（CI・stage=thumbnail run 48026117604 成功）を 2026-12-08 レビュー：仕組みは OK、ただし「1%」が幅上限 450px で縮み見本より小さい・from の % も小さくなっている → 直しを依頼。PR 本文の Closes #1 は外した。2026-12-10 Codex が直し（run 48430829677）→ 新テストが「1%」と丸の重なり判定で失敗（見本でも要素の四角は重なるが文字は触れていない）→ `.to`×`.mark` だけ文字の実際の形で比べるよう再修正を依頼 |
| K021 | 作業依頼09：読み上げ用の置き換え（年＝ねん・国＝くに・かっこ内を読まない・〜＝から） | Codex | 未着手 | Claude | docs/作業依頼/09。マージ後 ep001 を作り直してプレビューを出し直す。2026-12-09 11:55 時点で Codex の着手なし（12/8 18時ごろから動きなし）→ #1 でオーナーに Mac の Codex アプリの確認をお願い。 12/10 08時 Codex 再開（PR #9 の直しの後に着手予定）。19:05 オーナー決定：直しを待ってから予約（今の版では予約しない） |
| K012 | YouTube の鍵（OAuth）を新しい Google Cloud プロジェクトで作り Secrets に登録 | 人 | 完了 | Claude | 名前は KURASHI_YT_CLIENT_ID / KURASHI_YT_CLIENT_SECRET / KURASHI_YT_REFRESH_TOKEN。手順 docs/YouTube_API準備.md | 2026-12-05 オーナーが登録（Analysis teniss の Google Cloud「My First Project」、OAuth アプリ kurashi-kokkai・本番環境。Playground で「法案、3行で頼む。」@houan-3gyou を確認済み）。接続確認（upload_check）は作業依頼02のマージ後
| K013 | 試作1本（題材選び→制作→プレビュー） | Claude | 作業中 | Claude | 2026-12-07 題材1：食料品の消費税を1%に下げる法案（けいた＝こむぎの代用）。episodes/ep001_food_tax。stage=all（do_upload=false）run 47830553650 成功、6分16秒・90セリフ。review-outputs/ep001_food_tax。2026-12-08 オーナー「OK・公開予約して」（読み方4点は作業依頼09で直す）。09・PR #9 マージ後に作り直し→確認→参議院の段階を再確認→翌日19:00で予約。残り：年収300/500/1500万円ちょうどの数字（e-Stat 年間収入階級別）、参院の採決日の再確認 |
| K015 | Claude の毎時の巡回（スケジュールタスク） | Claude | 完了 | | 2026-12-05 作成。毎時53分。手順 docs/自動連携_Claude巡回手順.md |
| K016 | Codex アプリのオートメーション（毎時・#1 を読む） | 人 | 完了 | Codex | 指示文は 2026-12-05 のチャットで渡した。2026-12-06 Codex が #1 で着手・PR 提出を始めたので動作を確認 |
| K014 | Aivis Project への問い合わせ（任意） | 人 | 未着手 | | 中立のニュース解説で ACML モデルを使ってよいか |
