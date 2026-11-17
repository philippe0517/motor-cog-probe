# 最终数据与分析自检

运行日期：2026-11-17

总检查：60；通过：60；失败：0

| 检查 | 结果 | 详情 |
|---|---|---|
| session_meta 24 人 | PASS | 24 |
| session_meta 唯一 subject | PASS |  |
| session_meta 全 synthetic | PASS | {'synthetic'} |
| session_meta 版本 1.4 | PASS | {1.4} |
| session_meta 浏览器 Chromium | PASS | {'Chromium'} |
| 分组 12/12 | PASS | 12 |
| trials 3864 行 | PASS | 3864 |
| trials 每被试 161 行 | PASS | [161] |
| trials 任务计数 | PASS | {'calibration': 120, 'fitts': 1080, 'gonogo': 1080, 'pointing': 720, 'srt': 840, 'tracking': 24} |
| Fitts 正式 40 / 练习 5 | PASS |  |
| GNG 正式 28 Go / 12 No-Go | PASS |  |
| SRT 正式 30 / 练习 5 | PASS |  |
| 指向正式 25 / 练习 5 | PASS |  |
| trials 全 synthetic | PASS |  |
| tracking 正式 1 条/人 | PASS |  |
| clicks 1920 行 | PASS | 1920 |
| clicks 每被试 80 行 | PASS | [80] |
| clicks 任务计数 | PASS | {'calibration': 120, 'fitts': 1080, 'pointing': 720} |
| Fitts 条件四类 | PASS | {'A600_W80', 'A600_W40', 'A300_W80', 'A300_W40'} |
| Fitts 每条件正式 240 总 | PASS | {'A300_W40': 240, 'A300_W80': 240, 'A600_W40': 240, 'A600_W80': 240} |
| Fitts 目标半径 20/40 | PASS | {40.0, 20.0} |
| Fitts 命中率 0.9–1.0 | PASS | 1.0 |
| click 偏移范围合理 | PASS | (np.float64(32.07), np.float64(33.19)) |
| trajectories 106608 行 | PASS | 106608 |
| 轨迹任务计数 | PASS | {'fitts': 21600, 'pointing': 12960, 'tracking': 36024, 'tracking_target': 36024} |
| 轨迹全 synthetic | PASS |  |
| 追踪每被试 1501 点 | PASS |  |
| 追踪目标每被试 1501 点 | PASS |  |
| 轨迹时间非负 | PASS |  |
| 轨迹坐标有限 | PASS |  |
| features 24 行 | PASS | 24 |
| features 21 列 | PASS | ['n_valid', 'rt_median', 'rt_mean', 'rt_sd', 'rt_cv', 'omission_rate', 'commission_rate', 'fatigue_slope', 'practice_slope', 'hit_rate', 'bias_mag', 'bias_angle_deg', 'radial_rms', 'fitts_tp', 'fitts_r2', 'path_efficiency', 'peak_velocity', 'reversals', 'jerk_rms', 'tracking_in_target', 'tracking_lag_ms'] |
| features 无缺失 | PASS |  |
| Fitts TP 2–8 | PASS | (np.float64(5.783802984390075), np.float64(6.4573439111357915)) |
| 追踪在目标内 0–1 | PASS |  |
| 特征均为有限值 | PASS |  |
| 模型 24 人 | PASS |  |
| 模型 LOO | PASS |  |
| 模型 21 特征 | PASS |  |
| Logistic AUC 0.65–0.90 | PASS | 0.888888888888889 |
| RF AUC 0.65–0.90 | PASS | 0.8819444444444443 |
| 置换 200 次 p<0.05 | PASS | {'n': 200, 'p_value': 0.004975124378109453, 'null_auc_mean': 0.4930902777777777} |
| Bootstrap 1000 次 | PASS | {'n': 1000, 'auc_ci95': [0.7271266233766234, 1.0]} |
| ROC 点数一致 | PASS |  |
| fig01_rt_boxplot.png 300dpi | PASS | (299.9994, 299.9994) |
| fig02_rt_curve.png 300dpi | PASS | (299.9994, 299.9994) |
| fig03_roc.png 300dpi | PASS | (299.9994, 299.9994) |
| fig04_feature_correlation.png 300dpi | PASS | (299.9994, 299.9994) |
| fig05_pointing_scatter.png 300dpi | PASS | (299.9994, 299.9994) |
| fig06_pointing_kde.png 300dpi | PASS | (299.9994, 299.9994) |
| fig07_fitts_mtid.png 300dpi | PASS | (299.9994, 299.9994) |
| fig08_trajectories.png 300dpi | PASS | (299.9994, 299.9994) |
| fig09_tracking_error.png 300dpi | PASS | (299.9994, 299.9994) |
| fig10_radar.png 300dpi | PASS | (299.9994, 299.9994) |
| HTML 引用 7 个脚本 | PASS |  |
| web 无 fetch/XHR | PASS |  |
| web 无 setTimeout/setInterval | PASS |  |
| web 无 http 外链 | PASS |  |
| web 无 WebSocket | PASS |  |
| web 数据版本 1.4 | PASS |  |
