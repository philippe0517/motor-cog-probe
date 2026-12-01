"""Frontend logic tests: execute the real browser JS in an embedded engine.

Runs standalone: python scripts/test_frontend_logic.py
Optional dependency: py-mini-racer (pip install py-mini-racer).
If it is not installed, the script reports SKIP and exits 0.
Covers storage.js (CSV injection guard, batch writes, prefix cleanup),
fitts.js (single-condition R²) and stats.js (kernel labels).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    from py_mini_racer import MiniRacer
except ImportError:
    print("[SKIP] py-mini-racer 未安装（pip install py-mini-racer）；前端逻辑测试跳过")
    sys.exit(0)

failures = []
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


STORAGE_PRELUDE = r"""
var __store = {};
var localStorage = {
  length: 0,
  getItem: function (key) { return Object.prototype.hasOwnProperty.call(__store, key) ? __store[key] : null; },
  setItem: function (key, value) {
    if (!Object.prototype.hasOwnProperty.call(__store, key)) { localStorage.length += 1; }
    __store[key] = String(value);
  },
  removeItem: function (key) {
    if (Object.prototype.hasOwnProperty.call(__store, key)) { delete __store[key]; localStorage.length -= 1; }
  },
  key: function (index) {
    var keys = Object.keys(__store);
    return index >= 0 && index < keys.length ? keys[index] : null;
  }
};
var document = { dispatchEvent: function () {} };
var window = {};
"""

STORAGE_TEST = r"""
var s = window.Storage;
s.startSession({
  subject_id: '=1+1', session_id: 'S-TEST-0001', started_at: '2026-12-01T00:00:00Z',
  screen_w: 1920, screen_h: 1080, dpr: 1, refresh_hz: 60, input_device: 'mouse',
  browser: 'Chromium', kss: 5, sleep_hours: 7.5, caffeine_mg: 0,
  data_version: '1.5', data_source: 'real'
});
s.addClick({
  subject_id: '=1+1', session_id: 'S-TEST-0001', task: 'pointing', trial_index: 1,
  condition: 'pointing', target_x: 100, target_y: 100, target_r: 30,
  click_x: 100, click_y: 100, offset_x: -18.5, offset_y: 0, hit: 1,
  rt_ms: 300, movement_time_ms: 300, path_length_px: 10, data_source: 'real'
});
s.addTrajectories([
  { subject_id: '=1+1', session_id: 'S-TEST-0001', task: 'pointing', trial_index: 1, sample_index: 0, t_ms: 0, x: 1, y: 2, data_source: 'real' },
  { subject_id: '=1+1', session_id: 'S-TEST-0001', task: 'pointing', trial_index: 1, sample_index: 1, t_ms: 8, x: 2, y: 3, data_source: 'real' }
]);
localStorage.setItem('mcp_future_key_v9', 'x');
var out = {
  csv: s.toCSV('clicks'),
  trajectories: s.getTrajectories().length,
  available: s.isAvailable()
};
s.clearAll();
out.remaining = Object.keys(__store).length;
JSON.stringify(out);
"""

storage_ctx = MiniRacer()
storage_out = json.loads(
    str(storage_ctx.eval(STORAGE_PRELUDE + "\n" + (ROOT / "web" / "js" / "storage.js").read_text(encoding="utf-8") + "\n" + STORAGE_TEST))
)

check("CSV 公式注入防护（字符串前缀 '）", "'=1+1" in storage_out["csv"])
check("数值列不被转义（负数保持原样）", "-18.5" in storage_out["csv"] and "'-18.5" not in storage_out["csv"])
check("轨迹批量写入", storage_out["trajectories"] == 2, f"count={storage_out['trajectories']}")
check("存储可用性探测", storage_out["available"] is True)
check("clearAll 清理全部 mcp_ 前缀键", storage_out["remaining"] == 0, f"remaining={storage_out['remaining']}")

# --- fitts.js: single-condition R² must be null/undefined, not NaN ---

FITTS_TEST = r"""
function makeClick(condition, mt, index) {
  return { task: 'fitts', trial_index: index, condition: condition, hit: 1,
           movement_time_ms: mt, target_r: 20, data_source: 'real' };
}
function makeTrial(index) { return { task: 'fitts', trial_index: index, is_practice: 0 }; }
var one = window.Fitts.compute(
  [makeClick('A300_W40', 300, 1), makeClick('A300_W40', 350, 2)],
  [makeTrial(1), makeTrial(2)]
);
var two = window.Fitts.compute(
  [makeClick('A300_W40', 300, 1), makeClick('A600_W40', 500, 2)],
  [makeTrial(1), makeTrial(2)]
);
JSON.stringify({ oneR2: one.r2, oneN: one.n, twoR2: two.r2, twoN: two.n });
"""

fitts_ctx = MiniRacer()
fitts_out = json.loads(
    str(fitts_ctx.eval("var window = {}; var document = {};\n" + (ROOT / "web" / "js" / "fitts.js").read_text(encoding="utf-8") + "\n" + FITTS_TEST))
)

check("单条件 Fitts R² 为 null", fitts_out["oneN"] == 2 and fitts_out["oneR2"] is None, f"r2={fitts_out['oneR2']}")
check("双条件 Fitts R² 为数值", fitts_out["twoN"] == 2 and isinstance(fitts_out["twoR2"], (int, float)), f"r2={fitts_out['twoR2']}")

# --- stats.js: browserLabel reduces user agents to kernel labels ---

STATS_TEST = r"""
JSON.stringify({
  firefox: window.Stats.browserLabel('Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0'),
  chromium: window.Stats.browserLabel('Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'),
  webkit: window.Stats.browserLabel('Mozilla/5.0 (Macintosh) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Safari/604.1'),
  unknown: window.Stats.browserLabel('UnknownBrowser/1.0')
});
"""

stats_ctx = MiniRacer()
stats_out = json.loads(
    str(stats_ctx.eval("var window = {}; var document = {};\n" + (ROOT / "web" / "js" / "stats.js").read_text(encoding="utf-8") + "\n" + STATS_TEST))
)

check("Firefox 归为 Gecko 内核", stats_out["firefox"] == "Gecko 内核")
check("Chrome/Edge 归为 Chromium 内核", stats_out["chromium"] == "Chromium 内核")
check("Safari 归为 WebKit 内核", stats_out["webkit"] == "WebKit 内核")
check("未知浏览器归为未知内核", stats_out["unknown"] == "未知内核")

total = passed + len(failures)
print()
print(f"{passed}/{total} 项通过")
sys.exit(1 if failures else 0)
