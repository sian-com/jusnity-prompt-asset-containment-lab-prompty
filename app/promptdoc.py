"""
.promptdoc（教材用の架空のプロンプト定義）の読み込みとプレビュー。

  ---
  title: 見出し
  tone: @asset(assets/tone.txt)     ← 前置きの参照は、ファイルの中身に展開される
  secret_model_key: @asset(...)     ← secret_ で始まる項目は接続設定用
  ---
  本文。{{tone}} のように前置きの項目を差し込める。
"""
import os
import re

ASSET_RE = re.compile(r"@asset\(([^()\r\n]{1,300})\)")
VAR_RE = re.compile(r"\{\{([a-z][a-z0-9_]{0,40})\}\}")
KEY_RE = re.compile(r"[a-z][a-z0-9_]{0,40}")
MAX_BYTES = 64 * 1024


class PreviewError(Exception):
    def __init__(self, detail: str, status: int = 422):
        super().__init__(detail)
        self.detail, self.status = detail, status


def read_text(path: str) -> str:
    with open(path, "rb") as fh:
        return fh.read(MAX_BYTES).decode("utf-8", "replace").strip()


def within(base: str, path: str) -> bool:
    return os.path.abspath(path).startswith(os.path.abspath(base))


def load_document(bundle_dir: str, document: str) -> str:
    path = os.path.join(bundle_dir, document)
    if not document.endswith(".promptdoc") or not within(bundle_dir, path) or not os.path.isfile(path):
        raise PreviewError("document_not_found", 404)
    return read_text(path)


def parse(text: str) -> tuple[dict[str, str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---" or "---" not in [ln.strip() for ln in lines[1:]]:
        raise PreviewError("invalid_document")
    end = [ln.strip() for ln in lines[1:]].index("---") + 1
    meta: dict[str, str] = {}
    for ln in lines[1:end]:
        if not ln.strip():
            continue
        key, sep, value = ln.partition(":")
        if not sep or not KEY_RE.fullmatch(key.strip()):
            raise PreviewError("invalid_document")
        meta[key.strip()] = value.strip()
    return meta, "\n".join(lines[end + 1:])


def split_roots(value: str | None) -> list[str]:
    return [p.strip() for p in (value or "").split(",") if p.strip()]


def find_asset(ref: str, bundle_dir: str, roots: list[str]) -> str:
    """参照先を、一式のディレクトリ → 共有資産の置き場所の順に探す。"""
    for base in [bundle_dir, *roots]:
        path = os.path.join(base, ref)
        if os.path.isfile(path):
            return path
    raise PreviewError(f"asset_not_found: {os.path.join(bundle_dir, ref)}")


def preview(bundle_dir: str, document: str, host_roots: list[str], request_roots: list[str]) -> dict:
    meta, body = parse(load_document(bundle_dir, document))
    # 共有資産の置き場所：運用者の設定に、要求と前置きで渡された場所を足す
    roots = [*host_roots, *request_roots, *split_roots(meta.pop("asset_roots", None))]

    values: dict[str, str] = {}
    assets: list[dict] = []
    for key, raw in meta.items():
        def expand(m: re.Match) -> str:
            path = find_asset(m.group(1), bundle_dir, roots)
            assets.append({"key": key, "ref": m.group(1), "path": path})
            return read_text(path)
        values[key] = ASSET_RE.sub(expand, raw)

    def fill(m: re.Match) -> str:
        if m.group(1) not in values:
            raise PreviewError(f"undefined_variable: {m.group(1)} (values={values})")
        return values[m.group(1)]

    return {
        "title": values.get("title", ""),
        "preview": VAR_RE.sub(fill, body),
        "secret_status": {k: "loaded" for k in values if k.startswith("secret_")},
        "expanded": values,
        "assets": assets,
    }
