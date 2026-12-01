"""Unit tests for the analysis core (no network, no new dependencies).

Runs standalone: python scripts/test_units.py
Covers condition parsing, slope fitting, Fitts statistics, trajectory
metrics, model metrics, Cohen's d, and the feature schema.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis" / "src"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import features  # noqa: E402
import model  # noqa: E402
import plots  # noqa: E402

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    status = "PASS" if ok else "FAIL"
    line = f"[{status}] {name}"
    if detail:
        line += f" - {detail}"
    print(line)
    if ok:
        passed += 1
    else:
        failures.append(name)


def raises_value_error(fn):
    try:
        fn()
    except ValueError:
        return True
    except Exception:
        return False
    return False


# 1. Valid Fitts condition names parse to (A, W).
a, w = features._condition_aw("A300_W40")
check("条件名解析 A300_W40", a == 300.0 and w == 40.0, f"A={a}, W={w}")

# 2. Extra segments are ignored; A/W still found.
a, w = features._condition_aw("A600_W20_X9")
check("条件名解析带多余段", a == 600.0 and w == 20.0, f"A={a}, W={w}")

# 3. Malformed condition names raise ValueError.
bad_conditions = ["A0_W40", "W40", "foo_W40", "A300_W-40", "", "A_W"]
ok = all(raises_value_error(lambda c=c: features._condition_aw(c)) for c in bad_conditions)
check("非法条件名抛出 ValueError", ok, "6 组非法输入全部拒绝")

# 4. Plain linear slope.
s = features._slope([0, 1, 2], [3, 5, 7])
check("线性斜率拟合", abs(s - 2.0) < 1e-9, f"slope={s}")

# 5. NaN pairs are masked out before fitting.
s = features._slope([0, float("nan"), 2], [1, 999, 3])
check("斜率拟合忽略 NaN", abs(s - 1.0) < 1e-9, f"slope={s}")

# 6. Fewer than two finite points returns 0.0 instead of crashing.
s = features._slope([float("nan"), float("nan")], [1, 2])
check("退化输入返回 0 斜率", s == 0.0, f"slope={s}")

# 7. Single-condition Fitts fit: throughput numeric, R² undefined.
frame = pd.DataFrame({
    "hit": [1, 1],
    "movement_time_ms": [300.0, 350.0],
    "condition": ["A300_W40", "A300_W40"],
})
tp, r2, n = features._fitts_stats(frame)
check("单条件 Fitts：tp 数值、R² 未定义", n == 2 and np.isnan(r2) and tp > 0, f"n={n}, tp={tp:.3f}")

# 8. Misses and sub-100 ms trials are excluded from the fit.
frame2 = pd.concat([
    frame,
    pd.DataFrame({
        "hit": [0, 1],
        "movement_time_ms": [500.0, 50.0],
        "condition": ["A600_W40", "A300_W40"],
    }),
], ignore_index=True)
_, _, n2 = features._fitts_stats(frame2)
check("Fitts 拟合剔除落空与超短试次", n2 == 2, f"n={n2}（应为 2）")

# 9. Plot-side condition parser rejects malformed names too.
check("绘图端条件名校验", raises_value_error(lambda: plots._aw("bad_condition")))

# 10. Perfect predictions give AUC 1.0 and a clean confusion matrix.
m = model._metrics(np.array([0, 1]), np.array([0.1, 0.9]))
check(
    "分类指标（完美预测）",
    m["auc"] == 1.0 and m["confusion"] == {"tn": 1, "fp": 0, "fn": 0, "tp": 1} and m["f1"] == 1.0,
    f"auc={m['auc']}",
)

# 11. Cohen's d matches the hand-computed pooled value.
frame3 = pd.DataFrame({"f": [1.0, 2.0, 3.0, 3.0, 4.0, 5.0]})
y = np.array([1, 1, 1, 0, 0, 0])
d = model._cohen_d(frame3, "f", y)
check("Cohen's d 手算一致", abs(d - (-2.0)) < 1e-9, f"d={d:.4f}")

# 12. Straight-line trajectory: efficiency 1.0, no direction reversals.
traj = pd.DataFrame({
    "subject_id": ["S1"] * 8,
    "task": ["pointing"] * 8,
    "trial_index": [1] * 8,
    "sample_index": list(range(8)),
    "t_ms": [i * 10 for i in range(8)],
    "x": [float(i) for i in range(8)],
    "y": [0.0] * 8,
})
tm = features._trajectory_metrics(traj)
check(
    "直线轨迹指标",
    abs(tm["path_efficiency"] - 1.0) < 1e-9 and tm["reversals"] == 0 and abs(tm["peak_velocity"] - 100.0) < 1e-9,
    f"eff={tm['path_efficiency']:.3f}, peak={tm['peak_velocity']:.1f}, rev={tm['reversals']}",
)

# 13. Degenerate trajectory (< 4 samples) is skipped, not crashed.
traj_short = traj.head(3)
tm2 = features._trajectory_metrics(traj_short)
check("退化轨迹安全跳过", np.isnan(tm2["path_efficiency"]))

# 14. Feature schema is stable: 21 unique features.
check("特征清单 21 项且无重复", len(features.FEATURES) == 21 and len(set(features.FEATURES)) == 21)

passed_n = passed
total = passed + len(failures)
print()
print(f"{passed_n}/{total} 项通过")
sys.exit(1 if failures else 0)
