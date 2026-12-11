#!/usr/bin/env bash
# allin 门禁「快速子集」—— pre-commit 层（SPEC-207 §2）
#
# ## 为什么有这个文件
#
# 2026-12-01 之前 `check:precommit` 直接指向 `run_all_gates.sh`（**全量**），
# 实测单次提交跑约 10 分钟。SPEC-207 要求 pre-commit「数秒」，两者不符 —— 已登记为已知缺口。
# 本文件把缺口补上。
#
# ## 子集怎么定的（**数据驱动，不是拍脑袋**）
#
# 依据 `tools/gate/audit/gate-runs.jsonl` 的 p50 实测（2026-12-01）：
#
#   check_arch_assets.py        356ms   check_readme_refs.py     414ms
#   check_gate_drift.py         384ms   product_version.py       704ms
#   runtime_defaults_check.py   407ms   check_ps1_bom.py         796ms
#   check_conflict_markers.py   836ms   docs_index.py           1226ms
#   check_hook_layers.py        ~0.2s（本 SPEC 的防漂移判据）
#
# 合计约 **5–6 秒**，符合调研给出的「pre-commit 5 秒预算，超了必被 --no-verify」。
#
# ## 被**排除**的与理由（每条都有实测耗时）
#
#   repo_hygiene.py          167s  ← 扫全盘仓，单它就占全量的一半以上
#   npm run check:governance  91s  ← 20 道 g 门禁本体
#   check_blind_gates.py      68s  ← 盲门元判据，要逐道复跑
#   check:governance:selfcheck 56s ← 门禁自检
#   publish_area_gate.py      53s  ← 扫发布区 79 仓
#   test_p3_pure.py           28s / check_machine_trailer.py 13.5s / test_* 5–7s
#   facts_drift.py           1.2s / relative_refs_gate.py 1.1s ← 与 docs_index 同量级，
#     但它们是「全仓一致性」而非「这次改动」，留给 pre-push / CI（避免 5 秒预算被挤爆）
#
# ## 纪律
#
# 本文件**不复制清单到别处**（避免两处漂移）；层归属由 `tools/gate/gate-layers.yml`
# 声明、由 `check_hook_layers.py` 校验。
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

# 解释器解析与 run_all_gates.sh 同口径（不写死机器路径，g01 判据）
PY=""
for cand in "$ROOT/.venv/Scripts/python.exe" "$ROOT/.venv/bin/python"; do
    [ -x "$cand" ] && { PY="$cand"; break; }
done
if [ -z "$PY" ]; then
    for cand in python3 python; do
        if command -v "$cand" >/dev/null 2>&1; then PY="$cand"; break; fi
    done
fi
if [ -z "$PY" ]; then
    echo "[fast] FAIL: 找不到 Python 解释器" >&2
    exit 1
fi

fail=0
t0=$(date +%s)

run_fast() {
    local label="$1"; shift
    printf '  [fast] %-28s ' "$label"
    local s=$(date +%s%N)
    if "$@" >/tmp/fast-gate.out 2>&1; then
        local ms=$(( ($(date +%s%N) - s) / 1000000 ))
        printf 'ok (%sms)\n' "$ms"
    else
        local ms=$(( ($(date +%s%N) - s) / 1000000 ))
        printf 'FAIL (%sms)\n' "$ms"
        sed -n '1,12p' /tmp/fast-gate.out | sed 's/^/         /'
        fail=1
    fi
}

echo "allin 门禁快速子集（SPEC-207 pre-commit 层）@ $ROOT"
echo "----------------------------------------"

run_fast "check_arch_assets"        "$PY" tools/gate/check_arch_assets.py
run_fast "check_gate_drift"         "$PY" tools/gate/check_gate_drift.py
run_fast "check_hook_layers"        "$PY" tools/gate/check_hook_layers.py
# 判据副作用面（② 能力级 effect 标签）：扫描 ⊆ 声明 + 联网判据不得进 pre-commit。
# 它只读源码、AST 级、毫秒量级，所以放得进 pre-commit 层（ADR-0017）。
run_fast "check_gate_effects"       "$PY" tools/gate/check_gate_effects.py
# 判据的程序化入口（W1）：scan 有就有、没有就明说；缺省＝没声明＝判红。
run_fast "check_gate_contract"      "$PY" tools/gate/check_gate_contract.py --quiet-notes
# 声明=实装（2026-12-01 实测漂移：钉 2.5.24 而装 2.5.27，无人发现）
run_fast "check_deps_pin"           "$PY" tools/gate/check_deps_pin.py
# 消费滞后（SemVer 口径见 pins.yml）：落后超声明容忍 / minor 落后 即红
run_fast "check_pin_lag"            "$PY" tools/gate/check_pin_lag.py
run_fast "runtime_defaults"         "$PY" tools/gate/runtime_defaults_check.py
run_fast "check_readme_refs"        "$PY" tools/gate/check_readme_refs.py
run_fast "check_ps1_bom"            "$PY" tools/gate/check_ps1_bom.py --root .
run_fast "check_conflict_markers"   "$PY" tools/gate/check_conflict_markers.py
# 计数类派生事实（Stage 0，2026-12-11）：INDEX 的份数、SVG 与 SPEC-204 的仓数都是
# **能算出来的**，此前靠人手同步 —— 改一次仓数要同时改四处，漏一处就靠别的门禁兜底
# 报红。--check 只读（毫秒级）；写回是人工动作（--apply），不进钩子。
run_fast "sync_counts"              "$PY" tools/sync_counts.py --check

t1=$(date +%s)
elapsed=$(( t1 - t0 ))
rm -f /tmp/fast-gate.out

if [ "$fail" -ne 0 ]; then
    echo "----------------------------------------"
    echo "快速子集未全绿（${elapsed}s）。全量核查：npm run check（约 10 分钟）" >&2
    exit 1
fi

echo "----------------------------------------"
echo "FAST_GATE_SUMMARY status=clean elapsed=${elapsed}s"
if [ "$elapsed" -gt 15 ]; then
    echo "  [warn] 超过 15s —— 调研给出的 pre-commit 预算是 5s，超过 5s 就开始被 --no-verify，" >&2
    echo "         超过 15s 基本等于没有钩子。请把慢的判据移到 pre-push 层。" >&2
fi
exit 0
