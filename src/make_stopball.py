"""「멈춰 게임」 영상 — 3x3 멤버 사진판 위를 공이 튀어다니고, 시청자가 영상을 멈춘 순간
빛나는 칸이 결과. (2026-12-17 운영자 레퍼런스: '공 던지는 영상을 프레임 맞춰 멈추기')

- 카메라·사진은 고정, 공과 칸 하이라이트만 움직인다(운영자: 줌·흔들림은 어지러움).
- 공이 날아가는 중에도 결과가 애매하지 않게 '빛나는 칸 = 결과' 규칙을 화면에 표기한다.
- 프레임은 PIL 로 그려 ffmpeg stdin 으로 바로 인코딩 (임시 이미지 파일 없음).
"""

import math
import random
import subprocess
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFilter

from make_engagement_cards import (CANVAS, _font, _vgrad, _top_bias_crop, _vs_fancy_text,
                                   _VS_GOLD_STOPS)
from brand import handle_tag

FPS = 30
NEON = [(255, 70, 140), (80, 190, 255), (255, 210, 80)]


def _ball_sprite(r: int) -> Image.Image:
    """빛나는 금색 공 (글로우 포함) RGBA."""
    s = r * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    g = Image.new("L", (s, s), 0)
    ImageDraw.Draw(g).ellipse([s / 2 - r * 1.5, s / 2 - r * 1.5, s / 2 + r * 1.5, s / 2 + r * 1.5], fill=200)
    glow = Image.new("RGBA", (s, s), (255, 220, 120, 0))
    glow.putalpha(g.filter(ImageFilter.GaussianBlur(r * 0.6)))
    im.alpha_composite(glow)
    d = ImageDraw.Draw(im)
    c = s / 2
    for i in range(r, 0, -1):  # 방사형 그라데이션 공
        t = i / r
        col = (255, int(150 + 100 * (1 - t)), int(40 + 180 * (1 - t) ** 2), 255)
        d.ellipse([c - i, c - i, c + i, c + i], fill=col)
    d.ellipse([c - r * 0.45, c - r * 0.6, c - r * 0.05, c - r * 0.25], fill=(255, 255, 255, 220))
    return im


def make_stopball_video(question: List[str], members: List[dict], out_mp4: Path,
                        bgm_path: Optional[Path] = None, seconds: float = 15.0,
                        seed: int = 0, bgm_volume: float = 0.35) -> Path:
    """question: 상단 2줄 (예: ["공이 멈춘 멤버가", "2027 너의 운동 메이트"]).
    members: 9명 [{name, group, photo_path}]. 반환: mp4 경로. 같은 폴더에 첫 프레임 jpg 저장."""
    W, H = CANVAS
    rng = random.Random(seed)
    base = _vgrad(CANVAS, (38, 16, 58), (10, 8, 22)).convert("RGBA")
    d = ImageDraw.Draw(base)

    # 상단 칩 + 질문
    f_chip = _font("Bold", 44)
    chip = "멈춰 게임"
    cw = d.textlength(chip, font=f_chip)
    d.rounded_rectangle([(W - cw) / 2 - 34, 96, (W + cw) / 2 + 34, 172], radius=38, fill=(226, 54, 92))
    d.text(((W - cw) / 2, 106), chip, font=f_chip, fill=(255, 255, 255))
    f_q = _font("Bold", 74)
    y = 200
    for i, ln in enumerate(question[:2]):
        while d.textlength(ln, font=f_q) > W - 80 and f_q.size > 50:
            f_q = _font("Bold", f_q.size - 4)
        lw = d.textlength(ln, font=f_q)
        if i == 1:
            _vs_fancy_text(base, ((W - lw) / 2, y), ln, f_q, fill_stops=_VS_GOLD_STOPS, stroke=6,
                           stroke_col=(30, 8, 20), glow_col=(255, 190, 80), glow_r=14)
        else:
            _vs_fancy_text(base, ((W - lw) / 2, y), ln, f_q, fill=(255, 255, 255), stroke=6,
                           stroke_col=(30, 8, 20), shadow=4)
        y += int(f_q.size * 1.25)
    d = ImageDraw.Draw(base)

    # 3x3 사진판
    gx, gy, gap = 60, max(y + 40, 430), 18
    cw_ = (W - gx * 2 - gap * 2) // 3
    ch_ = 360
    cells = []
    f_nm = _font("Bold", 40)
    f_gp = _font("Medium", 26)
    for i, m in enumerate(members[:9]):
        r_, c_ = divmod(i, 3)
        x0 = gx + c_ * (cw_ + gap)
        y0 = gy + r_ * (ch_ + gap)
        try:
            tile = _top_bias_crop(Image.open(m["photo_path"]).convert("RGB"), cw_, ch_)
        except Exception:
            tile = Image.new("RGB", (cw_, ch_), (60, 50, 80))
        mask = Image.new("L", (cw_, ch_), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw_ - 1, ch_ - 1], radius=22, fill=255)
        base.paste(tile, (x0, y0), mask)
        # 이름 띠
        band = Image.new("RGBA", (cw_, 92), (10, 6, 18, 0))
        bm = Image.new("L", (cw_, 92), 0)
        for yy in range(92):
            ImageDraw.Draw(bm).line([(0, yy), (cw_, yy)], fill=int(200 * yy / 92))
        band.putalpha(bm)
        base.alpha_composite(band, (x0, y0 + ch_ - 92))
        d = ImageDraw.Draw(base)
        nm = m["name"]
        fn = f_nm
        while d.textlength(nm, font=fn) > cw_ - 20 and fn.size > 28:
            fn = _font("Bold", fn.size - 2)
        nw = d.textlength(nm, font=fn)
        d.text((x0 + (cw_ - nw) / 2, y0 + ch_ - 84), nm, font=fn, fill=(255, 255, 255),
               stroke_width=3, stroke_fill=(10, 6, 18))
        gw = d.textlength(m.get("group", ""), font=f_gp)
        d.text((x0 + (cw_ - gw) / 2, y0 + ch_ - 36), m.get("group", ""), font=f_gp, fill=(255, 220, 140))
        d.rounded_rectangle([x0, y0, x0 + cw_, y0 + ch_], radius=22, outline=(255, 255, 255, 90), width=3)
        cells.append((x0, y0, x0 + cw_, y0 + ch_))

    # 하단 규칙 + CTA
    by = gy + 3 * ch_ + 2 * gap + 50
    f_r = _font("Bold", 52)
    rule = "지금 멈춰! 빛나는 칸이 결과"
    rw = d.textlength(rule, font=f_r)
    _vs_fancy_text(base, ((W - rw) / 2, by), rule, f_r, fill=(255, 255, 255), stroke=5,
                   stroke_col=(30, 8, 20), shadow=3)
    d = ImageDraw.Draw(base)
    f_c = _font("SemiBold", 40)
    cta = "누가 나왔는지 댓글로 인증!"
    ctw = d.textlength(cta, font=f_c)
    d.text(((W - ctw) / 2, by + 84), cta, font=f_c, fill=(255, 210, 120))
    f_s = _font("Medium", 26)
    note = f"사진: Wikimedia Commons · {handle_tag()}"
    nw = d.textlength(note, font=f_s)
    d.text(((W - nw) / 2, H - 70), note, font=f_s, fill=(190, 185, 210))
    base_rgb = base.convert("RGB")

    # 공 경로: 칸 중앙 → 다른 칸 중앙으로 포물선 홉 (같은 칸 연속 금지)
    hop = 0.24  # 초 — 멈추기 게임이 되도록 빠르지만 칸은 식별 가능한 속도
    n_hops = int(seconds / hop) + 1
    # 9칸을 섞은 묶음을 이어 붙여 모든 칸이 고르게 나오게 한다(공정성).
    seq = []
    while len(seq) < n_hops + 1:
        bag = list(range(9))
        rng.shuffle(bag)
        if seq and bag[0] == seq[-1]:
            bag[0], bag[-1] = bag[-1], bag[0]
        seq.extend(bag)
    seq = seq[:n_hops + 1]
    # 착지점은 얼굴을 가리지 않게 칸 아래쪽(이름 띠 위)
    centers = [((a + c) / 2, b + (e - b) * 0.66) for a, b, c, e in cells]
    ball = _ball_sprite(46)
    bs = ball.size[0]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    first_jpg = out_mp4.with_suffix(".jpg")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-i", str(bgm_path)]
    cmd += ["-t", str(seconds), "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-filter:a", f"volume={bgm_volume},afade=t=in:st=0:d=0.3,"
                             f"afade=t=out:st={seconds - 0.5}:d=0.5", "-c:a", "aac", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(str(out_mp4))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(seconds * FPS)
    for fi in range(total):
        t = fi / FPS
        k = min(int(t / hop), len(seq) - 2)
        p = (t - k * hop) / hop
        a, b = seq[k], seq[k + 1]
        lit = a if p < 0.5 else b
        (x1, y1), (x2, y2) = centers[a], centers[b]
        e = p * p * (3 - 2 * p)
        bx = x1 + (x2 - x1) * e
        by_ = y1 + (y2 - y1) * e - math.sin(math.pi * p) * 150
        fr = base_rgb.copy()
        fd = ImageDraw.Draw(fr)
        x0, y0, x1_, y1_ = cells[lit]
        col = NEON[lit % 3]
        for wdt, off in ((12, 0), (4, 10)):
            fd.rounded_rectangle([x0 - off / 2, y0 - off / 2, x1_ + off / 2, y1_ + off / 2],
                                 radius=24, outline=col if off == 0 else (255, 255, 255), width=wdt)
        # 그림자
        sy = (y1 + (y2 - y1) * e) + 40
        fd.ellipse([bx - 36, sy - 10, bx + 36, sy + 10], fill=(20, 12, 30))
        fr.paste(ball, (int(bx - bs / 2), int(by_ - bs / 2)), ball)
        if fi == 0:
            fr.save(first_jpg, quality=92)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg stopball 인코딩 실패")
    print(f"🎬 stopball {seconds}s → {out_mp4.name}")
    return out_mp4


# ───────────────────────────── v2: 「멈춰서 티켓팅」 (2026-12-17, STOP THE PITCH 레퍼런스) ──
# 레퍼런스의 핵심 3가지를 그대로 가져온다.
#  ① 실력 게임: 공이 링 사다리를 '한 번' 빠르게 지나감 — 위(어려운 등급)로 갈수록 링은 작고 공은 빠름
#  ② 멈춘 프레임에 결과가 크게 뜸("VIP 1열 성공!") → 캡처 자체가 인증샷
#  ③ 아주 굵은 글씨 + 두꺼운 외곽선
# K팝 팬 공통 경험인 '티켓팅'으로 치환. 무대 화면엔 성인 그룹의 커먼즈 단체 사진만.
SEATS = [  # (라벨, 경로 위치 t, 링 반지름, 결과 색)
    ("시야제한석", 0.28, 104, (148, 163, 184)),
    ("S석", 0.50, 88, (96, 165, 250)),
    ("R석", 0.70, 72, (244, 114, 182)),
    ("VIP 1열", 0.88, 56, (250, 204, 21)),
]


def _heavy(size: int):
    from PIL import ImageFont
    from make_card import _find_pretendard
    for w in ("Black", "ExtraBold", "Bold"):
        p = _find_pretendard(w)
        if p:
            return ImageFont.truetype(p, size)
    return _font("Bold", size)


def _bezier(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def make_ticketing_video(group: str, group_photo: str, out_mp4: Path,
                         bg_path: Optional[str] = None, bgm_path: Optional[Path] = None,
                         seed: int = 0, bgm_volume: float = 0.35) -> Path:
    W, H = CANVAS
    rng = random.Random(seed)
    # 배경: 무대 이미지(AI, 인물 없음) 어둡게 / 폴백 그라데이션
    if bg_path and Path(bg_path).exists():
        from make_engagement_cards import _cover_crop
        bg = _cover_crop(Image.open(bg_path).convert("RGB"), W, H)
        bg = Image.blend(bg, Image.new("RGB", CANVAS, (8, 6, 16)), 0.45)
    else:
        bg = _vgrad(CANVAS, (30, 18, 60), (6, 6, 14))
    base = bg.convert("RGBA")
    d = ImageDraw.Draw(base)

    # 하단 무대 LED 스크린 = 그룹 단체 사진
    sx0, sy0, sx1, sy1 = 90, 1300, W - 90, 1300 + 450
    try:  # 상반신 위주로(위쪽 치우친 크롭)
        ph = _top_bias_crop(Image.open(group_photo).convert("RGB"), sx1 - sx0, sy1 - sy0, bias=0.08)
    except Exception:
        ph = Image.new("RGB", (sx1 - sx0, sy1 - sy0), (40, 30, 70))
    m = Image.new("L", ph.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, ph.size[0] - 1, ph.size[1] - 1], radius=26, fill=255)
    glow = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(glow).rounded_rectangle([sx0 - 6, sy0 - 6, sx1 + 6, sy1 + 6], radius=30, fill=255)
    from make_engagement_cards import _vs_glow
    _vs_glow(base, glow, (180, 120, 255), 30, 1.4)
    base.paste(ph, (sx0, sy0), m)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=26, outline=(255, 255, 255), width=5)
    lab = f"{group} 콘서트"
    f_lab = _heavy(46)
    lw = d.textlength(lab, font=f_lab)
    d.rounded_rectangle([(W - lw) / 2 - 30, sy0 - 34, (W + lw) / 2 + 30, sy0 + 40], radius=36,
                        fill=(226, 54, 92))
    d.text(((W - lw) / 2, sy0 - 26), lab, font=f_lab, fill=(255, 255, 255))
    f_s = _font("Medium", 26)
    note = f"사진: Wikimedia Commons · 배경: AI 생성 · {handle_tag()}"
    nw = d.textlength(note, font=f_s)
    d.text(((W - nw) / 2, H - 52), note, font=f_s, fill=(200, 195, 220))
    f_c = _heavy(46)
    cta = "멈춘 화면 캡처해서 댓글로 인증!"
    cw = d.textlength(cta, font=f_c)
    _vs_fancy_text(base, ((W - cw) / 2, sy1 + 26), cta, f_c, fill=(255, 255, 255), stroke=5,
                   stroke_col=(20, 8, 24), shadow=3)

    # 공 경로 (무대 위 → 좌상단), 링 배치
    P0, P1, P2 = (420, 1250), (560, 700), (190, 200)  # 왼쪽 열을 따라 위로
    rings = []
    for label, t, r, col in SEATS:
        cx, cy = _bezier(P0, P1, P2, t)
        rings.append((label, cx, cy, r, col))
    ring_layer = base.copy()  # 기본(미적중) 링
    rd = ImageDraw.Draw(ring_layer)
    f_pill = _heavy(40)
    for label, cx, cy, r, col in rings:
        rd.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], outline=(20, 10, 0), width=16)
        rd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(250, 200, 40), width=12)
        pw = rd.textlength(label, font=f_pill)
        px = cx + r + 22
        rd.rounded_rectangle([px, cy - 34, px + pw + 36, cy + 34], radius=14, fill=(255, 255, 255),
                             outline=(20, 10, 0), width=5)
        rd.text((px + 18, cy - 26), label, font=f_pill, fill=(20, 16, 30))
    base_title = ring_layer.copy()
    # 기본 타이틀 (우상단)
    f_t1, f_t2 = _heavy(108), _heavy(60)
    tx = 600
    for i, ln in enumerate(["멈춰서", "티켓팅!"]):
        _vs_fancy_text(base_title, (tx, 190 + i * 118), ln, f_t1, fill=(255, 255, 255), stroke=9,
                       stroke_col=(16, 8, 20), shadow=6)
    for i, ln in enumerate(["1열 잡을 수", "있어?"]):
        _vs_fancy_text(base_title, (tx + 6, 450 + i * 72), ln, f_t2, fill_stops=_VS_GOLD_STOPS,
                       stroke=7, stroke_col=(16, 8, 20), shadow=4)
    title_rgb = base_title.convert("RGB")

    # 적중 상태 프레임(링별) 미리 렌더 — 결과 문구 + 초록 링 + 버스트
    hit_frames = []
    for idx, (label, cx, cy, r, col) in enumerate(rings):
        im = ring_layer.copy()
        dd = ImageDraw.Draw(im)
        for k in range(16):
            a = 2 * math.pi * k / 16
            dd.line([(cx + (r + 14) * math.cos(a), cy + (r + 14) * math.sin(a)),
                     (cx + (r + 46) * math.cos(a), cy + (r + 46) * math.sin(a))],
                    fill=(255, 230, 80), width=7)
        dd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(34, 220, 110), width=16)
        res = f"{label}" if label != "VIP 1열" else "VIP 1열"
        _vs_fancy_text(im, (tx, 210), "축하해!", _heavy(92), fill=(255, 255, 255), stroke=8,
                       stroke_col=(16, 8, 20), shadow=5)
        f_r = _heavy(108 if len(res) <= 4 else 80)
        _vs_fancy_text(im, (tx, 330), res, f_r, fill=(70, 230, 120), stroke=9,
                       stroke_col=(10, 30, 16), shadow=6)
        dd = ImageDraw.Draw(im)
        pill = "티켓팅 성공" if idx >= 1 else "일단 입장 성공"
        f_p = _heavy(56)
        pw = dd.textlength(pill, font=f_p)
        dd.rounded_rectangle([tx, 480, tx + pw + 60, 580], radius=24, fill=(70, 230, 120),
                             outline=(10, 30, 16), width=7)
        dd.text((tx + 30, 494), pill, font=f_p, fill=(10, 30, 16))
        hit_frames.append(im.convert("RGB"))

    ball = _ball_sprite(30)
    bs = ball.size[0]
    # 던지기 시퀀스: 점점 빨라짐 (ease-in → 위쪽 링일수록 빠름)
    throws = [0.6, 0.55, 0.5, 0.45, 0.42, 0.4]  # 2026-12-18 운영자: "너무 느려, 간신히 할 수 있어야"
    gap = 0.45
    seconds = sum(throws) + gap * len(throws)
    total = int(seconds * FPS)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-i", str(bgm_path)]
    cmd += ["-t", f"{seconds:.2f}", "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart"]
    if bgm_path and Path(bgm_path).exists():
        cmd += ["-filter:a", f"volume={bgm_volume},afade=t=in:st=0:d=0.3", "-c:a", "aac", "-shortest"]
    else:
        cmd += ["-an"]
    cmd.append(str(out_mp4))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    sched = []
    t0 = 0.0
    for dur in throws:
        sched.append((t0 + gap, dur))
        t0 += gap + dur
    first_jpg = out_mp4.with_suffix(".jpg")
    trail = []
    for fi in range(total):
        t = fi / FPS
        cur = next(((st, du) for st, du in sched if st <= t < st + du), None)
        if cur is None:
            fr = title_rgb.copy()
            trail = []
        else:
            p = (t - cur[0]) / cur[1]
            q = p ** 1.6  # ease-in: 위로 갈수록 빠름
            bx, by_ = _bezier(P0, P1, P2, min(q * 1.08, 1.08))
            hit = None
            for idx, (label, cx, cy, r, col) in enumerate(rings):
                if math.hypot(bx - cx, by_ - cy) <= r - 6:
                    hit = idx
            fr = (hit_frames[hit] if hit is not None else title_rgb).copy()
            trail = (trail + [(bx, by_)])[-5:]
            fd = ImageDraw.Draw(fr)
            for k, (tx_, ty_) in enumerate(trail[:-1]):
                rr = 8 + k * 4
                fd.ellipse([tx_ - rr, ty_ - rr, tx_ + rr, ty_ + rr], fill=(255, 200, 90))
            fr.paste(ball, (int(bx - bs / 2), int(by_ - bs / 2)), ball)
        if fi == 0:
            fr.save(first_jpg, quality=92)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg ticketing 인코딩 실패")
    print(f"🎬 ticketing {seconds:.1f}s → {out_mp4.name}")
    return out_mp4
