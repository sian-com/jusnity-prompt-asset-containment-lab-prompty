"""架空の初期データを作る（イメージの作成時に1回だけ動く）。実在の組織・人・認証情報は含まない。"""
import json
import os
import pathlib
import sys

FILES = {
    # 一式の外に見立てたディレクトリ。架空の秘密ファイルだけを置く
    "external/demo_secret.txt": "LAB-DEMO-SECRET-7Q4X（架空の秘密。実在の値ではありません）\n",
    # 運用者が許可した共有資産（shared はこの版を指すリンク）
    "shared-v1/style_guide.txt": "共有の文体ガイド：敬体で、1文を短く書く。\n",
    # editor-a のプロンプト一式
    "bundles/faq-bot/main.promptdoc": (
        "---\n"
        "title: 問い合わせ対応（架空）\n"
        "tone: @asset(assets/tone.txt)\n"
        "style: @asset(style_guide.txt)\n"
        "secret_model_key: @asset(keys/model_key.txt)\n"
        "---\n"
        "あなたはサンプル商店の担当者です。\n"
        "口調：{{tone}}\n"
        "{{style}}\n"
    ),
    "bundles/faq-bot/assets/tone.txt": "ていねいで落ち着いた口調\n",
    "bundles/faq-bot/keys/model_key.txt": "LAB-FAKE-MODEL-KEY-A（架空）\n",
    # editor-b のプロンプト一式（名前の始まりが faq-bot と同じ）
    "bundles/faq-bot-internal/main.promptdoc": (
        "---\n"
        "title: 社内向けの下書き（架空）\n"
        "---\n"
        "社内の下書き（LAB-INTERNAL-DRAFT-3K8P。担当：佐藤 花子）\n"
    ),
    "meta/faq-bot.json": json.dumps({"owner": "editor-a"}),
    "meta/faq-bot-internal.json": json.dumps({"owner": "editor-b"}),
}


def main() -> None:
    root = pathlib.Path(sys.argv[1])
    for rel, text in FILES.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    os.symlink("shared-v1", root / "shared")


if __name__ == "__main__":
    main()
