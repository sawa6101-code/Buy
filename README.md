# 特別販売アイテム検索

社員特別販売リストを、JANコード・商品名・カメラ読み取りで検索できるWebアプリ。
GitHub Pages で公開する（Settings → Pages → Branch: main / (root)）。

## 構成

- `index.html` … アプリ本体（検索・カテゴリ/値引率フィルタ・カメラでJAN読み取り・パスワードゲート）
- `items.json` … 商品データ（企画ごとに差し替え）
- `images.json` … 商品画像データ（企画ごとに差し替え）
- `tools/` … PDFからデータを生成するスクリプト

企画が終わったら `items.json` と `images.json` だけを削除し、
`index.html` と `tools/` は次回企画のために残す。

## 次回企画での再構築手順

1. JANリストPDFから `items.json` を作る。形式は商品オブジェクトの配列：
   `{"no":1,"major":"ヘルスケア","dept":"ＯＴＣ医薬品","cat":"ドリンク","jan":"4900000000000","name":"商品名","spec":"各種","discount":"30%"}`
2. 画像リストPDFから画像を抽出する（要 PyMuPDF）：
   `python3 tools/extract_rows.py <画像リスト.pdf> <作業ディレクトリ>`
3. 商品と画像を照合して `images.json` を作る：
   `python3 tools/build_images.py items.json <作業ディレクトリ> images.json`
4. `items.json` と `images.json` をこのリポジトリにアップロードする。
5. `index.html` のタイトル・見出しの年月（例：2026年12月度）を新しい企画に合わせて直す。
   パスワードを変える場合は `PW_HASH`（SHA-256ハッシュ）を差し替える。

## 注意

- パスワードゲートは入口の簡易ロックであり、データファイル自体の公開範囲は変わらない。
- 画像はシリーズ単位の代表写真のため、同一シリーズの別規格でも同じ画像が表示されることがある。
