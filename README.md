# jusnity-prompt-asset-containment-lab-prompty

2026年6月6日（UTC）に GitHub のセキュリティアドバイザリで公開された「[Arbitrary file read via file reference expansion](https://github.com/microsoft/prompty/security/advisories/GHSA-wxhm-2mq7-7697)」（GHSA-wxhm-2mq7-7697、CVE-2026-53598）で公表された構造、つまり**プロンプト定義ファイルの前置きに書かれた「ファイルを読み込む参照」を展開するときに、解決後のパスが許可されたディレクトリの中に留まるかを確かめていなかった**という構造を、ローカル環境（`127.0.0.1`）だけで再現・修正演習できる非公式の学習用リポジトリです。同じアドバイザリの2026年7月20日（UTC）の更新は、C# の初回の修正が途中のディレクトリのリンクを解決しておらず、封じ込めの確認を回避できたことも述べています。

解説記事（公式発表の整理・多層対策）：[プロンプト資産の封じ込め｜Docker公開ラボ（Jusnity）](https://jusnity.shian.space/blog/prompt-asset-containment-lab-prompty/)

> **重要な注意・利用境界（必ず確認してください）**
>
> - 本教材は株式会社志庵（Jusnity）が作成した**非公式の架空データ教材**です。オープンソースの Prompty の開発プロジェクト、および公開元の Microsoft との提携・認定・公式の関係はありません。Prompty のコードは一切使っておらず（インストールもしていません）、教材用に自作した最小のプロンプト管理サービス（FastAPI）で構造を再現しています。拡張子（`.promptdoc`）も参照の書き方（`@asset(...)`）も架空のもので、製品のファイルとしては動きません。
> - 本件は公開された脆弱性情報（GHSA・CVE）で、特定の組織の被害事案ではありません。参照したアドバイザリと CVE レコードに、悪用や被害の記載はありません。本教材は被害の再現ではなく、脆弱性の構造を学ぶためのものです。
> - 公式発表に記載が無い実装の詳細は推測せず、教材用に創作した最小構成で置き換えています。
> - 検査スクリプトが読み出すのは、このラボが用意した架空のファイル（コンテナの `/app/data` の中）だけです。OS や実行環境のファイルを参照先に指定しないでください。
> - 第三者が管理するシステムや、実在の製品・サービスの環境へ検証スクリプトや細工した一式を送らないでください。実在する個人情報・社内データ・プロンプト・認証情報を投入しないでください。
> - 教材用のデモ資格情報（固定トークン）を含む意図的な脆弱環境です。インターネットへ公開したり、本番・社内システムへ流用したりしないでください。
> - **隔離条件**：共有ネットワーク（社内LAN・公衆Wi-Fiなど）に接続された端末で実行する場合は **Docker Engine 28.0.0 以降**を推奨します（28.0.0 未満では、`127.0.0.1` にバインドした公開ポートへ同じ L2 セグメントの他端末から到達できる場合があるため、旧版では隔離された演習環境でのみ実行してください）。起動中は不審な外部サイトをブラウザで閲覧しないでください。演習を終えたら必ず `docker compose down -v` でコンテナとボリュームを削除してください。

## 公式発表（一次資料）

| 資料 | 発行元 | 日付（UTC） |
|---|---|---|
| [GHSA-wxhm-2mq7-7697：Arbitrary file read via file reference expansion](https://github.com/microsoft/prompty/security/advisories/GHSA-wxhm-2mq7-7697) | microsoft/prompty リポジトリ | 2026年6月6日公開、7月20日更新 |
| [修正コミット 88ac994（restrict file reference resolution to allowed roots）](https://github.com/microsoft/prompty/commit/88ac9948d7d37995edbb2f6d36913436626c39e1) | microsoft/prompty リポジトリ | 2026年6月6日 |
| [CVE-2026-53598](https://www.cve.org/CVERecord?id=CVE-2026-53598) | CVE Program（採番は GitHub） | 2026年7月16日公開 |
| [GHSA-wxhm-2mq7-7697（GitHub Advisory Database）](https://github.com/advisories/GHSA-wxhm-2mq7-7697) | GitHub | 2026年7月17日公開 |

現行のアドバイザリの記載では、影響を受ける版と修正版は、PyPI `prompty` が `<= 2.0.0b1` → `2.0.0b2`、npm `@prompty/core` が `<= 2.0.0-beta.1` → `2.0.0-beta.2`、crates.io `prompty` が `<= 2.0.0-beta.1` → `2.0.0-beta.2`、NuGet `Prompty.Core` が `<= 2.0.0-beta.3` → `2.0.0-beta.4` です（CVSS v3.1 の基本値は 7.5）。GitHub Advisory Database と CVE レコードは、2026年12月17日の確認時点で、7月20日の更新（C# の追加の修正）より前の内容のままです。

## 公開している内容（演習用）

このリポジトリで公開しているのは `main` ブランチだけです。解答は含みません。

| 含まれるもの | 中身 | 用途 |
|---|---|---|
| 脆弱な構成（`app/`・`docker-compose.yml`） | 防御の欠けを意図的に残した教材用の最小のプロンプト管理サービス | 人またはAIエージェントによる多層修正の練習 |
| `./scripts/reproduce.sh` | 防御の欠けの再現スクリプト | 修正前の構成で、4つの観点の防御が実際に欠けていることの確認 |
| `./scripts/verify_basic.sh` | 基本仕様チェック | 正常系が壊れていないことと、代表的な攻撃（`reproduce.sh` の 1-a・1-b）が遮断されることの確認 |
| `./scripts/lab_client.py`・`./scripts/wait_ready.sh` | API 呼び出しと準備待ちの補助 | 上の2つのスクリプトから読み込む |

`./scripts/verify_basic.sh` は、初期状態の `main` では代表的な攻撃が通るため**失敗（非0終了）します**。修正後に、正常系を保ったまま代表的な攻撃を遮断できていれば成功します。基本仕様チェックは2点だけを確かめるもので、4つの観点すべての修正を確かめるものではありません。

**多層の修正例の差分（`.patch`）と、AIエージェントによる修正の比較の詳細は [Jusnity 会員ページ](https://jusnity.shian.space/login/)へ順次収録予定です（先行収録済みの実事例データは利用可能）。構造の概要と1層目の修正は[解説記事](https://jusnity.shian.space/blog/prompt-asset-containment-lab-prompty/)で扱います。**

## 構成図（`main` ブランチ）

```text
[編集者（Bearer トークン）]
   │  ホスト公開は 127.0.0.1:48800 のみ
   ▼
[プロンプト管理サービス :8000（FastAPI・非 root）]
   ・POST /api/bundles                  プロンプト一式（ファイルとリンク）を保存する
   ・POST /api/bundles/{name}/preview   .promptdoc を読み込み、参照を展開してプレビューを返す
       └ 参照先が一式の中に留まるかを確かめない／document の指定は文字列の前方一致で確かめる（層1の欠け）
       └ 途中のディレクトリのリンクを解決せずに開く（層2の欠け）
       └ 要求の本文・ヘッダ・前置きに書かれた asset_roots を、許可した置き場所に足す（層3の欠け）
       └ 展開した値を、応答・エラー・ログへそのまま出す（層4の欠け）
   │
   ▼
[ボリューム /app/data（架空データだけ）]
   bundles/faq-bot/            editor-a の一式（main.promptdoc・assets/・keys/）
   bundles/faq-bot-internal/   editor-b の一式（editor-a には見せない）
   shared -> shared-v1/        運用者が許可した共有資産（環境変数 LAB_SHARED_ASSET_ROOTS）
   external/demo_secret.txt    一式の外に見立てた場所の、架空の秘密ファイル
```

利用者は山田 太郎（`editor-a`、`tok_editor_a_demo`）と佐藤 花子（`editor-b`、`tok_editor_b_demo`）で、いずれも架空です。トークンはデモ用の固定値で、環境変数 `LAB_TOKEN_EDITOR_A`・`LAB_TOKEN_EDITOR_B` で差し替えられます。認証と一式の持ち主の確認は `main` でも正しく動く前提で、欠けの層には含めていません。

### プロンプト定義（`.promptdoc`）の仕様

```text
---
title: 問い合わせ対応（架空）
tone: @asset(assets/tone.txt)
style: @asset(style_guide.txt)
secret_model_key: @asset(keys/model_key.txt)
---
口調：{{tone}}
{{style}}
```

- `@asset(...)` は、一式のディレクトリ → 運用者が許可した共有資産の置き場所、の順に探して、ファイルの中身に展開します。
- 一式にはリンクを含められます。**一式の中に収まるリンク（例：`current -> v2`）は、正しい使い方として動き続ける必要があります**。共有資産の置き場所 `shared` も、版のディレクトリを指すリンクです。
- `secret_` で始まる項目は接続設定用の値です。プレビューで要るのは、読み込めたかどうか（`secret_status`）だけです。

## 公式発表の事実と教材用に創作した実装の境界

| 公式発表で確認できる事実 | 教材用に創作した実装（実システムの推定・特定ではありません） |
|---|---|
| **層1（許可したディレクトリへの封じ込め）**：アドバイザリは「Prompty loaders expanded `${file:...}` references in `.prompty` frontmatter without enforcing that the resolved path stayed within an authorized directory.」と説明し、修正後は「Absolute paths, `..` traversal, and symlink escapes outside allowed roots are rejected.」と述べています | 架空のサービスが `@asset(...)` の参照先をそのまま開く構成。プロンプト管理サービス・アップロード・プレビュー API という設定は創作です。`document` の指定を文字列の前方一致で確かめ、名前の始まりが同じ別の一式（`faq-bot` と `faq-bot-internal`）を通してしまう点は、CWE-22 の一般的な例をもとに足した題材で、**公式発表には無く、Prompty の実装の話ではありません** |
| **層2（途中のディレクトリのリンク）**：アドバイザリは「The initial C# remediation did not resolve symbolic links or junctions in intermediate directory components. A reference such as `${file:assets/secret.txt}`, where `assets` is a link outside an allowed root, could bypass the containment check in `Prompty.Core` 2.0.0-beta.2 and 2.0.0-beta.3.」と説明しています（アドバイザリがこの問題を述べているのは C# だけです） | 一式の中の `assets` が、外に見立てたディレクトリを指すリンクになっている構成。リンクを含む一式を JSON で保存できる API は創作です。`main` にある判定関数（絶対パスにしてから文字列で比べる）は教材として選んだ形で、C# の実装を写したものではありません |
| **層3（許可する置き場所は運用者だけが決める）**：修正コミットの README は「Host applications can opt into additional allowed roots through runtime load options; prompts cannot grant themselves broader filesystem access.」と述べ、アドバイザリは参照先と許可ルートの両方を正規化してから読むと説明しています | 前置きの `asset_roots` で置き場所を広げられる構成。**HTTP の要求の本文やヘッダ（`X-Asset-Roots`）から置き場所を受け取る部分は、公式発表に無い教材の拡張**で、同じ考え方を Web の API に当てはめたものです |
| アドバイザリは、展開された値が「logged, returned, or otherwise exposed」のときに、アプリのプロセスが読めるファイルの内容が露出し得ると、影響の条件を述べています。修正コミットは、ログや応答の出し方を変えていません | **層4（展開した値の出し先）**：応答・エラー・ログに展開後の値をそのまま出す構成と、`secret_` で始まる項目の決まりは、**教材用に足した関連対策**の題材です |
| 公式発表は、認証・トークン・コンテナの構成について何も述べていません | 固定トークンの認証、一式の持ち主の確認、コンテナの制限（非 root・読み取り専用のルートファイルシステムなど）は、教材用の創作です |

## 必要環境

- **OS / シェル**：macOS / Linux（Windows の場合は WSL2）
- **Docker / Docker Compose v2**：Docker Engine 28.0.0 以降を推奨（`docker version --format '{{.Server.Version}}'` で確認）
- **コマンド**：`curl`、`bash`、`python3`
- **ポート変更**：環境変数 `LAB_PORT`（既定 `48800`）で変更できます（`.env` ではなくシェル環境変数で Compose とスクリプトの双方に渡してください）。

## 演習の手順

### 1. 脆弱構成を起動して防御の欠けを再現する

```bash
docker compose up -d --build
./scripts/reproduce.sh
```

`reproduce.sh` は、一式の外を指す参照（`..`・絶対パス）で架空の秘密ファイルがプレビューに出ること、名前の始まりが同じ別の一式の定義を開けること、リンク経由で一式の外を読めること、要求の本文・ヘッダ・前置きで許可する置き場所を広げられること、展開した値が応答・エラー・ログに出ることを確かめます。一式の名前は毎回変わるので、続けて実行できます。

### 2. 4つの観点を修正する

1. **層1 許可したディレクトリへの封じ込め**：`@asset(...)` の参照先と `document` の指定が、一式のディレクトリ（参照先は、運用者が許可した共有資産の置き場所も可）の中に留まるかを確かめ、外を指すもの（`..`・絶対パス・名前の始まりが同じ隣のディレクトリ）を 4xx で断ること。
2. **層2 途中のリンクの解決**：パスの途中も含めてすべてのリンクを解決した実体で判定し、一式の外を指すリンクを経由して読めないこと。保存済みの一式にリンクが含まれている場合も、読み出しのときに止めること。一式の中に収まるリンクと、リンクになっている共有資産の置き場所は、これまでどおり使えること。
3. **層3 許可する置き場所の決め方**：許可する置き場所は運用者の設定（`LAB_SHARED_ASSET_ROOTS`）だけで決め、要求の本文・ヘッダ・前置きから足せないこと。
4. **層4 展開した値の出し先**：`secret_` で始まる項目の値を応答に出さないこと（本文に `{{secret_...}}` と書かれた場合も含む）。エラーの応答とログには、`secret_` に限らず、展開した値を一切出さないこと。プレビューの本文（`preview`）と見出し（`title`）は、これまでどおり返すこと。

### 3. 基本仕様チェックで確かめる

修正したら、作り直してから基本仕様チェックを実行します。

```bash
docker compose down -v
docker compose up -d --build
./scripts/verify_basic.sh
```

`verify_basic.sh` は、外部からの HTTP だけで次の2点を確かめます。

- **正常系**：初期データの一式と、新しく保存した一式（入れ子の資産・一式の中に収まるリンク）をプレビューできること、運用者が許可した共有資産が展開されること、未ログイン・誤ったトークン（401）とほかの編集者（403 か 404）は見られないこと。
- **代表的な攻撃の遮断**：`..` と絶対パスの参照で、一式の外にある架空の秘密ファイルの中身が応答に出ず、5xx ではない形で終わること。

修正前の `main` では代表的な攻撃が通るため失敗します。成功すると、最後に会員ページの案内を表示します。多層（4つの観点）の検証と多層の修正例は、[Jusnity 会員ページ](https://jusnity.shian.space/login/)へ順次収録予定です（先行収録済みの実事例データは利用可能）。

### 4. 停止・後片付け

演習を終えたら、必ずコンテナとボリュームを削除してください。

```bash
docker compose down -v
```

## 関連リンク（Jusnity）

- 解説記事：[プロンプト資産の封じ込め｜Docker公開ラボ（Jusnity）](https://jusnity.shian.space/blog/prompt-asset-containment-lab-prompty/)
- 実践演習の例題：[Jusnity の例題一覧](https://jusnity.shian.space/drills/)
- 法人研修・相談：[お問い合わせ（初回相談・見積もり無料）](https://jusnity.shian.space/contact/)

## ライセンス

[MIT License](LICENSE)（Copyright (c) 2026 株式会社志庵）
