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
| K020 | 作業依頼08：キャラなしのサムネの型（v4・C案） | Codex | 完了 | | docs/作業依頼/08。PR #9 を 2026-12-19 23:55 JST マージ。数字列は x≦1060、ep001 は from 260px・to 430px。`.to`×`.mark` は実際の文字形で重なり判定、`100%` の回帰テストあり。CI run 50495790766 成功。ep001 の v4 サムネを stage=thumbnail（run 50501583855）で作成、review-outputs/ep001_food_tax/thumbnail/thumbnail.png（1280×720）。ep001 のサムネはオーナーが YouTube Studio で手動設定する際にこれを使える |
| K021 | 作業依頼09：読み上げ用の置き換え（年＝ねん・国＝くに・かっこ内を読まない・〜＝から） | Codex | 完了 | | docs/作業依頼/09。PR #10 を 2026-12-19 22:55 JST マージ。config/speech_rules.csv の5ルールを音声エンジンへ送る文だけに適用（字幕は元のまま）、置き換え後に空なら行番号つきで停止。今年・去年・来年・昨年は「年」ルールから除外。CI：voice・all 成功、aivis-samples は音声エンジンの起動待ちで失敗（変更と無関係）。ep001 は 12/17 の決定どおり旧版で予約済みのため作り直さない。次の回から適用 |
| K012 | YouTube の鍵（OAuth）を新しい Google Cloud プロジェクトで作り Secrets に登録 | 人 | 完了 | Claude | 名前は KURASHI_YT_CLIENT_ID / KURASHI_YT_CLIENT_SECRET / KURASHI_YT_REFRESH_TOKEN。手順 docs/YouTube_API準備.md | 2026-12-05 オーナーが登録（Analysis teniss の Google Cloud「My First Project」、OAuth アプリ kurashi-kokkai・本番環境。Playground で「法案、3行で頼む。」@houan-3gyou を確認済み）。接続確認（upload_check）は作業依頼02のマージ後
| K013 | 試作1本（題材選び→制作→プレビュー） | Claude | 作業中 | 人 | episodes/ep001_food_tax。2026-12-19 成立版をオーナーが OK → stage=upload（run 50441720237）で**動画は 2026-12-20 19:00 の予約でアップロード済み、サムネの設定で HTTP 403**。動画 ID は保存されず（2回目 run 50441838060 は二重投稿防止で停止＝動画はある）。オーナーに YouTube Studio で予約の確認とサムネの手動設定・電話番号の確認をお願い中。立て直しの仕組みは作業依頼10。12/20 18:00 JST：PR #11 マージで stage=thumbnail_set が使えるようになったので、オーナーに動画 ID か手動設定をお願い中。12/21 21:35 JST オーナーが #1 で「①をユーチューブスタジオで設定して公開予約して」→ Claude は YouTube Studio を操作できないため、オーナー自身で済んだのか確認中（動画 ID があれば thumbnail_set で付けられる） |
| K022 | 毎日放送：毎朝 7:23 の題材提案（定時タスク）と、毎時の巡回での制作・予約 | Claude | 完了 | 人 | 2026-12-19 オーナー決定。**2026-12-23 20:56 JST 作成**（オーナーがチャットで「定時タスクを作って」）。毎朝 7:23 JST、最初は 12/24。#1 に3案→オーナーが番号→毎時の巡回が制作・プレビュー→OK で翌日19:00予約 |
| K023 | Codex の止まりの再発防止 | Claude | 完了 | 人 | docs/Codexが止まったとき.md。12/10 08:29〜12/19 12:20 ごろ停止（Mac の Codex アプリ）。毎時の巡回が6時間止まりで通知。Mac の設定はオーナー |
| K024 | 作業依頼10：投稿の失敗からの立て直し（サムネだけ付け直す） | Codex | 完了 | Claude | docs/作業依頼/10。PR #11 を 2026-12-20 18:00 JST マージ（テスト20件・CI run 50601564010 成功）。動画 ID をサムネ設定前に upload_result.json（thumbnail: pending/failed/success）に保存し artifact に残す。`stage=thumbnail_set`（episode・source_run_id・video_id、approval 不要・動画は上げない）を追加。YouTube のエラーは reason だけ、サムネの 403 には電話番号の確認の案内。ep001 に使うには動画 ID（オーナーが Studio で確認）と source_run_id=50501583855（v4 サムネ） |
| K015 | Claude の毎時の巡回（スケジュールタスク） | Claude | 完了 | | 2026-12-05 作成。毎時53分。手順 docs/自動連携_Claude巡回手順.md |
| K016 | Codex アプリのオートメーション（毎時・#1 を読む） | 人 | 完了 | Codex | 指示文は 2026-12-05 のチャットで渡した。2026-12-06 Codex が #1 で着手・PR 提出を始めたので動作を確認 |
| K014 | Aivis Project への問い合わせ（任意） | 人 | 未着手 | | 中立のニュース解説で ACML モデルを使ってよいか |
| K025 | 題材提案 2026-12-24：オーナーの返事待ち | Claude | 承認待ち | 人 | 12/25 19:00 公開分。#1 https://github.com/makomako56/kurashi-kokkai/issues/1#issuecomment-8011386211 ★1 防衛特別所得税（1月から）／2 衆院定数31減法の成立／3 ベビーシッター・家事支援税制（与党大綱）。国会は 12/23 閉会 |
| K026 | 題材提案 2026-12-25：オーナーの返事待ち | Claude | 承認待ち | 人 | 12/26 19:00 公開分。#1 https://github.com/makomako56/kurashi-kokkai/issues/1#issuecomment-8048152228 ★1 介護の2割負担の対象拡大（2027年8月から）／2 2027年度予算案151.7兆円（12/25閣議決定予定）／3 こどもNISA（1月から）。国会は閉会中。12/24 の提案（K025）は返事なし・未制作 |
| K027 | 題材提案 2026-12-26：オーナーの返事待ち | Claude | 承認待ち | 人 | 12/27 19:00 公開分。#1 https://github.com/makomako56/kurashi-kokkai/issues/1#issuecomment-8077999920 ★1 こども性暴力防止法の施行（12/25、DBSシステムは2028年度に延期）／2 iDeCo の掛金上限の引き上げ（1月の引き落としから）／3 2027年度予算案151.7兆円の閣議決定（続報）。国会は閉会中。12/24・12/25 の提案（K025・K026）は返事なし・未制作 |
| K028 | 題材提案 2026-12-27：オーナーの返事待ち | Claude | 承認待ち | 人 | 12/28 19:00 公開分。#1 https://github.com/makomako56/kurashi-kokkai/issues/1#issuecomment-8104987398 ★1 就業者負担軽減支援金（2027年度は最大2.7万円で調整・続報）／2 マイナポータル電子申請システムへの不正アクセス（約30万人分）／3 住宅資金贈与の非課税3年延長（政府の案）・結婚子育て資金の一括贈与は3/31で終了へ。国会は閉会中。12/24〜12/26 の提案（K025〜K027）は返事なし・未制作。※提案タスクのボード記入がなかったため 08:00 の巡回で追記 |
