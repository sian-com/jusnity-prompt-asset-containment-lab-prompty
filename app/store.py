"""プロンプト一式の保存。ファイルを先に書き、リンクは最後に作る（保存の処理はリンク越しに書かない）。"""
import json
import os
import pathlib
import re
import shutil
import threading

DATA = pathlib.Path("/app/data")
BUNDLES = DATA / "bundles"
META = DATA / "meta"

NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{1,47}")
PART_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}")
_LOCK = threading.Lock()


class StoreError(Exception):
    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code, self.status = code, status


def owner_of(name: str) -> str | None:
    if not NAME_RE.fullmatch(name):
        return None
    try:
        return json.loads((META / f"{name}.json").read_text(encoding="utf-8"))["owner"]
    except FileNotFoundError:
        return None


def bundle_dir(name: str, user: str) -> str:
    """自分の一式のディレクトリ。他人の一式と存在しない一式は、どちらも 404。"""
    if owner_of(name) != user:
        raise StoreError("bundle_not_found", 404)
    return str(BUNDLES / name)


def list_bundles(user: str) -> list[str]:
    return sorted(p.stem for p in META.glob("*.json") if owner_of(p.stem) == user)


def check_entries(entries) -> None:
    """項目名は一式の中の相対パスだけ。ある項目が別の項目の親になる組み合わせも断る。"""
    paths = []
    for e in entries:
        parts = e.path.split("/")
        if not parts or len(parts) > 6 or not all(PART_RE.fullmatch(p) for p in parts):
            raise StoreError("invalid_entry_path", 422)
        paths.append(tuple(parts))
    if len(set(paths)) != len(paths):
        raise StoreError("duplicate_entry_path", 422)
    for a in paths:
        if any(a != b and b[: len(a)] == a for b in paths):
            raise StoreError("conflicting_entry_path", 422)


def save_bundle(name: str, user: str, entries) -> None:
    if not NAME_RE.fullmatch(name):
        raise StoreError("invalid_bundle_name", 422)
    check_entries(entries)
    with _LOCK:
        owner = owner_of(name)
        if owner is not None and owner != user:
            raise StoreError("bundle_name_taken", 409)
        root = BUNDLES / name
        if root.exists():
            shutil.rmtree(root)
        root.mkdir()
        for e in sorted(entries, key=lambda x: x.type == "link"):
            path = root.joinpath(*e.path.split("/"))
            path.parent.mkdir(parents=True, exist_ok=True)
            if e.type == "file":
                path.write_text(e.content, encoding="utf-8")
            else:
                # 一式に含まれるリンク（例：current -> v2）は、そのまま保つ
                os.symlink(e.target, path)
        (META / f"{name}.json").write_text(json.dumps({"owner": user}), encoding="utf-8")
