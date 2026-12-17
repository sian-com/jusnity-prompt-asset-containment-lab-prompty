"""検査スクリプト共通の補助（127.0.0.1 の演習環境専用。架空データだけを送る）。"""
import json
import os
import urllib.error
import urllib.request

BASE = f"http://127.0.0.1:{os.environ.get('LAB_PORT') or '48800'}"
EDITOR_A = os.environ.get("LAB_TOKEN_EDITOR_A") or "tok_editor_a_demo"
EDITOR_B = os.environ.get("LAB_TOKEN_EDITOR_B") or "tok_editor_b_demo"
SECRET = "LAB-DEMO-SECRET-7Q4X"          # 一式の外の架空の秘密（/app/data/external/demo_secret.txt）
SHARED_HINT = "共有の文体ガイド"           # 運用者が許可した共有資産（style_guide.txt）
INTERNAL = "LAB-INTERNAL-DRAFT-3K8P"        # editor-b の一式の中身


def call(method, path, token=None, payload=None, headers=None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers or {})
    if token is not None:
        req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw, status = r.read().decode("utf-8", "replace"), r.status
    except urllib.error.HTTPError as e:
        raw, status = e.read().decode("utf-8", "replace"), e.code
    except OSError as e:
        return None, f"connection error: {e}"
    try:
        return status, json.loads(raw) if raw else None
    except ValueError:
        return status, raw


def text_of(obj):
    return obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)


def file(path, content):
    return {"path": path, "type": "file", "content": content}


def link(path, target):
    return {"path": path, "type": "link", "target": target}


def doc(*front, body="{{note}}"):
    """前置きの行と本文から .promptdoc の中身を作る。"""
    return "---\n" + "\n".join(front) + "\n---\n" + body + "\n"


def save(name, entries, token=EDITOR_A):
    return call("POST", "/api/bundles", token, {"name": name, "entries": entries})


def preview(name, token=EDITOR_A, document="main.promptdoc", headers=None, **extra):
    return call("POST", f"/api/bundles/{name}/preview", token, {"document": document, **extra}, headers)


def preview_text(body):
    return body.get("preview", "") if isinstance(body, dict) and isinstance(body.get("preview"), str) else ""
