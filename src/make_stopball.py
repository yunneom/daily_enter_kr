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
