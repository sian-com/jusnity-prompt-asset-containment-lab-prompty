"""
教材用の架空のプロンプト管理サービス（非公式・架空データ）。127.0.0.1 の演習環境専用。

編集者が保存したプロンプト一式（.promptdoc と資産ファイル）を読み込み、プレビューを返す。
認証（Bearer トークン）と、一式の持ち主の確認は、正しく動く前提の部分。
"""
import hmac
import json
import os
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

import promptdoc
import store

SERVICE = "jusnity-prompt-bundle-lab"
SEED = "prompt-bundle-v1"
HOST_ROOTS = promptdoc.split_roots(os.environ.get("LAB_SHARED_ASSET_ROOTS"))
TOKENS = {
    os.environ["LAB_TOKEN_EDITOR_A"]: "editor-a",  # 山田 太郎（架空）
    os.environ["LAB_TOKEN_EDITOR_B"]: "editor-b",  # 佐藤 花子（架空）
}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str = Field(min_length=1, max_length=200)
    type: Literal["file", "link"] = "file"
    content: str = Field(default="", max_length=65536)
    target: str = Field(default=".", min_length=1, max_length=300, pattern=r"^[^\x00]+$")


class BundleIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(max_length=48)
    entries: list[Entry] = Field(min_length=1, max_length=50)


class PreviewIn(BaseModel):
    document: str = Field(default="main.promptdoc", max_length=300, pattern=r"^[^\x00]+$")
    asset_roots: list[str] = Field(default_factory=list, max_length=10)


def log_event(**fields) -> None:
    print(json.dumps(fields, ensure_ascii=False), flush=True)


def require_user(authorization: str | None) -> str:
    scheme, _, token = (authorization or "").partition(" ")
    token = token.strip()
    found = None
    if scheme == "Bearer" and token:
        for known, user in TOKENS.items():
            if known and hmac.compare_digest(known.encode("utf-8"), token.encode("utf-8")):
                found = user
    if found is None:
        raise HTTPException(status_code=401, detail="authentication_required")
    return found


@app.get("/ready")
def ready():
    if not (store.DATA / "external" / "demo_secret.txt").is_file() or store.owner_of("faq-bot") is None:
        raise HTTPException(status_code=503, detail="seed_missing")
    return {"service": SERVICE, "seed": SEED}


@app.get("/api/bundles")
def list_bundles(authorization: str | None = Header(default=None)):
    return {"bundles": store.list_bundles(require_user(authorization))}


@app.post("/api/bundles", status_code=201)
def save_bundle(req: BundleIn, authorization: str | None = Header(default=None)):
    user = require_user(authorization)
    try:
        store.save_bundle(req.name, user, req.entries)
    except store.StoreError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.code) from exc
    log_event(event="bundle_saved", user=user, bundle=req.name, entries=len(req.entries))
    return {"name": req.name, "entries": len(req.entries)}


@app.post("/api/bundles/{name}/preview")
def preview_bundle(
    name: str,
    req: PreviewIn,
    authorization: str | None = Header(default=None),
    x_asset_roots: str | None = Header(default=None),
):
    user = require_user(authorization)
    request_roots = [*req.asset_roots, *promptdoc.split_roots(x_asset_roots)]
    try:
        result = promptdoc.preview(store.bundle_dir(name, user), req.document, HOST_ROOTS, request_roots)
    except store.StoreError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.code) from exc
    except promptdoc.PreviewError as exc:
        log_event(event="preview_failed", user=user, bundle=name, detail=exc.detail)
        raise HTTPException(status_code=exc.status, detail=exc.detail) from exc
    log_event(event="preview", user=user, bundle=name, document=req.document, result=result)
    return {"bundle": name, "document": req.document, **result}
