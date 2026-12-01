"""Showcase page tests: simulator and portfolio static pages.

Runs standalone: python scripts/test_showcase.py
Optional dependencies: esprima (JS syntax), py-mini-racer (JS execution).
If either is missing, the affected checks report SKIP and exit 0.
Covers simulator/index.html (embedded JS syntax, Lissajous path math,
Fitts least-squares fit) and portfolio/index.html (static integrity:
zero JS, zero external URLs, local link targets exist).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    import esprima
except ImportError:
    esprima = None

try:
    from py_mini_racer import MiniRacer
except ImportError:
    MiniRacer = None

failures = []
skipped = []
passed = 0


def check(name, ok, detail=""):
    global passed
    line = f"[{'PASS' if ok else 'FAIL'}] {name}"
    if detail:
        line += f" - {detail}"
    print(line)
    if ok:
        passed += 1
    else:
        failures.append(name)


def skip(name, detail=""):
    line = f"[SKIP] {name}"
    if detail:
        line += f" - {detail}"
    print(line)
    skipped.append(name)


SIMULATOR = (ROOT / "simulator" / "index.html").read_text(encoding="utf-8")
PORTFOLIO = (ROOT / "portfolio" / "index.html").read_text(encoding="utf-8")
EXTERNAL_URL = re.compile(r"https?://", re.I)
SCRIPT_BLOCK = re.compile(r"<script>(.*?)</script>", re.S)


def extract_function(source, name):
    """Extract a full function declaration by brace matching (depth-aware)."""
    match = re.search(r"function\s+" + name + r"\s*\(", source)
    if not match:
        return None
    index = source.index("{", match.end() - 1)
    depth = 0
    for i in range(index, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[match.start():i + 1]
    return None


def script_body(page):
    match = SCRIPT_BLOCK.search(page)
    return match.group(1) if match else None


# ---- simulator: embedded JS syntax ----
sim_js = script_body(SIMULATOR)
if sim_js is None:
    check("simulator 内嵌脚本存在", False, "未找到 <script> 块")
elif esprima is None:
    skip("simulator 内嵌 JS 语法（esprima）", "esprima 未安装")
else:
    try:
        esprima.parseScript(sim_js)
        check("simulator 内嵌 JS 语法（esprima）", True)
    except Exception as exc:  # noqa: BLE001
        check("simulator 内嵌 JS 语法（esprima）", False, str(exc)[:120])

# ---- simulator: offline constraints ----
check("simulator 无外部 URL", not EXTERNAL_URL.search(SIMULATOR))
check("simulator 无定时器/eval", not re.search(r"\bsetTimeout\s*\(|\bsetInterval\s*\(|\beval\s*\(", sim_js or ""))

# ---- simulator: Lissajous path math ----
lissajous_src = extract_function(sim_js or "", "lissajous")
if lissajous_src is None:
    check("lissajous 函数可提取", False)
elif MiniRacer is None:
    skip("lissajous 路径数学（py-mini-racer）", "py-mini-racer 未安装")
else:
    ctx = MiniRacer()
    ctx.eval(lissajous_src)
    ctx.eval(
        "var __rect = { width: 400, height: 300 };"
        "var __pts = [];"
        "for (var __t = 0; __t < 1000; __t += 7) { __pts.push(lissajous(__t, 4000, __rect)); }"
    )
    # y = sin(2*phase)，以 period 为周期；x 含 cos(1.5*phase)，以 2*period 为周期。
    result = json.loads(ctx.eval(
        "JSON.stringify({"
        "  inBounds: __pts.every(function (p) { return p.x >= 0 && p.x <= 400 && p.y >= 0 && p.y <= 300; }),"
        "  periodic: (function () {"
        "    var a = lissajous(1234, 4000, __rect);"
        "    var b = lissajous(9234, 4000, __rect);"
        "    var ya = lissajous(1234, 4000, __rect);"
        "    var yb = lissajous(5234, 4000, __rect);"
        "    return Math.abs(a.x - b.x) < 1e-9 && Math.abs(a.y - b.y) < 1e-9"
        "      && Math.abs(ya.y - yb.y) < 1e-9;"
        "  })()"
        "})"
    ))
    check("lissajous 轨迹始终落在画布内", result["inBounds"])
    check("lissajous 路径周期正确（y 以 period、x 以 2×period）", result["periodic"])

# ---- simulator: Fitts least-squares fit ----
update_fit_src = extract_function(sim_js or "", "updateFit")
if update_fit_src is None:
    check("updateFit 函数可提取", False)
elif MiniRacer is None:
    skip("updateFit 最小二乘拟合（py-mini-racer）", "py-mini-racer 未安装")
else:
    # 数据：三组 ID 条件，均值 MT 恰好满足 MT = 300 + 100·ID（ms/bit）。
    harness = (
        "var records = ["
        "{id: 1, mt: 380}, {id: 1, mt: 410}, {id: 1, mt: 410},"
        "{id: 2, mt: 490}, {id: 2, mt: 510}, {id: 2, mt: 500},"
        "{id: 4, mt: 690}, {id: 4, mt: 700}, {id: 4, mt: 710}"
        "];"
        "var fitNote = { innerHTML: '' };"
    )
    ctx = MiniRacer()
    ctx.eval(harness)
    ctx.eval(update_fit_src)
    ctx.eval("updateFit();")
    note = ctx.eval("fitNote.innerHTML")
    check("updateFit 拟合斜率 b = 100 ms/bit", "100" in note, note[:100])
    check("updateFit 拟合截距 a = 300 ms", "300" in note and "3 个条件" in note)

# ---- portfolio: static integrity ----
check("portfolio 保持零 JS（无 <script>）", "<script" not in PORTFOLIO.lower())
check("portfolio 无外部 URL", not EXTERNAL_URL.search(PORTFOLIO))
check("portfolio 含 charset 与 viewport",
      "charset" in PORTFOLIO and "viewport" in PORTFOLIO)
local_refs = re.findall(r'href="([^"#][^"]*)"', PORTFOLIO)
missing = [ref for ref in local_refs
           if not ref.startswith(("data:", "mailto:"))
           and not (ROOT / "portfolio" / ref.split("#")[0]).is_file()
           and not (ROOT / ref.split("#")[0]).is_file()]
check("portfolio 本地链接目标全部存在", not missing, ", ".join(missing) if missing else "全部有效")

total = passed + len(failures)
print(f"\n{passed}/{total} 项通过" + (f"，{len(skipped)} 项跳过" if skipped else ""))
if failures:
    print("失败项：" + "; ".join(failures))
    sys.exit(1)
sys.exit(0)
