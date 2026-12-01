"""motor-cog-probe 静态与数据自检。

用法：
    python scripts/selfcheck.py

检查目标：
1. 交付文件齐全；
2. 前端无外链、无网络 API、无 setTimeout/setInterval 计时、无 eval；
3. HTML 只引用存在的本地脚本/样式；
4. 四张 CSV 的表头、data_source、data_version 一致；
5. 10 张 PNG 存在且为 300 dpi；
6. 分析结果包含 21 个特征，AUC 在合理范围；
7. CSV 导出包含公式注入防护；
8. 前端只保存浏览器内核标签，不保存完整 UA；
9. 共享 UI helper（全屏控制）不跨文件逐字重复。

退出码 0 表示全部通过，1 表示存在失败项。
"""

from __future__ import annotations

import csv
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS: list[tuple[bool, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append((bool(ok), name, detail))


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def png_dpi(path: Path) -> int | None:
    """读取 PNG 的 pHYs 块并换算为 dpi；无该块时返回 None。"""
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    offset = 8
    while offset + 8 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        payload = data[offset + 8:offset + 8 + length]
        if kind == b"pHYs" and len(payload) >= 9:
            ppu_x, _ppu_y, unit = struct.unpack(">IIB", payload[:9])
            if unit == 1:
                return round(ppu_x * 0.0254)
            return None
        offset += 12 + length
    return None


def main() -> int:
    required = [
        "index.html", "README.md", "LICENSE.txt", "report_template.md",
        "web/index.html", "web/styles.css", "web/manifest.json", "web/sw.js",
        "web/icons/icon-192.png", "web/icons/icon-512.png",
        "web/js/stats.js", "web/js/storage.js", "web/js/pointing.js",
        "web/js/fitts.js", "web/js/tracking.js", "web/js/tasks.js", "web/js/main.js",
        "analysis/requirements.txt", "analysis/src/preprocess.py", "analysis/src/features.py",
        "analysis/src/model.py", "analysis/src/plots.py", "analysis/src/run_all.py",
        "scripts/generate_synthetic.py",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    check("交付文件齐全", not missing, f"缺失: {missing}" if missing else f"{len(required)} 个文件")

    # 2. 离线约束与危险 API
    frontend = [ROOT / "index.html"] + sorted((ROOT / "web").rglob("*.js")) + [ROOT / "web/index.html"]
    patterns = {
        "外部 URL": re.compile(r"https?://", re.I),
        "fetch": re.compile(r"\bfetch\s*\("),
        "XHR": re.compile(r"XMLHttpRequest"),
        "WebSocket": re.compile(r"\bWebSocket\b"),
        "setTimeout": re.compile(r"\bsetTimeout\s*\("),
        "setInterval": re.compile(r"\bsetInterval\s*\("),
        "eval": re.compile(r"\beval\s*\("),
        "new Function": re.compile(r"\bnew\s+Function\s*\("),
    }
    hits = []
    for path in frontend:
        body = text(path)
        for label, pattern in patterns.items():
            if pattern.search(body):
                hits.append(f"{path.relative_to(ROOT)}:{label}")
    check("前端离线约束（无外链/网络/定时器/eval）", not hits, ", ".join(hits) if hits else "扫描通过")

    # 3. HTML 本地资源存在
    attr = re.compile(r'(?:src|href)="([^"]+)"')
    broken = []
    for html in (ROOT / "index.html", ROOT / "web/index.html"):
        for ref in attr.findall(text(html)):
            if ref.startswith(("data:", "#", "mailto:")):
                continue
            target = (html.parent / ref).resolve()
            if not target.exists():
                broken.append(f"{html.relative_to(ROOT)} -> {ref}")
    check("HTML 本地资源存在", not broken, ", ".join(broken) if broken else "链接全部有效")

    # 3.5 PWA（离线实验）约束：manifest 有效、图标存在、SW 为同源 cache-first。
    sw_path = ROOT / "web" / "sw.js"
    sw_body = sw_path.read_text(encoding="utf-8") if sw_path.is_file() else ""
    sw_problems = []
    if re.search(r"https?://", sw_body, re.I):
        sw_problems.append("SW 含外部 URL")
    if not re.search(r"var\s+CACHE\s*=\s*'mcp-web-v\d+'", sw_body):
        sw_problems.append("SW 缺少版本化缓存常量 CACHE")
    if "caches.match" not in sw_body:
        sw_problems.append("SW 未使用 cache-first（caches.match）")
    if re.search(r"\beval\s*\(|\bsetTimeout\s*\(|\bsetInterval\s*\(", sw_body):
        sw_problems.append("SW 含定时器/eval")
    check("Service Worker 离线约束（同源 cache-first/版本化缓存）", not sw_problems,
          ", ".join(sw_problems) if sw_problems else "约束满足")

    manifest_ok = False
    manifest_detail = "manifest.json 缺失或无效"
    try:
        manifest = json.loads((ROOT / "web" / "manifest.json").read_text(encoding="utf-8"))
        icons = manifest.get("icons", [])
        icons_exist = all((ROOT / "web" / icon.get("src", "")).is_file() for icon in icons)
        if manifest.get("name") and manifest.get("start_url") and icons and icons_exist:
            manifest_ok = True
            manifest_detail = f"{len(icons)} 个图标就绪"
        elif not icons_exist:
            manifest_detail = "manifest 引用的图标文件缺失"
    except (OSError, ValueError) as exc:
        manifest_detail = f"JSON 解析失败: {exc}"
    check("PWA manifest 有效且图标就绪", manifest_ok, manifest_detail)

    index_html = text(ROOT / "web" / "index.html")
    check("实验端挂载 manifest 并注册 SW",
          'rel="manifest"' in index_html
          and "serviceWorker" in text(ROOT / "web" / "js" / "main.js"),
          "manifest link + serviceWorker 注册")

    # 4. 数据表头与来源
    expected = {
        "session_meta.csv": [
            "subject_id", "session_id", "started_at", "screen_w", "screen_h", "dpr",
            "refresh_hz", "input_device", "browser", "kss", "sleep_hours",
            "caffeine_mg", "data_version", "data_source",
        ],
        "trials.csv": [
            "subject_id", "session_id", "task", "trial_index", "stimulus_type",
            "is_practice", "delay_ms", "rt_ms", "correct", "premature", "miss",
            "data_source", "timestamp",
        ],
        "clicks.csv": [
            "subject_id", "session_id", "task", "trial_index", "condition",
            "target_x", "target_y", "target_r", "click_x", "click_y",
            "offset_x", "offset_y", "hit", "rt_ms", "movement_time_ms",
            "path_length_px", "data_source",
        ],
        "trajectories.csv": [
            "subject_id", "session_id", "task", "trial_index", "sample_index",
            "t_ms", "x", "y", "data_source",
        ],
    }
    data_dir = ROOT / "data"
    rows_by_table: dict[str, list[dict[str, str]]] = {}
    header_problems = []
    for name, columns in expected.items():
        path = data_dir / name
        if not path.is_file():
            header_problems.append(f"{name}: 文件缺失")
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            rows_by_table[name] = rows
            if reader.fieldnames != columns:
                header_problems.append(f"{name}: 表头不一致")
    check("四张 CSV 表头一致", not header_problems, ", ".join(header_problems) if header_problems else "表头通过")

    sources = {row.get("data_source") for rows in rows_by_table.values() for row in rows}
    check("默认数据全部为 synthetic", sources == {"synthetic"}, f"data_source={sorted(sources)}")
    versions = {row.get("data_version") for row in rows_by_table.get("session_meta.csv", [])}
    check("data_version = 1.5", versions == {"1.5"}, f"data_version={sorted(versions)}")

    counts = {name: len(rows) for name, rows in rows_by_table.items()}
    check(
        "数据规模符合 24 人默认队列",
        counts.get("session_meta.csv") == 24 and counts.get("trials.csv", 0) >= 150
        and counts.get("clicks.csv", 0) >= 75,
        str(counts),
    )

    # 5. 图表 300 dpi
    figures = sorted((ROOT / "analysis/figures").glob("fig*.png"))
    dpi_values = {path.name: png_dpi(path) for path in figures}
    bad_dpi = {name: dpi for name, dpi in dpi_values.items() if dpi != 300}
    check("10 张图存在且为 300 dpi", len(figures) == 10 and not bad_dpi,
          f"{len(figures)} 张; 异常={bad_dpi}" if bad_dpi else f"{len(figures)} 张均为 300 dpi")

    # 6. 分析结果
    summary_path = ROOT / "analysis/results/model_summary.json"
    if summary_path.is_file():
        summary = json.loads(text(summary_path))
        features = summary.get("features", [])
        auc = summary.get("logistic", {}).get("auc")
        check("分析结果包含 21 个特征", len(features) == 21, f"features={len(features)}")
        check("Logistic AUC 在 0.65–0.95", isinstance(auc, (int, float)) and 0.65 <= auc <= 0.95, f"AUC={auc}")
    else:
        check("分析结果存在", False, "缺少 model_summary.json")

    # 7. 前端安全实现
    storage = text(ROOT / "web/js/storage.js")
    check("CSV 公式注入防护", "typeof value === 'string'" in storage and "/^[=+\\-@\\t\\r]/" in storage,
          "csvCell 已包含公式前缀防护")
    main_js = text(ROOT / "web/js/main.js")
    check("不保存完整 UA", "browser: Stats.browserLabel(device.browser)" in main_js,
          "session_meta.browser 使用内核标签")
    check("轨迹批量写入", "addTrajectories" in storage and "Storage.addTrajectories" in text(ROOT / "web/js/tasks.js"),
          "避免逐点重写 localStorage")
    check("页面隐藏/退出全屏中断任务", "visibilitychange" in text(ROOT / "web/js/tasks.js")
          and "fullscreenchange" in text(ROOT / "web/js/tasks.js"), "已绑定中断处理")

    # 8. 前端去重：共享 helper 只定义一次
    js_sources = {p.name: text(p) for p in sorted((ROOT / "web/js").glob("*.js"))}
    dup_helpers = {
        name: sorted(fname for fname, src in js_sources.items()
                     if f"function {name}(" in src)
        for name in ("requestFullscreen", "exitFullscreen")
    }
    single = all(len(files) == 1 for files in dup_helpers.values())
    check("全屏 helper 无跨文件重复", single,
          "; ".join(f"{name}: {files}" for name, files in dup_helpers.items()) if not single else "仅 main.js 定义")

    failures = [item for item in RESULTS if not item[0]]
    for ok, name, detail in RESULTS:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    print(f"\n{len(RESULTS) - len(failures)}/{len(RESULTS)} 项通过")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
