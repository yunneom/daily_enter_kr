"""「20:00:00 정각 티켓팅 — 딱! 멈춰봐」 픽셀 아트 타이밍 게임 (2026-12-18).

레퍼런스: @pixelartkorea '붕어빵이 입에 닿는 순간 딱! 멈춰봐'(29.4만 조회) —
① 멈춘 '모든' 프레임에 기록(±ms)과 판정이 찍힘 → 캡처 = 기록 인증, 댓글 폭발
② 0ms 는 정확히 1프레임(30fps=33ms 간격)뿐 → 간신히 가능한 난이도
③ 저해상도 픽셀 장면 + 선명한 굵은 한글 텍스트

장면은 전부 코드로 그린 픽셀 그림(실존 인물 없음 — 실사 변형 금지 원칙). 텍스트는 고해상도로 위에 얹는다.
"""

import math
import random
import subprocess
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw

from make_engagement_cards import CANVAS, _font, _vs_fancy_text, _VS_GOLD_STOPS
from make_stopball import _heavy
from brand import handle_tag

FPS = 30
ACCEL = 1.3  # 시간 가속 지수 — 1.0 선형(쉬움) / 1.6 (너무 빠름) / 1.3 중간
LW, LH, SCALE = 216, 384, 5  # 저해상도 픽셀 캔버스 → ×5 = 1080x1920


def _px_scene(group: str) -> Image.Image:
    """정적 픽셀 배경 (공연장 밤 풍경 + 팬 캐릭터 + 응원봉 관객)."""
    im = Image.new("RGB", (LW, LH))
    d = ImageDraw.Draw(im)
    bands = [(14, 16, 44), (18, 20, 56), (24, 24, 70), (32, 28, 84), (42, 32, 96)]
    for i, c in enumerate(bands):  # 하늘 밴드
        d.rectangle([0, i * 50, LW, i * 50 + 50], fill=c)
    rng = random.Random(7)
    for _ in range(40):
        d.point((rng.randrange(LW), rng.randrange(200)), fill=(220, 220, 255))
    # 서치라이트
    for x0, col in ((60, (60, 50, 120)), (156, (70, 50, 110))):
        d.polygon([(x0, 250), (x0 - 40, 40), (x0 - 22, 40)], fill=col)
    # 공연장 돔
    d.rectangle([20, 238, 196, 318], fill=(70, 62, 110))
    d.ellipse([20, 210, 196, 268], fill=(84, 74, 130))
    d.rectangle([20, 239, 196, 246], fill=(96, 86, 146))
    for x in range(30, 190, 12):  # 창문 불빛
        for y in (256, 274, 292):
            d.rectangle([x, y, x + 6, y + 8], fill=(255, 214, 120) if (x + y) % 3 else (255, 160, 200))
    d.rectangle([62, 222, 154, 236], fill=(226, 54, 92))  # 간판 자리(글씨는 고해상도로)
    # 바닥 눈
    d.rectangle([0, 318, LW, LH], fill=(200, 210, 235))
    for x in range(0, LW, 6):
        d.point((x, 318 + (x * 7) % 5), fill=(235, 240, 255))
    # 관객 실루엣 + 응원봉
    rng = random.Random(3)
    for x in range(4, LW, 9):
        h = rng.randint(14, 20)
        d.rectangle([x, 318 - h, x + 6, 318], fill=(30, 26, 50))
        d.rectangle([x + 1, 318 - h - 5, x + 5, 318 - h], fill=(30, 26, 50))
        stick = rng.choice([(255, 90, 160), (120, 200, 255), (255, 230, 90)])
        d.rectangle([x + 6, 318 - h - 10, x + 7, 318 - h - 4], fill=stick)
    # 팬 캐릭터 (복셀풍) — 폰을 들고 대기
    cx, by = 150, 372
    d.rectangle([cx - 14, by - 46, cx + 14, by], fill=(232, 170, 40))      # 코트
    d.rectangle([cx - 14, by - 46, cx + 14, by - 40], fill=(210, 40, 50))   # 목도리
    d.rectangle([cx - 10, by - 66, cx + 10, by - 46], fill=(240, 200, 170))  # 얼굴
    d.rectangle([cx - 11, by - 70, cx + 11, by - 60], fill=(30, 24, 30))    # 머리
    d.rectangle([cx - 7, by - 58, cx - 4, by - 55], fill=(20, 20, 20))     # 눈
    d.rectangle([cx + 4, by - 58, cx + 7, by - 55], fill=(20, 20, 20))
    d.rectangle([cx - 30, by - 40, cx - 14, by - 34], fill=(232, 170, 40))  # 팔
    return im


def _snow(seed: int, n: int = 70):
    rng = random.Random(seed)
    return [(rng.uniform(0, LW), rng.uniform(0, LH), rng.uniform(0.6, 1.6)) for _ in range(n)]


def _verdict(dms: int):
    a = abs(dms)
    if a == 0:
        return "완벽!", (70, 230, 120), "VIP 1열"
    speed = ("조금 빨라" if dms < 0 else "조금 느려") if a <= 400 else ("너무 빨라" if dms < 0 else "너무 느려")
    col = (255, 190, 60) if a <= 400 else (255, 90, 90)
    seat = "R석" if a <= 67 else "S석" if a <= 200 else "시야제한석" if a <= 400 else "광탈"
    return speed, col, seat


def make_pixel_ticketing_video(group: str, out_mp4: Path, bgm_path: Optional[Path] = None,
                               attempts: int = 8, seed: int = 0, bgm_volume: float = 0.35) -> Path:
    W, H = CANVAS
    scene = _px_scene(group)

    # 고해상도 정적 텍스트 레이어 (투명)
    over = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    t1 = "20:00:00 정각에"
    f1, f2, f3 = _heavy(70), _heavy(150), _heavy(46)
    d = ImageDraw.Draw(over)
    w1 = d.textlength(t1, font=f1)
    _vs_fancy_text(over, ((W - w1) / 2, 150), t1, f1, fill=(255, 255, 255), stroke=7,
                   stroke_col=(10, 8, 20), shadow=4)
    t2 = "딱! 멈춰봐"
    w2 = d.textlength(t2, font=f2)
    _vs_fancy_text(over, ((W - w2) / 2, 235), t2, f2, fill_stops=_VS_GOLD_STOPS, stroke=10,
                   stroke_col=(10, 8, 20), shadow=6)
    t3 = "정확히 0ms에 멈출 수 있어?"
    w3 = d.textlength(t3, font=f3)
    _vs_fancy_text(over, ((W - w3) / 2, 410), t3, f3, fill=(255, 255, 255), stroke=6,
                   stroke_col=(10, 8, 20), shadow=3)
    sign = f"{group} 콘서트"
    fs = _heavy(44)
    ws = d.textlength(sign, font=fs)
    d.text(((W - ws) / 2, 222 * SCALE + 8), sign, font=fs, fill=(255, 255, 255),
           stroke_width=4, stroke_fill=(90, 10, 30))
    fb = _heavy(50)
    b1, b2 = "댓글에 내 기록 남겨줘", "(-33ms · 0ms · +33ms ?)"
    for i, tx in enumerate((b1, b2)):
        wb = d.textlength(tx, font=fb)
        _vs_fancy_text(over, ((W - wb) / 2, 970 + i * 66), tx, fb, fill=(255, 255, 255),
                       stroke=6, stroke_col=(10, 8, 20), shadow=3)
    fn = _font("Medium", 26)
    note = f"픽셀 아트: 자체 제작 · {handle_tag()}"
    d.text(((W - d.textlength(note, font=fn)) / 2, H - 52), note, font=fn, fill=(40, 40, 70))

    f_cnt, f_lab, f_ms, f_clk, f_seat = _font("Bold", 34), _heavy(64), _heavy(74), _heavy(96), _heavy(46)
    box = (60, 500, W - 60, 700)
    bar = (100, 660, W - 100, 676)

    # 시도별 시작 프레임 오프셋: 0ms 가 정확히 한 프레임에 오도록 정수 프레임으로 정렬
    rng = random.Random(seed)
    # 2026-12-18 v3.1 운영자 "너무 쉬워": ① 접근 구간을 0.13~0.33초로 짧게(뒤로 갈수록 더 짧게)
    # ② 시간 흐름을 비선형(가속)으로 — 0 근처에서 가장 빨라 예측 불가 ③ 시도 사이 대기 길이를
    # 무작위로 해서 시작 타이밍도 못 외우게. 0ms 는 여전히 정확히 1프레임.
    per = []
    for k in range(attempts):
        # v3.2 중간 난이도(운영자: v3 쉬움 / v3.1 너무 빠름): 접근 16→10 프레임(0.53→0.33초)
        hi = max(10, 16 - k)
        pre = rng.randint(hi - 2, hi)
        post = rng.randint(5, 8)
        gap = rng.randint(6, 16)          # 0.2~0.53초 무작위 대기
        per.append((pre, post, gap))
    total = sum(p + q + 1 + g for p, q, g in per)
    snow = _snow(seed)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-i", str(bgm_path)]
    cmd += ["-t", f"{total / FPS:.2f}", "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-filter:a", f"volume={bgm_volume},afade=t=in:st=0:d=0.3", "-c:a", "aac", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(str(out_mp4))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    fi = 0
    first = out_mp4.with_suffix(".jpg")
    for k, (pre, post, gap) in enumerate(per):
        frames = [None] * gap + list(range(-pre, post + 1))
        # |rel|^1.6 가속: rel=-pre 에서 약 -900ms, rel=±1 에서 ±40~80ms (0 전후 한 프레임이 크게 튐)
        kpre = 900 / (pre ** ACCEL)
        kpost = 900 / (post ** ACCEL)
        for rel in frames:
            lo = scene.copy()
            ld = ImageDraw.Draw(lo)
            for i, (sx, sy, sp) in enumerate(snow):  # 눈 (저해상도에서 움직임)
                y = (sy + fi * sp) % LH
                x = (sx + math.sin((fi + i) / 9) * 2) % LW
                ld.rectangle([int(x), int(y), int(x) + 1, int(y) + 1], fill=(240, 244, 255))
            if rel is None:
                dms = None
            elif rel == 0:
                dms = 0
            else:
                kk = kpre if rel < 0 else kpost
                v = max(34, int(round(kk * abs(rel) ** ACCEL)))
                dms = -v if rel < 0 else v
            # 폰 화면: 정각에 초록 '예매' 버튼
            ok = dms == 0
            ld.rectangle([112, 322, 126, 344], fill=(40, 40, 50))
            ld.rectangle([114, 324, 124, 342], fill=(70, 230, 120) if ok else (120, 160, 255))
            fr = lo.resize((W, H), Image.NEAREST).convert("RGBA")
            fr.alpha_composite(over)
            dd = ImageDraw.Draw(fr)
            # 기록 박스
            dd.rounded_rectangle(box, radius=26, fill=(22, 20, 48, 235), outline=(150, 140, 255), width=5)
            dd.text((box[0] + 30, box[1] + 18), f"{k + 1}/{attempts}번째", font=f_cnt, fill=(200, 200, 230))
            gx0, gx1 = bar[0], bar[2]
            for x in range(gx0, gx1, 4):  # 빨강-주황-초록-주황-빨강 바
                t = abs((x - (gx0 + gx1) / 2) / ((gx1 - gx0) / 2))
                c = (int(90 + 165 * min(1, t * 1.6)), int(220 - 120 * t), 90)
                dd.rectangle([x, bar[1], x + 4, bar[3]], fill=c)
            mid = (gx0 + gx1) / 2
            dd.rectangle([mid - 2, bar[1] - 10, mid + 2, bar[3] + 10], fill=(255, 255, 255))
            if dms is None:
                dd.text((box[0] + 30, box[1] + 66), "준비…", font=f_lab, fill=(200, 200, 230))
                clock = "19:59:59.000"
            else:
                lab, col, seat = _verdict(dms)
                dd.text((box[0] + 30, box[1] + 62), lab, font=f_lab, fill=col,
                        stroke_width=3, stroke_fill=(10, 8, 20))
                ms = f"{dms:+d} ms" if dms else "0 ms"
                mw = dd.textlength(ms, font=f_ms)
                dd.text((box[2] - 30 - mw, box[1] + 56), ms, font=f_ms, fill=col,
                        stroke_width=3, stroke_fill=(10, 8, 20))
                mx = mid + max(-1, min(1, dms / 1000)) * (gx1 - gx0) / 2
                dd.rectangle([mx - 5, bar[1] - 14, mx + 5, bar[3] + 14], fill=(255, 255, 255),
                             outline=(10, 8, 20), width=2)
                tms = 20 * 3600 * 1000 + dms
                hh, rem = divmod(tms, 3600 * 1000)
                mm, rem = divmod(rem, 60 * 1000)
                ss, mss = divmod(rem, 1000)
                clock = f"{hh:02d}:{mm:02d}:{ss:02d}.{mss:03d}"
                # 좌석 판정 알약
                sw = dd.textlength(seat, font=f_seat)
                sx0 = (W - sw) / 2 - 36
                dd.rounded_rectangle([sx0, 860, sx0 + sw + 72, 940], radius=40, fill=col,
                                     outline=(10, 8, 20), width=6)
                dd.text((sx0 + 36, 870), seat, font=f_seat, fill=(10, 8, 20))
            cw = dd.textlength(clock, font=f_clk)
            dd.text(((W - cw) / 2, 730), clock, font=f_clk, fill=(255, 255, 255),
                    stroke_width=6, stroke_fill=(10, 8, 20))
            rgb = fr.convert("RGB")
            if fi == 0:
                rgb.save(first, quality=92)
            proc.stdin.write(rgb.tobytes())
            fi += 1
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg pixel ticketing 인코딩 실패")
    print(f"🎬 pixel ticketing {total / FPS:.1f}s ({attempts}회) → {out_mp4.name}")
    return out_mp4
