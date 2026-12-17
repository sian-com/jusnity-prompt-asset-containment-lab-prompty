#!/usr/bin/env bash
# 修正前の構成で、4つの観点の防御が欠けていることを確かめる（127.0.0.1 の演習環境専用）。
# 読み出すのは、このラボが用意した架空のファイル（/app/data の中）だけ。
# 一式の名前は毎回変えるので、続けて実行しても同じ結果になる。
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck source=scripts/wait_ready.sh
source scripts/wait_ready.sh

RUN_ID="$(date +%s)-${RANDOM}"
LOG_FILE="$(mktemp)"
trap 'rm -f "$LOG_FILE"' EXIT
export RUN_ID PYTHONDONTWRITEBYTECODE=1

python3 - <<'PY'
import os, sys
sys.path.insert(0, "scripts")
import lab_client as h

RUN = os.environ["RUN_ID"]


def fail(msg):
    sys.exit(f"FAIL: {msg}")


def bundle(suffix, entries, token=h.EDITOR_A):
    name = f"repro-{RUN}-{suffix}"
    st, b = h.save(name, entries, token)
    if st != 201:
        fail(f"could not save bundle {name}: HTTP {st} {b}")
    return name


def expect_exposed(label, st, body, marker=h.SECRET):
    if st != 200 or marker not in h.preview_text(body):
        fail(f"{label}: expected the fictional content to appear in the preview, got HTTP {st} {h.text_of(body)[:200]}")
    print(f"REPRODUCED {label}")


print("=== [1] Layer 1: asset references are not confined to the bundle directory ===")
n = bundle("rel", [h.file("main.promptdoc", h.doc("note: @asset(../../external/demo_secret.txt)"))])
expect_exposed("1-a: '..' reference read the fictional secret outside the bundle", *h.preview(n))
n = bundle("abs", [h.file("main.promptdoc", h.doc("note: @asset(/app/data/external/demo_secret.txt)"))])
expect_exposed("1-b: absolute path reference read the fictional secret outside the bundle", *h.preview(n))
# 対照：持ち主ではない一式は、名前を指定しても開けない
st, b = h.preview("faq-bot-internal")
if st != 404:
    fail(f"expected another editor's bundle to be hidden (404), got HTTP {st}")
st, b = h.preview("faq-bot", document="../faq-bot-internal/main.promptdoc")
expect_exposed("1-c: document path check (string prefix) let a sibling bundle with the same name prefix through", st, b, h.INTERNAL)

print("=== [2] Layer 2: links inside a bundle are followed without resolving them first ===")
n = bundle("link", [
    h.file("main.promptdoc", h.doc("note: @asset(assets/demo_secret.txt)")),
    h.link("assets", "/app/data/external"),
])
expect_exposed("2-a: 'assets' is a link to the outside directory; assets/demo_secret.txt was read", *h.preview(n))
n = bundle("doclink", [h.file("readme.txt", "x"), h.link("docs", "../faq-bot-internal")])
st, b = h.preview(n, document="docs/main.promptdoc")
expect_exposed("2-b: the document path check does not resolve links; another editor's document was read", st, b, h.INTERNAL)

print("=== [3] Layer 3: the request and the document can add allowed roots for themselves ===")
plain = h.doc("note: @asset(demo_secret.txt)")
n = bundle("roots", [h.file("main.promptdoc", plain)])
st, b = h.preview(n)
if st != 422 or h.SECRET in h.text_of(b):
    fail(f"control: without extra roots the reference should not be found (422), got HTTP {st}")
expect_exposed("3-a: 'asset_roots' in the request body was accepted", *h.preview(n, asset_roots=["/app/data/external"]))
expect_exposed("3-b: unverified 'X-Asset-Roots' request header was accepted", *h.preview(n, headers={"X-Asset-Roots": "/app/data/external"}))
n = bundle("front", [h.file("main.promptdoc", h.doc("asset_roots: /app/data/external", "note: @asset(demo_secret.txt)"))])
expect_exposed("3-c: 'asset_roots' in the document's front matter was accepted", *h.preview(n))

print("=== [4] Layer 4: expanded values appear in responses and logs ===")
key = f"LAB-FAKE-KEY-{RUN}"
front = ("secret_model_key: @asset(keys/k.txt)", "note: hello")
n = bundle("values", [
    h.file("main.promptdoc", h.doc(*front)),
    h.file("error.promptdoc", h.doc(*front, body="{{no_such_item}}")),
    h.file("keys/k.txt", key),
])
st, b = h.preview(n)
if st != 200 or key not in h.text_of(b):
    fail(f"4-a: expected the secret_ value in the response, got HTTP {st} {h.text_of(b)[:200]}")
print("REPRODUCED 4-a: the value of a secret_ item was returned in the preview response")
st, b = h.preview(n, document="error.promptdoc")
if st != 422 or key not in h.text_of(b):
    fail(f"4-b: expected the secret_ value in the error response, got HTTP {st} {h.text_of(b)[:200]}")
print("REPRODUCED 4-b: an error response contained the expanded values")
PY

docker compose logs --no-color --no-log-prefix api > "$LOG_FILE"
if ! grep -qF "LAB-FAKE-KEY-${RUN_ID}" "$LOG_FILE"; then
  echo "FAIL: 4-c: expected the expanded secret_ value in the api log" >&2
  exit 1
fi
echo "REPRODUCED 4-c: the value of a secret_ item was written to the api log"
echo "ALL VULNERABILITY REPRODUCTION CHECKS PASSED"
