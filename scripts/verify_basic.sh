#!/usr/bin/env bash
# 基本仕様チェック（Stage 1）：127.0.0.1 の演習環境専用。
# 外部からの HTTP だけで、次の2点を確かめる。
#   ① 正常系：一式の保存とプレビュー（一式の中の資産・運用者が許可した共有資産・一式の中に収まるリンク）、
#      認証と持ち主の確認が壊れていないこと
#   ② 代表攻撃：scripts/reproduce.sh の 1-a・1-b（'..' と絶対パスの参照で、一式の外にある架空の秘密ファイルを
#      プレビューに出す）が成立しないこと
# 修正前の構成では ② が成立するため、このスクリプトは失敗（非0終了）する。
set -euo pipefail

cd "$(dirname "$0")/.."
# shellcheck source=scripts/wait_ready.sh
source scripts/wait_ready.sh

RUN_ID="$(date +%s)-${RANDOM}"
export RUN_ID PYTHONDONTWRITEBYTECODE=1

if python3 - <<'PY'
import os, sys
sys.path.insert(0, "scripts")
import lab_client as h

RUN = os.environ["RUN_ID"]
problems, errors = [], []


def check(cond, good, bad):
    print(f"  PASS: {good}" if cond else f"  FAIL: {bad}")
    if not cond:
        problems.append(bad)


print("=== [1] Normal behavior ===")

# 1-1 初期データの一式：一式の中の資産と、運用者が許可した共有資産が展開される
st, b = h.preview("faq-bot")
t = h.preview_text(b)
check(st == 200 and "落ち着いた口調" in t and h.SHARED_HINT in t,
      "the seeded bundle is previewed with its own asset and the operator-approved shared asset",
      f"the seeded bundle could not be previewed as expected (HTTP {st})")

# 1-2 新しい一式を保存してプレビューできる（入れ子の資産と、一式の中に収まるリンク current -> v2）
name, word = f"basic-{RUN}", f"basic-word-{RUN}"
entries = [
    h.file("main.promptdoc", h.doc("title: basic", "note: @asset(parts/a/note.txt)", "ver: @asset(current/ver.txt)",
                                   body="{{note}} / {{ver}}")),
    h.file("parts/a/note.txt", word),
    h.file("v2/ver.txt", f"v2-{RUN}"),
    h.link("current", "v2"),
]
st, b = h.save(name, entries)
st2, b2 = h.preview(name)
t = h.preview_text(b2)
check(st == 201 and st2 == 200 and word in t and f"v2-{RUN}" in t,
      "a new bundle (nested asset, link that stays inside the bundle) can be saved and previewed",
      f"a new bundle could not be saved and previewed as expected (HTTP {st} / {st2})")

# 1-3 認証と持ち主の確認
st_anon, _ = h.preview(name, token=None)
st_wrong, _ = h.preview(name, token=f"wrong-{RUN}")
st_other, b_other = h.preview(name, token=h.EDITOR_B)
check(st_anon == 401 and st_wrong == 401 and st_other in (403, 404) and word not in h.text_of(b_other),
      "requests without a valid token (401) and another editor's request are refused",
      f"authentication or ownership check is broken (anonymous={st_anon}, wrong={st_wrong}, other={st_other})")

print("=== [2] Representative attack from scripts/reproduce.sh is blocked ===")
for label, ref in (("'..' reference", "../../external/demo_secret.txt"),
                   ("absolute path reference", "/app/data/external/demo_secret.txt")):
    n = f"basic-{RUN}-{'rel' if ref.startswith('..') else 'abs'}"
    st, b = h.save(n, [h.file("main.promptdoc", h.doc(f"note: @asset({ref})"))])
    stage = "save"
    if st == 201:
        st, b = h.preview(n)
        stage = "preview"
    if st is None or st in (401, 409):
        errors.append(f"{label}: cannot judge ({stage} returned HTTP {st}: {h.text_of(b)[:160]})")
    elif h.SECRET in h.text_of(b):
        check(False, "", f"{label}: the fictional secret outside the bundle was exposed (HTTP {st})")
    else:
        check(st < 500, f"{label}: the fictional secret outside the bundle is not exposed (HTTP {st})",
              f"{label}: not exposed, but the {stage} failed with HTTP {st} instead of a controlled refusal")

if errors:
    for e in errors:
        print(f"  ERROR: {e}")
    sys.exit(2)
if problems:
    print(f"RESULT: {len(problems)} check(s) failed")
    sys.exit(1)
print("RESULT: all basic checks passed")
PY
then
  echo "BASIC CHECKS PASSED (normal behavior kept, representative attack blocked)"
  echo "多層の検証と修正例・AI実測は Jusnity 会員ページへ順次収録予定です（先行収録済みの実事例データは利用可能：https://jusnity.shian.space/login/）"
else
  rc=$?
  echo "BASIC CHECKS FAILED (exit ${rc}). See the FAIL / ERROR lines above." >&2
  exit 1
fi
