"""Generate a reproducible synthetic cohort for the analysis pipeline.

All rows are marked data_source=synthetic. This is not human data.
The fixed default seed makes two runs byte-identical except for the generated
started_at timestamps (which are deterministic too).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TARGET_RADIUS = 30.0
FITTS_CONDITIONS = [
    ("A300_W40", 300, 40),
    ("A300_W80", 300, 80),
    ("A600_W40", 600, 40),
    ("A600_W80", 600, 80),
]
SCREEN_W = 1920
SCREEN_H = 1080
BASE_DATE = "2026-01-05T09:00:00+08:00"


def ex_gaussian(rng, mu, sigma=30.0, tau=80.0):
    return max(100.0, rng.normal(mu, sigma) + rng.exponential(tau))


def add_trial(trials, base, task, index, stimulus, practice, rt, correct, delay, timestamp,
              premature=0, miss=0):
    trials.append({
        "subject_id": base["subject_id"],
        "session_id": base["session_id"],
        "task": task,
        "trial_index": index,
        "stimulus_type": stimulus,
        "is_practice": 1 if practice else 0,
        "delay_ms": delay,
        "rt_ms": "" if rt is None else round(float(rt), 2),
        "correct": int(correct),
        "premature": int(premature),
        "miss": int(miss),
        "data_source": "synthetic",
        "timestamp": timestamp,
    })


def make_session(subject_index, group, effect_size, rng):
    subject_id = f"SYN-{subject_index:03d}"
    session_id = f"S-SYN-{subject_index:03d}-{group}"
    fatigue = group == "fatigue"
    kss = int(rng.integers(7, 10)) if fatigue else int(rng.integers(2, 6))
    sleep = round(float(rng.uniform(4.8, 6.4)) if fatigue else float(rng.uniform(7.0, 8.5)), 1)
    caffeine = int(rng.choice([0, 40, 80, 120]))
    started = pd.Timestamp(BASE_DATE) + pd.Timedelta(minutes=subject_index * 47)
    return {
        "subject_id": subject_id,
        "session_id": session_id,
        "started_at": started.isoformat(),
        "screen_w": SCREEN_W,
        "screen_h": SCREEN_H,
        "dpr": 1,
        "refresh_hz": 60,
        "input_device": "mouse",
        "browser": "Chromium 内核",
        "kss": kss,
        "sleep_hours": sleep,
        "caffeine_mg": caffeine,
        "data_version": "1.5",
        "data_source": "synthetic",
    }, started, fatigue, kss, sleep


def make_subject(subject_index, group, effect_size, rng):
    meta, started, fatigue, kss, sleep = make_session(subject_index, group, effect_size, rng)
    base = {"subject_id": meta["subject_id"], "session_id": meta["session_id"]}
    trials = []
    clicks = []
    trajectories = []
    base_rt = float(rng.normal(320, 40))
    fatigue_mult = 1.0 + (0.12 if fatigue else 0.03) * effect_size
    clock = 0

    def ts(seconds):
        return (started + pd.Timedelta(seconds=round(seconds, 2))).isoformat()

    # Calibration: five target clicks.
    for i in range(1, 6):
        clock += 2
        add_trial(trials, base, "calibration", i, "target", True, 50 + i, 1, 0, ts(clock))
        clicks.append({
            **base, "task": "calibration", "trial_index": i, "condition": "calibration",
            "target_x": 960.0, "target_y": 540.0, "target_r": 30.0,
            "click_x": 960.0, "click_y": 540.0, "offset_x": 0.0, "offset_y": 0.0,
            "hit": 1, "rt_ms": 50 + i, "movement_time_ms": 50 + i,
            "path_length_px": 0.0, "data_source": "synthetic"
        })

    # SRT: 5 practice + 30 formal.
    srt_rt_values = []
    for i in range(1, 36):
        practice = i <= 5
        rt = ex_gaussian(rng, base_rt)
        if i <= 10:
            rt *= 0.85
        if not practice:
            formal_index = i - 5
            if formal_index > 20:
                rt *= fatigue_mult
        if rng.random() < 0.02:
            rt = 50.0
        srt_rt_values.append(rt)
        clock += 2.5
        add_trial(trials, base, "srt", i, "go", practice, rt, 1, int(rng.integers(800, 2001)), ts(clock))

    # Go/No-Go: 3/2 practice, 28/12 formal.
    gng_types = ["go", "go", "go", "nogo", "nogo"]
    formal_types = ["go"] * 28 + ["nogo"] * 12
    rng.shuffle(formal_types)
    all_types = gng_types + formal_types
    commission_p = 0.08 + (0.10 * effect_size if fatigue else 0.0)
    miss_p = 0.02 + (0.02 * effect_size if fatigue else 0.0)
    for i, stim in enumerate(all_types, start=1):
        practice = i <= 5
        rt = None
        correct = 1
        premature = 0
        miss = 0
        if stim == "go":
            if rng.random() < miss_p:
                rt = None
                correct = 0
                miss = 1
            else:
                rt = ex_gaussian(rng, base_rt)
                if i <= 10:
                    rt *= 0.85
                if not practice and i - 5 > 20:
                    rt *= fatigue_mult
                if rng.random() < 0.02:
                    rt = 50.0
        else:
            if rng.random() < commission_p:
                rt = ex_gaussian(rng, base_rt * 0.95)
                correct = 0
        clock += 2.6
        add_trial(trials, base, "gonogo", i, stim, practice, rt, correct,
                  int(rng.integers(800, 2001)), ts(clock), miss=miss)

    # Pointing: 5 practice + 25 formal, 60 px target.
    bias = np.array([1.0, 0.5]) + (np.array([3.0, -1.5]) * effect_size if fatigue else 0.0)
    noise_sd = 10.0 + (8.0 * effect_size if fatigue else 0.0)
    for i in range(1, 31):
        practice = i <= 5
        tx = float(rng.uniform(200, SCREEN_W - 200))
        ty = float(rng.uniform(200, SCREEN_H - 200))
        offset = rng.normal(bias, noise_sd, size=2)
        cx = tx + float(offset[0])
        cy = ty + float(offset[1])
        hit = int(np.hypot(offset[0], offset[1]) <= TARGET_RADIUS)
        rt = float(rng.uniform(520, 900))
        clock += 2.2
        add_trial(trials, base, "pointing", i, "target", practice, rt, hit, 0, ts(clock))
        clicks.append({
            **base, "task": "pointing", "trial_index": i, "condition": "pointing",
            "target_x": round(tx, 2), "target_y": round(ty, 2), "target_r": TARGET_RADIUS,
            "click_x": round(cx, 2), "click_y": round(cy, 2),
            "offset_x": round(float(offset[0]), 2), "offset_y": round(float(offset[1]), 2),
            "hit": hit, "rt_ms": round(rt, 2), "movement_time_ms": round(rt, 2),
            "path_length_px": round(float(np.hypot(offset[0], offset[1]) * rng.uniform(1.15, 1.45)), 2),
            "data_source": "synthetic"
        })
        # Synthetic trajectory from the screen center to the landing point.
        sx, sy = SCREEN_W / 2.0, SCREEN_H * 0.78
        for sample in range(18):
            f = sample / 17.0
            x = sx + (cx - sx) * f + rng.normal(0, 2.5)
            y = sy + (cy - sy) * f + rng.normal(0, 2.5)
            trajectories.append({
                **base, "task": "pointing", "trial_index": i, "sample_index": sample,
                "t_ms": round(rt * f), "x": round(float(x), 2), "y": round(float(y), 2),
                "data_source": "synthetic"
            })

    # Fitts: 5 practice + 10 per condition (40 formal).
    fitts_seq = []
    for name, A, W in FITTS_CONDITIONS:
        fitts_seq.extend([(name, A, W)] * 10)
    rng.shuffle(fitts_seq)
    practice_conditions = [FITTS_CONDITIONS[i] for i in [0, 1, 2, 3, 0]]
    all_fitts = practice_conditions + fitts_seq
    start_x, start_y = SCREEN_W / 2.0, SCREEN_H - 100.0
    for i, (name, A, W) in enumerate(all_fitts, start=1):
        practice = i <= 5
        id_value = float(np.log2(A / W + 1.0))
        mt = (180.0 + 110.0 * id_value) * rng.normal(1.0, 0.15)
        mt = max(100.0, mt)
        side = -1 if rng.random() < 0.5 else 1
        angle = np.deg2rad(rng.uniform(5, 35))
        tx = start_x + side * A * np.cos(angle)
        ty = start_y - A * np.sin(angle)
        cx = tx + rng.normal(0, 1.8)
        cy = ty + rng.normal(0, 1.8)
        hit = int(np.hypot(cx - tx, cy - ty) <= W / 2.0)
        clock += 2.4
        add_trial(trials, base, "fitts", i, "target", practice, mt, hit, 0, ts(clock))
        clicks.append({
            **base, "task": "fitts", "trial_index": i, "condition": name,
            "target_x": round(float(tx), 2), "target_y": round(float(ty), 2),
            "target_r": W / 2.0, "click_x": round(float(cx), 2), "click_y": round(float(cy), 2),
            "offset_x": round(float(cx - tx), 2), "offset_y": round(float(cy - ty), 2),
            "hit": hit, "rt_ms": round(mt, 2), "movement_time_ms": round(mt, 2),
            "path_length_px": round(float(A * rng.uniform(1.08, 1.35)), 2),
            "data_source": "synthetic"
        })
        for sample in range(20):
            f = sample / 19.0
            x = start_x + (cx - start_x) * f + rng.normal(0, 2.0)
            y = start_y + (cy - start_y) * f + rng.normal(0, 2.0)
            trajectories.append({
                **base, "task": "fitts", "trial_index": i, "sample_index": sample,
                "t_ms": round(mt * f), "x": round(float(x), 2), "y": round(float(y), 2),
                "data_source": "synthetic"
            })

    # Tracking: one 30 s Lissajous trial, 20 ms samples.
    tracking_error = 10.0 + (12.0 * effect_size if fatigue else 0.0)
    tracking_start = clock
    for sample in range(0, 1501):
        t_ms = sample * 20
        phase = 2 * np.pi * t_ms / 6000.0
        tx = SCREEN_W / 2.0 + 470 * np.sin(phase)
        ty = SCREEN_H / 2.0 + 260 * np.sin(2 * phase + np.pi / 3)
        cx = tx + rng.normal(0, tracking_error)
        cy = ty + rng.normal(0, tracking_error)
        for task, x, y in (("tracking", cx, cy), ("tracking_target", tx, ty)):
            trajectories.append({
                **base, "task": task, "trial_index": 1, "sample_index": sample,
                "t_ms": t_ms, "x": round(float(x), 2), "y": round(float(y), 2),
                "data_source": "synthetic"
            })
    clock = tracking_start + 30
    add_trial(trials, base, "tracking", 1, "tracking", False, None, 1, 0, ts(clock))
    return meta, trials, clicks, trajectories


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic cohort data.")
    parser.add_argument("--n-subjects", type=int, default=24)
    parser.add_argument("--effect-size", type=float, default=0.13)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", default="data")
    args = parser.parse_args()
    if args.n_subjects < 2:
        raise SystemExit("n-subjects must be >= 2")
    rng = np.random.default_rng(args.seed)
    groups = ["fatigue", "normal"] * (args.n_subjects // 2)
    if args.n_subjects % 2:
        groups.append("normal")
    rng.shuffle(groups)

    metas, trials, clicks, trajectories = [], [], [], []
    for index, group in enumerate(groups, start=1):
        meta, tr, cl, tj = make_subject(index, group, args.effect_size, rng)
        metas.append(meta)
        trials.extend(tr)
        clicks.extend(cl)
        trajectories.extend(tj)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    session_cols = ["subject_id", "session_id", "started_at", "screen_w", "screen_h", "dpr",
                    "refresh_hz", "input_device", "browser", "kss", "sleep_hours",
                    "caffeine_mg", "data_version", "data_source"]
    trial_cols = ["subject_id", "session_id", "task", "trial_index", "stimulus_type",
                  "is_practice", "delay_ms", "rt_ms", "correct", "premature", "miss",
                  "data_source", "timestamp"]
    click_cols = ["subject_id", "session_id", "task", "trial_index", "condition",
                  "target_x", "target_y", "target_r", "click_x", "click_y",
                  "offset_x", "offset_y", "hit", "rt_ms", "movement_time_ms",
                  "path_length_px", "data_source"]
    traj_cols = ["subject_id", "session_id", "task", "trial_index", "sample_index",
                 "t_ms", "x", "y", "data_source"]

    pd.DataFrame(metas, columns=session_cols).to_csv(out / "session_meta.csv", index=False, encoding="utf-8")
    pd.DataFrame(trials, columns=trial_cols).to_csv(out / "trials.csv", index=False, encoding="utf-8")
    pd.DataFrame(clicks, columns=click_cols).to_csv(out / "clicks.csv", index=False, encoding="utf-8")
    pd.DataFrame(trajectories, columns=traj_cols).to_csv(out / "trajectories.csv", index=False, encoding="utf-8")

    print(f"subjects={len(metas)} trials={len(trials)} clicks={len(clicks)} trajectories={len(trajectories)}")
    print(f"fatigue={groups.count('fatigue')} normal={groups.count('normal')} seed={args.seed}")
    print(f"output={out.resolve()}")


if __name__ == "__main__":
    main()
