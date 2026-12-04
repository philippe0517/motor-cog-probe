# PLAN.md — How are we going to build it?

> 项目：认知—运动行为量化原型（motor-cog-probe）
> 原则：一次只做一个 Phase；上一阶段未验收通过，不进入下一阶段（Do not move to the next phase until the current phase works）。
> 每个 Phase 至少一个 Human-only Gate（必须本人亲手完成的动作）。

## Phase 0 — DISCOVER / DISCUSS / RESEARCH：想清楚再动手

- **Goal**：回答五个问题（Who / What problem / Core feature / Smallest useful version / What can wait），确定"浏览器端行为实验 + 本机数据 + 可复现分析"这个选题边界。
- **Tasks**：与 AI 以产品经理/需求分析师角色对话，逐项确认用户、场景、数据保存方式、是否登录、手机还是电脑、第一版范围、成功标准；检索已有行为实验方案（Fitts 定律、Go/No-Go、Dinges & Powell PVT、KSS）确认方法来源。
- **Acceptance Criteria**：PROJECT_SCOPE.md 全部 8 项内容填实；五个问题都能一句话答清；明确 Non-goals（不做医疗、不做登录、不做云端）。
- **How AI will test it**：AI 复查 scope 文档是否每项都有具体、可检验的表述，指出含糊项。
- **How the student will check it**：本人通读 scope，确认每一项都是自己的真实意图（尤其 Non-goals 和隐私边界），不是 AI 替我做的默认决定。
- **Exit condition**：scope 文档本人签字认可后才允许写第一行代码。

## Phase 1 — MVP 实验端（六任务可跑、数据可导出）

- **Goal**：最小可用版本——在浏览器里完整跑通六任务（SRT、Go/No-Go、指向、Fitts、追踪）并导出四张 CSV。
- **Tasks**：`web/index.html`、`web/js/{main,tasks,storage,pointing,fitts,tracking,stats}.js`；任务序列/练习/校准；`requestAnimationFrame`+`performance.now()` 计时；`localStorage` 存储；结果页可视化；CSV 导出。
- **Acceptance Criteria**：file:// 双击即可实验全程无报错；刷新页面数据仍在；导出的 4 张 CSV 表头与 `data_version` 正确；任务中途刷新不产生脏数据。
- **How AI will test it**：语法解析全部 JS；静态检查无外链/无 `fetch`/无 `setTimeout` 计时；数据表结构自检。
- **How the student will check it**（Human-only Gate）：本人用鼠标/触屏完整做一遍全部任务，用 Excel 打开导出 CSV 逐列核对；在手机上试一次完整流程。
- **Exit condition**：本人亲手跑通并核对过导出文件。

## Phase 2 — 数据管线与可复现分析

- **Goal**：让"采集→分析→图表→报告"全自动可复现。
- **Tasks**：`scripts/generate_synthetic.py`（24 人合成队列，seed=42）；`analysis/src/{preprocess,features,model,plots,run_all}.py`；21 项特征；LOO + 置换检验 + bootstrap；10 张 300 dpi 图；`final_report.md` 与 `report_template.md`。
- **Acceptance Criteria**：三条命令复现全部结果；两次独立生成 CSV 的 SHA-256 完全一致；图表全部 300 dpi；报告不含任何医学结论。
- **How AI will test it**：重跑 run_all 核对指标范围；核对随机种子与 SHA-256；检查图 dpi。
- **How the student will check it**（Human-only Gate）：本人逐张查看 10 张图是否合理可读（坐标轴、图例、中文显示），逐段审读报告措辞是否越界成"诊断/筛查"。
- **Exit condition**：本人认可图表与报告措辞后进入下一阶段。

## Phase 3 — 安全加固与正确性修复（v1.5）

- **Goal**：按审计清单修复 6 类安全/可靠性问题与 5 类正确性/性能问题，并让修复可被自动检查。
- **Tasks**：CSV 公式注入防护；轨迹按试次批量写入（消除 O(n²)）；Fitts 目标 5°–65° 安全区搜索；双击误采抑制；后台/全屏中断保护；单条件 R² NaN 修复；存储失败告警；内核标签替代完整 UA；`scripts/selfcheck.py` 14 项自检。
- **Acceptance Criteria**：selfcheck 14/14 通过；分析结果与修复前一致；每个修复在审计报告中有"位置→问题→修复"记录。
- **How AI will test it**：selfcheck 全项跑通；JS 语法解析；重跑分析管线比对输出。
- **How the student will check it**（Human-only Gate）：本人制造一次"窗口很窄"和"切后台"场景，亲眼确认 Fitts 目标不再越界、切后台会中断任务且数据不脏。
- **Exit condition**：自检全过 + 本人验收通过，才进入界面重构。

## Phase 4 — 界面 v2 与测试扩充（v2.0 / 简洁化清理）

- **Goal**：把界面重做为统一的视觉方案，同时用测试锁住"重构不改行为"。
- **Tasks**：Obsidian Lab 视觉（深空面板、仪器网格底纹、翡翠色强调）；全屏 helper 去重为共享 `global.UI`；新增单元测试 14 项与前端逻辑测试 11 项；同步全部文档数字。
- **Acceptance Criteria**：全部元素 id 与数据格式不变；四套测试（selfcheck 15 / 单元 14 / 前端 11 / 结果页 console 零错误）全过；无动画、零外部资源。
- **How AI will test it**：测试脚本全量执行；diff 范围审查确认只动样式与 helper。
- **How the student will check it**（Human-only Gate）：本人新旧界面各跑一遍任务，确认交互手感与数据一致性；检查手机端布局。
- **Exit condition**：测试全绿 + 本人对比验收通过。

## Phase 5 — 功能扩展、移动端与发布上线（v2.1 / v2.2）

- **Goal**：扩展两项认知任务（Stroop、2-back）、补移动端适配、加附属展示页，最终以 PWA + CI 形态发布到公网。
- **Tasks**：Stroop（30 正式）与 2-back（24 正式）接入任务序列/准备页/进度/结果页；≤480px 竖屏断点、16px 输入防缩放、`touch-action`、`100dvh` 与安全区；`portfolio/`、`simulator/`、dashboard；`manifest.json`+`sw.js`（cache-first、版本化缓存）；`test_showcase.py` 11 项；GitHub Actions CI（Python 3.12/3.13 矩阵）；GitHub Pages 部署。
- **Acceptance Criteria**：新任务沿用 trials.csv 列结构；手机上能完整做实验；SW 安装后离线可跑；CI 四套质量门全绿；公网链接 `https://philippe0517.github.io/motor-cog-probe/` 可访问。
- **How AI will test it**：selfcheck 扩至 18 项（含 SW 约束、manifest 有效性、注册挂载）；展示页测试 11 项；CI 全矩阵通过；部署后再次全量自检。
- **How the student will check it**（Human-only Gate）：本人把 PWA 安装到桌面/手机主屏，断网后完整做一次实验；本人用手机完整走一遍发布与浏览（PPT 要求的手机验收）；访问公网链接确认与本地行为一致。
- **Exit condition**：公网可访问 + 离线可用 + 四套质量门全绿 → 项目进入 RECORD & ITERATE（提交报告与记录）。
