# ERROR_LOG.md — 从错误里学到了什么

> 项目：认知—运动行为量化原型（motor-cog-probe）
> 原则：不记录所有错误，只记录有学习价值的；每条按五问展开（What happened / First thought / Real cause / Fix / What I learned）。

## E1 · 30 秒追踪任务结束时页面卡死

- **What happened?** 追踪任务结束（或指向/Fitts 连续点击多个试次）时，页面明显卡顿，最坏情况几十秒无响应。
- **What did we first think was wrong?** 一开始以为是 Canvas 绘制太慢，或手机性能不够。
- **What was the real cause?** 轨迹是"每采一个点就调一次 `addTrajectory`"，而它每次都读取整张轨迹表、追加一行、再整体序列化写回 `localStorage`——30 秒上千个点就是数千次全表序列化，O(n²)。
- **How was it fixed?** 新增 `Storage.addTrajectories(rows)` 批量写入：指向/Fitts 按试次一次写入，追踪在结束时一次性写入全部轨迹。
- **What did I learn?** "能跑"不等于"能撑住真实数据量"；存储 IO 的粒度要按写入批次设计，而不是按最小事件设计。任何"每次都全量重写"的持久化都要先问数据会不会线性增长。

## E2 · Fitts 目标在窄窗口里跑到屏幕外

- **What happened?** 窗口较窄或较矮时，Fitts 目标可能落到可视区域之外，产生"不可点击"的试次。
- **What did we first think was wrong?** 以为只要目标坐标计算没错就行，没意识到"计算正确"和"在当前窗口里可达"是两回事。
- **What was the real cause?** 目标角度固定在 5°–35°，振幅 A 固定 600px；窗口变小后这个几何关系直接越界。
- **How was it fixed?** 新增 `fittsCandidates()`：在 5°–65° 内搜索仍能保持振幅 A 且落在安全区域内的目标；确实放不下时提示扩大窗口，不写入无效试次。
- **What did I learn?** 涉及屏幕几何的功能，验收必须包含"最小窗口"这种极端输入（对应课程里"自己尝试极端情况"）；固定参数要问一句"在所有允许的窗口尺寸下都成立吗"。

## E3 · 导出 CSV 存在公式注入风险

- **What happened?** 审计发现：被试编号等字符串若以 `= + - @` 开头，导出 CSV 被 Excel 打开时会被当公式执行。
- **What did we first think was wrong?** 以为 CSV 只是文本，能保存就能打开，没有意识到它也是 Excel 的"输入"。
- **What was the real cause?** `csvCell` 对字符串字段没有做公式前缀防护；用户输入的"被试编号"是不可信输入。
- **How was it fixed?** 字符串字段加 `'` 前缀；数值字段保持原样以免破坏负数列（如 `offset_x`）。
- **What did I learn?** 用户输入永远不可信，"导出文件"也是攻击面；防护时还要注意不要误伤合法数据（负数）——修复本身也要有验收标准。

## E4 · 双击把第二次点击记成 ~0 ms 反应

- **What happened?** 指向任务里手快双击时，下一个试次会出现约 0 ms 的反应时数据。
- **What did we first think was wrong?** 以为是被试反应真的极快，或者计时器出 bug。
- **What was the real cause?** 点击后立即出现下一个目标，双击的第二次点击被当成了新试次的第一次响应。
- **How was it fixed?** 目标出现后 100 ms 内的点击直接忽略，不写入数据。
- **What did I learn?** 行为数据里"干净的数据"比"多的数据"重要；对输入做掩码窗口是实验软件的基本卫生。看到异常值先想采集环节，再想分析环节。

## E5 · 远程初始化 rebase 方向用反，README 被覆盖

- **What happened?** 把本地仓库推到新建的 GitHub 远程时做 rebase，解决冲突选 `--ours` 后，README 只剩 1 行模板内容。
- **What did we first think was wrong?** 以为合并冲突随便选一边影响不大，事后还能找回。
- **What was the real cause?** rebase 时 `--ours/--theirs` 的指向与我直觉相反（rebase 中 `ours` 是被变基到的目标分支），结果选到了远程的模板版本。
- **How was it fixed?** 从 rebase 前的 v2.2 提交树按原字节恢复完整 README（96c649d）；此后执行"危险 git 操作前先确认方向"。
- **What did I learn?** Never let large changes happen without a way back——tag（v2.2）正是救命的回退点；对 rebase 这类改写历史的操作，`ours/theirs` 不能凭直觉，要查文档确认。

## E6 · CI 依赖版本写错导致流水线首跑失败

- **What happened?** CI 工作流首次运行，Install dependencies 步骤失败。
- **What did we first think was wrong?** 以为是网络问题或 PyPI 超时。
- **What was the real cause?** `requirements-dev.txt` 里写了 `py-mini-racer>=0.12`，而该包最新发行版是 0.6.0——这个版本号根本不存在。
- **How was it fixed?** 改为 `>=0.6.0` 并核对发行版列表（3af5f6e）。
- **What did I learn?** "没验证过的依赖约束"本身就是 bug；CI 的价值正是在离线开发遗漏的地方兜底——首跑失败反而证明它接上了。

## E7 · 历史测试数字无法复跑，文档可信度存疑

- **What happened?** 文档里写着 2026-11-17 的 E2E 99/99、自检 60/60，但仓库里没有对应脚本，任何人（包括两周后的我）都无法重新验证。
- **What did we first think was wrong?** 以为"记录了数字"就等于"留下了证据"。
- **What was the real cause?** 当时跑测试的脚本与证据目录没有随仓库分发，数字成了孤证。
- **How was it fixed?** 在文档中把历史数字明确标注"原始脚本未随仓库分发，待复核，不作为本次实测结果"；新增可重复执行的 `scripts/selfcheck.py`（14→18 项）作为替代质量门。
- **What did I learn?** 自动化验证的价值在于"可重复"——不能复跑的数字在报告里只是修辞；给数字注明适用范围和证据位置，是基本的研究诚信。
