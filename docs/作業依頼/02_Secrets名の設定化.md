# 作業依頼02：Secrets 名の設定化

## 背景
このチャンネルの YouTube の鍵は、取り違え防止のため `KURASHI_YT_CLIENT_ID` `KURASHI_YT_CLIENT_SECRET` `KURASHI_YT_REFRESH_TOKEN` の名前で登録する。

## 読むファイル
`.github/workflows/factory.yml` `pipeline/upload.py` `config/channel.yaml` `pipeline/tests/test_upload.py`

## やること
1. `factory.yml` の upload・upload_check のジョブで、上の3つの Secrets を読み、プログラムに渡す（ワークフローの中で名前を固定してよい）
2. `upload.py` は渡された値だけを使う。値をログ・エラーメッセージに出さない
3. `config/channel.yaml` の `channel_id` と、認証したチャンネルが一致しなければ止める（ai-money と同じ）
4. `containsSyntheticMedia: true`・`private`＋`publishAt`・approval.json 必須は変えない

## 完了条件
- テストが通る（Secrets がないとき、名前だけを示して止まる）
- オーナーが Secrets を登録したあと、`stage=upload_check` が新チャンネルで成功する（これは Claude が確認）
