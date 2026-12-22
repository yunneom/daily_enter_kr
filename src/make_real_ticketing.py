"""「딱! 멈춰 — 0ms 티켓팅」 실사판 (2026-12-21, v4).

운영자: "반응이 좀 있네, 더 어렵고 더 멋지게, 실사로 만들면 더 좋고".
- 배경: 손에 든 스마트폰 실사풍 사진(AI 생성, 얼굴·인물 식별 없음, 화면은 검은 빈칸) —
  assets/cloud_bg/manwon_tk_bg_phone_hand.jpg (sync_cloud_assets 로 저장소 동기화, 육안 검수 완료)
- 폰 화면 안에 우리가 그린 티켓팅 앱 UI(시계·기록·판정·예매 버튼)를 합성한다.
- 난이도(v3.2 '중간'보다 어렵게, v3.1 '너무 빠름'보다 쉽게): 0ms 까지 접근 13→7프레임(0.43→0.23초),
  시간 가속 ACCEL=1.45, 시도 사이 대기 5~15프레임 무작위. 0ms 는 정확히 1프레임.
"""

import random
import subprocess
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFilter

from make_engagement_cards import CANVAS, _font, _vs_fancy_text, _cover_crop
from make_stopball import _heavy
from brand import handle_tag

FPS = 30
ACCEL = 1.45
ROOT = Path(__file__).parent.parent
BG = ROOT / "assets" / "cloud_bg" / "manwon_tk_bg_phone_hand.jpg"
SCREEN = (207, 178, 845, 1594)  # 배경 사진 속 폰 화면 (1080x1920 기준, 측정값)
ACCENT = (255, 61, 127)


def _schedule(seed: int, attempts: int):
    rng = random.Random(seed)
    out = []
    for k in range(attempts):
        hi = max(7, 13 - k)
        pre = rng.randint(hi - 2, hi)
        post = rng.randint(5, 7)
        gap = rng.randint(5, 15)
        out.append((pre, post, gap))
    return out


def _dms(rel: int, pre: int, post: int) -> int:
    if rel == 0:
        return 0
    n = pre if rel < 0 else post
    v = max(34, int(round(900 / (n ** ACCEL) * abs(rel) ** ACCEL)))
    return -v if rel < 0 else v


def _verdict(dms: int):
    a = abs(dms)
    if a == 0:
        return "완벽!", (52, 211, 153), "VIP 1열 예매 성공"
    speed = ("조금 빨라" if dms < 0 else "조금 느려") if a <= 300 else ("너무 빨라" if dms < 0 else "너무 느려")
    col = (251, 191, 36) if a <= 300 else (248, 113, 113)
    seat = "R석" if a <= 67 else "S석" if a <= 150 else "시야제한석" if a <= 300 else "광탈"
    return speed, col, seat


def make_real_ticketing_video(group: str, out_mp4: Path, bgm_path: Optional[Path] = None,
                              attempts: int = 8, seed: int = 0, bgm_volume: float = 0.35) -> Path:
    W, H = CANVAS
    x0, y0, x1, y1 = SCREEN
    sw, sh = x1 - x0, y1 - y0
    try:
        bg = _cover_crop(Image.open(BG).convert("RGB"), W, H)
    except Exception:
        bg = Image.new("RGB", CANVAS, (12, 10, 20))
    base = bg.convert("RGBA")
    d = ImageDraw.Draw(base)
    # 상단 헤드라인 (폰 위 여백) + 하단 CTA (손 아래 어두운 영역)
    f_h = _heavy(64)
    t = "딱! 멈춰봐 — 0ms 티켓팅"
    tw = d.textlength(t, font=f_h)
    _vs_fancy_text(base, ((W - tw) / 2, 52), t, f_h, fill=(255, 255, 255), stroke=7,
                   stroke_col=(12, 8, 20), shadow=4)
    f_b = _heavy(46)
    for i, ln in enumerate(["댓글에 내 기록 남겨줘", "(-34ms · 0ms · +34ms ?)"]):
        lw = d.textlength(ln, font=f_b)
        _vs_fancy_text(base, ((W - lw) / 2, 1660 + i * 64), ln, f_b, fill=(255, 255, 255),
                       stroke=6, stroke_col=(12, 8, 20), shadow=3)
    d = ImageDraw.Draw(base)
    f_n = _font("Medium", 24)
    note = f"배경: AI 생성(인물 식별 없음) · 앱 화면: 자체 제작 · {handle_tag()}"
    d.text(((W - d.textlength(note, font=f_n)) / 2, H - 46), note, font=f_n, fill=(170, 165, 190))
    base_rgb = base.convert("RGB")

    # 폰 화면 마스크(둥근 모서리)
    mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sw - 1, sh - 1], radius=54, fill=255)

    # 앱 정적 레이어
    app = Image.new("RGB", (sw, sh), (10, 10, 18))
    ad = ImageDraw.Draw(app)
    for yy in range(sh):  # 은은한 상단 그라데이션
        c = int(28 - 18 * yy / sh)
        ad.line([(0, yy), (sw, yy)], fill=(c, c - 4 if c > 4 else 0, c + 18))
    f_sb = _font("SemiBold", 26)
    ad.text((40, 30), "20:00", font=f_sb, fill=(230, 230, 240))
    ad.text((sw - 120, 30), "5G ■■■", font=f_sb, fill=(230, 230, 240))
    f_k = _font("SemiBold", 28)
    ad.text((40, 110), "TICKET OPEN", font=f_k, fill=ACCENT)
    f_g = _heavy(54)
    gname = f"{group} 가상 콘서트"
    while ad.textlength(gname, font=f_g) > sw - 80 and f_g.size > 34:
        f_g = _heavy(f_g.size - 4)
    ad.text((40, 150), gname, font=f_g, fill=(255, 255, 255))
    ad.text((40, 222), "가상 티켓팅 게임 · 실제 공연 아님", font=_font("Medium", 26), fill=(150, 150, 170))
    ad.rounded_rectangle([40, 290, sw - 40, 292], radius=1, fill=(40, 40, 60))
    ad.text((40, 320), "오픈까지", font=_font("SemiBold", 30), fill=(160, 160, 180))

    # 좌석 배치도(정적) — 무대 + 구역별 좌석 점. 프레임마다 판정 구역만 밝힌다.
    ZONES = [("VIP 1열", 1, (255, 61, 127)), ("R석", 2, (168, 85, 247)),
             ("S석", 3, (59, 130, 246)), ("시야제한석", 2, (100, 116, 139))]
    map_top = 840
    ad.rounded_rectangle([sw / 2 - 150, map_top, sw / 2 + 150, map_top + 34], radius=8, fill=(60, 60, 84))
    ad.text((sw / 2 - ad.textlength("STAGE", font=_font("SemiBold", 22)) / 2, map_top + 4), "STAGE",
            font=_font("SemiBold", 22), fill=(200, 200, 220))
    zone_rows = {}
    ry = map_top + 58
    for name, rows, zc in ZONES:
        zone_rows[name] = []
        for _ in range(rows):
            zone_rows[name].append(ry)
            for cx in range(70, sw - 60, 28):
                ad.rounded_rectangle([cx, ry, cx + 18, ry + 14], radius=4,
                                     fill=tuple(int(c * 0.35) for c in zc))
            ry += 26
        ry += 8

    f_clk = _heavy(84)
    f_ms = _heavy(64)
    f_v = _heavy(50)
    f_btn = _heavy(44)
    f_cnt = _font("SemiBold", 28)
    f_seat = _heavy(40)
    bar = (40, 760, sw - 40, 772)

    sched = _schedule(seed, attempts)
    total = sum(p + q + 1 + g for p, q, g in sched)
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
    first = out_mp4.with_suffix(".jpg")
    fi = 0
    for k, (pre, post, gap) in enumerate(sched):
        for rel in [None] * gap + list(range(-pre, post + 1)):
            dms = None if rel is None else _dms(rel, pre, post)
            scr = app.copy()
            sd = ImageDraw.Draw(scr)
            sd.text((sw - 40 - sd.textlength(f"{k + 1}/{attempts}", font=f_cnt), 324),
                    f"{k + 1}/{attempts}", font=f_cnt, fill=(160, 160, 180))
            if dms is None:
                clock, col = "19:59:59.000", (230, 230, 240)
            else:
                tms = 20 * 3600 * 1000 + dms
                hh, rem = divmod(tms, 3600000)
                mm, rem = divmod(rem, 60000)
                ss, ms_ = divmod(rem, 1000)
                clock = f"{hh:02d}:{mm:02d}:{ss:02d}.{ms_:03d}"
                col = (255, 255, 255)
            cw = sd.textlength(clock, font=f_clk)
            sd.text(((sw - cw) / 2, 380), clock, font=f_clk, fill=col)
            # 기록 카드
            sd.rounded_rectangle([40, 520, sw - 40, 800], radius=28, fill=(22, 22, 36),
                                 outline=(48, 48, 72), width=2)
            gx0, gx1 = bar[0] + 30, bar[2] - 30
            for x in range(gx0, gx1, 3):
                tt = abs((x - (gx0 + gx1) / 2) / ((gx1 - gx0) / 2))
                sd.rectangle([x, bar[1], x + 3, bar[3]],
                             fill=(int(52 + 196 * min(1, tt * 1.5)), int(211 - 100 * tt), int(153 - 40 * tt)))
            mid = (gx0 + gx1) / 2
            sd.rectangle([mid - 2, bar[1] - 12, mid + 2, bar[3] + 12], fill=(255, 255, 255))
            if dms is None:
                sd.text((70, 560), "대기 중…", font=f_v, fill=(160, 160, 180))
                btn_fill, btn_txt, btn_col = (40, 40, 58), "잠시 후 오픈", (150, 150, 170)
                seat = None
            else:
                lab, vcol, seat = _verdict(dms)
                sd.text((70, 556), lab, font=f_v, fill=vcol)
                ms = "0 ms" if dms == 0 else f"{dms:+d} ms"
                sd.text((sw - 70 - sd.textlength(ms, font=f_ms), 550), ms, font=f_ms, fill=vcol)
                mx = mid + max(-1, min(1, dms / 900)) * (gx1 - gx0) / 2
                sd.rounded_rectangle([mx - 7, bar[1] - 16, mx + 7, bar[3] + 16], radius=5,
                                     fill=(255, 255, 255))
                sd.text((70, 650), "좌석 판정", font=_font("SemiBold", 28), fill=(150, 150, 170))
                sd.text((sw - 70 - sd.textlength(seat, font=f_seat), 640), seat, font=f_seat, fill=vcol)
                if dms == 0:
                    btn_fill, btn_txt, btn_col = (52, 211, 153), "예매 성공!", (6, 30, 20)
                elif dms < 0:
                    btn_fill, btn_txt, btn_col = (40, 40, 58), "아직 오픈 전", (150, 150, 170)
                else:
                    btn_fill, btn_txt, btn_col = ACCENT, "예매하기 (대기열 진입)", (255, 255, 255)
            # 판정 구역 점등
            if dms is not None and seat in zone_rows:
                zc = next(c for n, r, c in ZONES if n == seat)
                for ry_ in zone_rows[seat]:
                    for cx in range(70, sw - 60, 28):
                        sd.rounded_rectangle([cx, ry_, cx + 18, ry_ + 14], radius=4, fill=zc)
            elif dms is not None and seat == "VIP 1열 예매 성공":
                for ry_ in zone_rows["VIP 1열"]:
                    for cx in range(70, sw - 60, 28):
                        sd.rounded_rectangle([cx, ry_, cx + 18, ry_ + 14], radius=4, fill=(52, 211, 153))
            # 예매 버튼
            sd.rounded_rectangle([40, sh - 250, sw - 40, sh - 130], radius=30, fill=btn_fill)
            bw = sd.textlength(btn_txt, font=f_btn)
            sd.text(((sw - bw) / 2, sh - 222), btn_txt, font=f_btn, fill=btn_col)
            if dms == 0:  # 성공 프레임만 화면 테두리 글로우
                g = Image.new("L", (sw, sh), 0)
                ImageDraw.Draw(g).rounded_rectangle([6, 6, sw - 7, sh - 7], radius=50, outline=255, width=14)
                g = g.filter(ImageFilter.GaussianBlur(10))
                scr = Image.composite(Image.new("RGB", (sw, sh), (52, 211, 153)), scr, g)
            fr = base_rgb.copy()
            fr.paste(scr, (x0, y0), mask)
            if fi == 0:
                fr.save(first, quality=92)
            proc.stdin.write(fr.tobytes())
            fi += 1
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg real ticketing 인코딩 실패")
    print(f"🎬 real ticketing {total / FPS:.1f}s ({attempts}회) → {out_mp4.name}")
    return out_mp4
