# PROJECT_SCOPE.md — What are we building?

> 项目：认知—运动行为量化原型（motor-cog-probe）
> 定稿时间：2026-11（随版本演进更新）　·　文档用途：课程第二个自由项目（Vibe Coding）

## Project purpose（这个项目是做什么的）

在**零外部依赖的浏览器环境**中，提供一套可实际操作的认知—运动行为实验端（简单反应时、Go/No-Go 抑制控制、指向精度、Fitts 指向、连续追踪、Stroop 色词干扰、2-back 工作记忆），采集数据写入本机 `localStorage` 并导出四张 CSV；配套一套可复现的 Python 分析管线（预处理 → 21 项特征 → Logistic / RF 分类 → 10 张 300 dpi 图 → 交互仪表盘）。

这是**行为学与工程原型**，用于学习、方法演示与工程验证——**不是医疗器械**，不用于诊断、治疗、筛查或任何个体健康结论。

## Target users（谁会使用它）

1. 课程同学与老师：在浏览器里亲手完成一次行为实验，体验数据采集到分析报告的全链路。
2. 需要做实验预实验的学生研究者：零安装成本地在任意电脑/手机上跑一次行为学任务流程。
3. 对人机交互与行为测量感兴趣的学习者：用 simulator/ 页面直观理解 Fitts 定律与追踪任务。

## Core problem（它解决什么问题）

想跑一个认知—运动行为实验，通常要装专用实验软件、配在线平台或写后端；学生场景下门槛高、数据合规麻烦。本项目把实验端做成**单文件夹、无构建步骤、无 CDN、无上传**的纯前端页面：双击 HTML 就能做实验，数据只留在本机，导出 CSV 即可进入分析管线——"一个真实用户能用它解决一次真实的问题"。

## Core features（核心功能有哪些）

- 7 项认知—运动任务（SRT / Go-No-Go / 指向 / Fitts / 追踪 / Stroop / 2-back），任务序列、练习试次、校准与剔除规则完整；
- 结果页实时可视化 + 四表 CSV 导出（session_meta / trials / clicks / trajectories，`data_version=1.5`，`data_source` 区分 synthetic/real）；
- 合成数据生成器（`scripts/generate_synthetic.py`，seed=42，两次生成 SHA-256 一致）；
- Python 分析管线：预处理、21 项特征、LOO 交叉验证、置换检验、bootstrap CI、ROC、10 张 300 dpi 图；
- 结果仪表盘 `dashboard.html`（单文件、内嵌数据、零外部资源）；
- 附属页面：portfolio 作品集、simulator 教学模拟器、根入口页 6 卡片导航；
- PWA：`manifest.json` + `sw.js`（cache-first、版本化缓存、仅同源资产），可安装、可离线完整运行；
- 质量门：selfcheck 18 项 + 单元测试 14 项 + 前端逻辑测试 11 项 + 展示页测试 11 项，GitHub Actions CI 双版本矩阵。

## Non-goals（明确不做哪些事）

- **不做**任何临床/健康结论：不给疾病标签、不做疲劳诊断、不提供医学建议；
- **不做**登录、多用户、云端同步、数据库与通知推送；
- **不做**真实被试招募与采集管理（默认数据全部为合成数据）；
- **不做**移动端原生 App 与第三方框架/CDN/字体/图标库引入；
- **不做**针对测试集的调参与"模型分数"包装。

## Constraints（时间、平台、技术上的限制）

- 课程周期内单人完成，规模可控；
- 浏览器计时精度受刷新率、输入设备与指针事件合并影响（如实声明，不夸大）；
- 必须支持 `file://` 直接打开（因此不加 CSP meta、不依赖网络）；
- 手机与桌面都要可用（≤480px 断点、Pointer Events 触摸/鼠标共用一套代码）；
- 数据必须本机留存，不做任何上传。

## Technical choices（大致用什么技术来做）

- 前端：原生 HTML/CSS/JavaScript；`requestAnimationFrame` + `performance.now()` 计时；`pointermove` + `getCoalescedEvents()` 轨迹采样；`localStorage` 存储；Canvas 程序化绘制；
- 分析：Python（pandas / numpy / scikit-learn / matplotlib），固定随机种子；
- 版本与发布：Git（tag v1.5–v2.2）+ GitHub + GitHub Actions CI + GitHub Pages 部署。

## Success criteria（怎样算成功）

1. 一个真实用户在浏览器（桌面/手机）中完整跑通全部任务并导出 CSV；
2. 三条命令复现合成数据与分析结果（两次生成 SHA-256 一致）；
3. 全部质量门通过（selfcheck 18/18、单元 14/14、前端逻辑 11/11、展示页 11/11）；
4. 项目发布到公网可访问的链接（GitHub Pages），且 PWA 可安装、可离线运行；
5. 结果只作行为学描述，文档与页面不含任何医学宣称。
