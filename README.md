# 税金の研究、読めますか

科研費で書かれた論文の多くは、お金を払わないと読めない。大学・分野・出版社ごとに「誰でも無料で読める割合」を調べました。

公開ページ：https://arai-sarai-data.github.io/zeikin-kenkyu/

## 仕組み

- `fetch.py` が公式の公開データを取得・検証・集計し、`docs/data/` に JSON を書き出します。
- GitHub Actions（`.github/workflows/update.yml`）が毎月2日に自動で実行し、GitHub Pages に公開します。
- 元データの形式が想定と違うときは **数字を推測で埋めずに停止** します（前回の正しいデータが表示され続けます）。停止した理由は Actions のログに `データ検証で停止しました` として出ます。

## 最初の設定（1回だけ）

1. このフォルダの中身を `arai-sarai-data/zeikin-kenkyu` リポジトリ（Public）に置く。
2. Settings → Pages → Build and deployment の Source を **GitHub Actions** にする。
3. Settings → Actions → General → Workflow permissions を **Read and write permissions** にする。
3-1. Settings → Secrets and variables → Actions に `OPENALEX_KEY` を登録：OpenAlex の API キー（任意。https://openalex.org/settings/api で取得。なくても動きます）
4. Actions タブ → `update` → **Run workflow** で初回のデータ取得を実行する。

## 出典

- 日本学術振興会（科研費など）の助成を受けた論文が、一般の人も無料で読める状態になっているかを、論文の公開データベースOpenAlexで調べたものです

各データの利用条件に従い、出典を明記して加工・公開しています（`docs/about.html`）。
