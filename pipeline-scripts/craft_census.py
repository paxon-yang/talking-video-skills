#!/usr/bin/env python3
"""成片剪辑与画面处理普查（对照 references/xiaolin-craft.md 第 1 节的合格线）。

用法:
  python3 craft_census.py 成片.mp4 [更多分段.mp4 ...] [--treat] [--crop 0.2,0.62] [--json out.json]

输出：刀数/分钟、镜头时长中位数、不足 1 秒占比、快切串、每 10 秒刀数起伏、每 5 秒刀数串、
叠化/分钟、静止帧占比；加 --treat 再输出亮度、亮部 P95、动态范围、饱和度（每秒取 1 帧）。
--crop 只量画面的一段高度（竖屏版式量内容窗时用，例如 0.2,0.62）。
依赖：ffmpeg、numpy、opencv-python。
"""
import argparse, json, subprocess, numpy as np, cv2

W, H = 192, 108  # 普查分辨率（只看结构，够用）

def read_frames(paths, w, h, fps=30):
    for p in paths:
        cmd = ['ffmpeg', '-loglevel', 'error', '-i', p, '-vf', f'scale={w}:{h}', '-r', str(fps),
               '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-']
        pr = subprocess.Popen(cmd, stdout=subprocess.PIPE)
        n = w * h * 3
        while True:
            b = pr.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)

def cut_stats(paths):
    F = [f.astype(np.int16) for f in read_frames(paths, W, H)]
    N = len(F)
    d = np.zeros(N)
    for i in range(1, N):
        d[i] = np.abs(F[i] - F[i - 1]).mean()
    cuts = []
    for i in range(2, N - 2):
        nb = np.median(np.r_[d[max(1, i - 6):i - 1], d[i + 2:i + 7]])
        if d[i] > 18 and d[i] > 3 * nb + 4 and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            cuts.append(i)
    diss, i = [], 1
    while i < N - 1:
        if 4 < d[i] < 18:
            j = i
            while j < N - 1 and 4 < d[j + 1] < 18:
                j += 1
            if j - i + 1 >= 3:
                a, b = F[i - 1], F[j]
                tot = np.abs(b - a).mean()
                if tot > 25:
                    m = F[(i + j) // 2]
                    if np.abs(m - (a + b) / 2).mean() < tot * 0.35:
                        diss.append((i - 1, j))
            i = j + 1
        else:
            i += 1
    mins = N / 1800
    L = np.diff([0] + cuts + [N]) / 30
    runs, r = [], 0
    for x in list(L) + [9]:
        if x < 1:
            r += 1
        else:
            if r >= 3:
                runs.append(r)
            r = 0
    w10 = [sum(1 for c in cuts if s <= c < s + 300) for s in range(0, max(1, N - 300), 300)]
    w5 = [sum(1 for c in cuts if s <= c < s + 150) for s in range(0, max(1, N - 150), 150)]
    return dict(
        seconds=round(N / 30, 1), cuts_per_min=round(len(cuts) / mins, 1),
        shot_median_s=round(float(np.median(L)), 2), under_1s_pct=round(float(np.mean(L < 1) * 100)),
        fast_runs_per_min=round(len(runs) / mins, 2), fast_run_len=round(float(np.mean(runs)), 1) if runs else 0,
        cuts_per_10s_std=round(float(np.std(w10)), 2), cuts_per_10s_min=int(min(w10)), cuts_per_10s_max=int(max(w10)),
        cuts_per_5s=''.join(str(min(x, 9)) for x in w5),
        dissolves_per_min=round(len(diss) / mins, 2), dissolve_at_s=[round(a / 30, 1) for a, _ in diss],
        still_pct=round(float((d[1:] < 1.2).mean() * 100)),
    )

def treat_stats(paths, crop):
    R = []
    for p in paths:
        cap = cv2.VideoCapture(p)
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for f in range(0, n, int(round(fps))):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, fr = cap.read()
            if not ok:
                break
            h = fr.shape[0]
            fr = fr[int(h * crop[0]):int(h * crop[1])]
            fr = cv2.resize(fr, (320, max(1, int(320 * fr.shape[0] / fr.shape[1]))))
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)
            s = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)[..., 1].mean()
            p5, p95 = np.percentile(g, [5, 95])
            R.append((g.mean(), p95, p95 - p5, p5, s))
    m = np.array(R).mean(0)
    return dict(luma=round(float(m[0])), highlight_p95=round(float(m[1])), range_p95_p5=round(float(m[2])),
                shadow_p5=round(float(m[3])), saturation=round(float(m[4])))

LINES = dict(cuts_per_min=(18, 32), shot_median_s=(1.4, 2.3), under_1s_pct=(None, 25), fast_runs_per_min=(None, 1.0),
             cuts_per_10s_std=(2.0, None), dissolves_per_min=(None, 1.5), still_pct=(60, None),
             luma=(95, None), highlight_p95=(185, None), range_p95_p5=(155, None), saturation=(None, 70))

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('videos', nargs='+')
    ap.add_argument('--treat', action='store_true')
    ap.add_argument('--crop', default='0,1')
    ap.add_argument('--json')
    a = ap.parse_args()
    out = cut_stats(a.videos)
    if a.treat:
        out.update(treat_stats(a.videos, [float(x) for x in a.crop.split(',')]))
    for k, v in out.items():
        lo, hi = LINES.get(k, (None, None))
        flag = ''
        if isinstance(v, (int, float)) and k in LINES:
            flag = '  ✓' if (lo is None or v >= lo) and (hi is None or v <= hi) else '  ✗ 不达标'
        print(f'{k:20s} {v}{flag}')
    print('（亮度合格线 95 针对白天题材；夜景、太空题材放宽到 75，见 xiaolin-craft.md 第 5 节）')
    if a.json:
        json.dump(out, open(a.json, 'w'), ensure_ascii=False, indent=1)
