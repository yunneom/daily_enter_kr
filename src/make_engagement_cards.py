"""
참여형(engagement) 포맷 전용 카드 렌더러 — 1080x1920 (9:16).

포맷별 카드:
- make_text_cover      : 텍스트 표지 (밸런스게임/케미/카운트다운 공용)
- make_balance_card    : 상하 2분할 A/B 선택 카드
- make_member_photo_card: 실물사진 풀블리드 + 하단 이름 (퍼즈 챌린지 프레임/정답 카드)
- make_unit_grid_card  : 4행x3열 실물사진 그리드 (드림 유닛 빌더)
- make_duo_card        : 같은 그룹 2인 나란히 (케미 투표 후보)
- make_result_bar_card : 득표율 가로 바 결과 카드
- make_countdown_card  : 브랜드평판 카운트다운 낱장 (큰 순위 + 사진/이름)
- make_cta_card        : 참여 유도 마무리 카드

사진은 반드시 idol_photo.fetch_photo() 를 통과한 로컬 경로만 받는다
(커먼즈 검증 + 성인 게이트가 그 안에 있음). 이 모듈은 경로가 None 이면
그룹 컬러 그라디언트 폴백을 그린다 — 외부에서 임의 URL 을 넣지 말 것.

스타일: 뉴스 카드(minimal 흰 배경)와 구분되는 다크 그라디언트 베이스
(웹 월드컵 테마 #0b0b12 계열) — 피드에서 뉴스와 시각적으로 분리.
"""

import math as _m
import random as _rnd
from pathlib import Path
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from make_card import _resolve_font
from brand import handle_tag

CANVAS = (1080, 1920)
BG_TOP = (18, 16, 30)
BG_BOT = (11, 11, 18)
INK = (244, 244, 247)
MUTED = (150, 150, 165)
ACCENT = (124, 58, 237)     # 보라 (웹 테마)
ACCENT2 = (219, 39, 119)    # 핑크
GOLD = (250, 204, 21)
BAR_BG = (44, 42, 60)

# 그룹 컬러 (웹 lib/colors.ts 와 동일 팔레트)
GROUP_COLORS = {
    "아이브": (37, 99, 235), "에스파": (124, 58, 237), "블랙핑크": (219, 39, 119),
    "소녀시대": (217, 119, 6), "엔믹스": (5, 150, 105), "르세라핌": (220, 38, 38),
    "아일릿": (234, 88, 12), "트와이스": (225, 29, 72), "레드벨벳": (190, 18, 60),
    "시그니처": (13, 148, 136), "프로미스나인": (79, 70, 229), "다이아": (147, 51, 234),
    "리센느": (14, 165, 233), "우주소녀": (192, 38, 211), "위키미키": (245, 158, 11),
}
DEFAULT_GROUP_COLOR = (107, 114, 128)


def _font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_resolve_font(weight), size)


def _vgrad(size: Tuple[int, int], top: Tuple[int, int, int], bot: Tuple[int, int, int]) -> Image.Image:
    w, h = size
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px_row = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = px_row
    return img


def _base() -> Image.Image:
    return _vgrad(CANVAS, BG_TOP, BG_BOT)


def _center(draw: ImageDraw.ImageDraw, y: int, text: str, font, fill=INK) -> int:
    w = draw.textlength(text, font=font)
    draw.text(((CANVAS[0] - w) / 2, y), text, font=font, fill=fill)
    return int(y + font.size * 1.35)


def _cover_crop(src: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = src.size
    scale = max(tw / sw, th / sh)
    nw, nh = int(sw * scale + 0.5), int(sh * scale + 0.5)
    src = src.resize((nw, nh), Image.LANCZOS)
    # 인물 사진은 상단(얼굴) 우선 크롭
    x0 = (nw - tw) // 2
    y0 = min((nh - th) // 3, nh - th)
    return src.crop((x0, y0, x0 + tw, y0 + th))


def _photo_or_gradient(photo_path: Optional[str], group: str, size: Tuple[int, int]) -> Image.Image:
    """검증된 로컬 사진 경로 → cover crop. None → 그룹 컬러 그라디언트."""
    if photo_path and Path(photo_path).exists():
        try:
            return _cover_crop(Image.open(photo_path).convert("RGB"), *size)
        except Exception:
            pass
    c = GROUP_COLORS.get(group, DEFAULT_GROUP_COLOR)
    dark = tuple(max(0, int(v * 0.45)) for v in c)
    return _vgrad(size, c, dark)


def _brand_footer(draw: ImageDraw.ImageDraw, text: str = ""):
    text = text or handle_tag()
    f = _font("Medium", 34)
    w = draw.textlength(text, font=f)
    draw.text(((CANVAS[0] - w) / 2, CANVAS[1] - 110), text, font=f, fill=MUTED)


# ─────────────────────────────────────────────────────────────────────────────
def make_text_cover(title_lines: List[str], sub: str, out: Path,
                    kicker: str = "", accent_line_idx: int = -1) -> Path:
    """텍스트 표지. accent_line_idx 줄은 그라디언트 대신 골드로 강조."""
    img = _base()
    draw = ImageDraw.Draw(img)
    n = len(title_lines)
    f_title = _font("Bold", 110 if n <= 2 else 92)
    f_kick = _font("SemiBold", 44)
    f_sub = _font("Medium", 46)

    total_h = n * f_title.size * 1.25 + (90 if kicker else 0) + 120
    y = int((CANVAS[1] - total_h) / 2) - 60
    if kicker:
        # 필 배지
        w = draw.textlength(kicker, font=f_kick)
        x0 = (CANVAS[0] - w) / 2 - 34
        draw.rounded_rectangle([x0, y, x0 + w + 68, y + 84], radius=42,
                               outline=ACCENT, width=3)
        draw.text(((CANVAS[0] - w) / 2, y + 16), kicker, font=f_kick, fill=(233, 213, 255))
        y += 150
    for i, line in enumerate(title_lines):
        fill = GOLD if i == accent_line_idx else INK
        y = _center(draw, y, line, f_title, fill=fill)
    y += 40
    _center(draw, y, sub, f_sub, fill=MUTED)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_balance_card(q_num: int, q_total: int, question: str,
                      opt_a: str, opt_b: str, out: Path) -> Path:
    """상하 2분할 밸런스게임. 위=1(보라) / 아래=2(핑크), 중앙 VS."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_q = _font("SemiBold", 52)
    f_opt = _font("Bold", 72)
    f_num = _font("Bold", 60)
    f_tag = _font("Medium", 38)

    _center(draw, 170, f"Q{q_num}/{q_total}", f_tag, fill=MUTED)
    _center(draw, 240, question, f_q)

    mid = CANVAS[1] // 2 + 60
    panel_m, panel_h = 70, 520
    # 옵션 패널 (1: 위 / 2: 아래)
    for idx, (label, y0, color) in enumerate(
            [(opt_a, mid - panel_h - 40, ACCENT), (opt_b, mid + 40, ACCENT2)]):
        y1 = y0 + panel_h
        draw.rounded_rectangle([panel_m, y0, CANVAS[0] - panel_m, y1], radius=36,
                               fill=tuple(int(v * 0.28) for v in color),
                               outline=color, width=4)
        # 번호 원
        cx, cy = CANVAS[0] // 2, y0 + 120
        draw.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=color)
        nw = draw.textlength(str(idx + 1), font=f_num)
        draw.text((cx - nw / 2, cy - f_num.size * 0.58), str(idx + 1), font=f_num, fill=(255,) * 3)
        # 옵션 텍스트 (2줄 지원)
        lines = _wrap(draw, label, f_opt, CANVAS[0] - panel_m * 2 - 80)
        ty = y0 + 220 if len(lines) > 1 else y0 + 260
        for ln in lines[:2]:
            ty = _center(draw, ty, ln, f_opt)
    # VS
    f_vs = _font("Bold", 84)
    vw = draw.textlength("VS", font=f_vs)
    draw.text(((CANVAS[0] - vw) / 2, mid - 52), "VS", font=f_vs, fill=GOLD)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def _wrap(draw, text, font, max_w) -> List[str]:
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [text]


def make_member_photo_card(photo_path: Optional[str], name: str, group: str,
                           out: Path, sub: str = "", big_text: str = "") -> Path:
    """실물사진 풀블리드 + 하단 그라디언트 + 이름. big_text 는 상단 대형 라벨
    (카운트다운 순위 등)."""
    img = _photo_or_gradient(photo_path, group, CANVAS)
    # 하단 가독성 그라디언트
    grad = Image.new("L", (1, 500))
    for y in range(500):
        grad.putpixel((0, y), int(210 * (y / 499)))
    alpha = grad.resize((CANVAS[0], 500))
    black = Image.new("RGB", (CANVAS[0], 500), (5, 5, 10))
    img.paste(black, (0, CANVAS[1] - 500), alpha)

    draw = ImageDraw.Draw(img)
    if big_text:
        f_big = _font("Bold", 200)
        # 상단 배지 배경
        w = draw.textlength(big_text, font=f_big)
        draw.text((70, 150), big_text, font=f_big, fill=GOLD,
                  stroke_width=8, stroke_fill=(5, 5, 10))
    f_name = _font("Bold", 92)
    f_grp = _font("SemiBold", 46)
    nw = draw.textlength(name, font=f_name)
    draw.text(((CANVAS[0] - nw) / 2, CANVAS[1] - 360), name, font=f_name, fill=INK)
    gw = draw.textlength(group, font=f_grp)
    draw.text(((CANVAS[0] - gw) / 2, CANVAS[1] - 240), group, font=f_grp,
              fill=GROUP_COLORS.get(group, DEFAULT_GROUP_COLOR))
    if sub:
        f_sub = _font("Medium", 38)
        sw = draw.textlength(sub, font=f_sub)
        draw.text(((CANVAS[0] - sw) / 2, CANVAS[1] - 165), sub, font=f_sub, fill=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_group_rank_card(photo_path: Optional[str], rank: int, name: str,
                         name_en: str, sub: str, out: Path,
                         kicker: str = "신인 걸그룹 브랜드평판") -> Path:
    """그룹 랭킹 카드 — 가로형 '단체 사진'용.

    커먼즈의 그룹 사진은 대부분 가로형이라 풀블리드(cover crop)로 쓰면 멤버가
    잘려나간다. 대신 원본 비율을 살린 가로 밴드로 중앙 배치하고 위(순위)/아래
    (그룹명·지수)에 텍스트를 둔다. photo_path 가 None 이면 그룹 컬러 그라디언트.
    """
    img = _base()
    draw = ImageDraw.Draw(img)

    # 상단: 킥커 + 대형 순위
    f_kick = _font("SemiBold", 42)
    _center(draw, 130, kicker, f_kick, fill=MUTED)
    f_big = _font("Bold", 230)
    rank_txt = str(rank)
    rw = draw.textlength(rank_txt, font=f_big)
    draw.text(((CANVAS[0] - rw) / 2, 190), rank_txt, font=f_big, fill=GOLD,
              stroke_width=8, stroke_fill=(5, 5, 10))

    # 중앙: 사진 밴드 (원본 비율 유지, 높이 상한만 적용)
    band_top, band_max_h = 540, 780
    if photo_path and Path(photo_path).exists():
        try:
            src = Image.open(photo_path).convert("RGB")
            bw = CANVAS[0]
            bh = min(band_max_h, int(bw * src.size[1] / src.size[0]))
            band = _cover_crop(src, bw, bh)
        except Exception:
            band = _photo_or_gradient(None, name, (CANVAS[0], band_max_h))
            bh = band_max_h
    else:
        band = _photo_or_gradient(None, name, (CANVAS[0], band_max_h))
        bh = band_max_h
    by = band_top + (band_max_h - bh) // 2
    img.paste(band, (0, by))
    draw.line([(0, by - 4), (CANVAS[0], by - 4)], fill=ACCENT, width=4)
    draw.line([(0, by + bh), (CANVAS[0], by + bh)], fill=ACCENT2, width=4)

    # 하단: 그룹명 · 영문명 · 지수
    y = band_top + band_max_h + 90
    f_name = _font("Bold", 100)
    y = _center(draw, y, name, f_name)
    if name_en:
        f_en = _font("SemiBold", 46)
        y = _center(draw, y + 6, name_en, f_en,
                    fill=GROUP_COLORS.get(name, (196, 181, 253)))
    if sub:
        f_sub = _font("Medium", 42)
        _center(draw, y + 18, sub, f_sub, fill=MUTED)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_unit_grid_card(rows: List[List[dict]], out: Path,
                        title: str = "나만의 드림 유닛",
                        rule: str = "각 줄에서 1명씩 — 예: 1-3-2-1") -> Path:
    """4행 x 3열 그리드. rows[r][c] = {photo_path, name, group}.
    각 행 왼쪽에 행 번호, 각 셀 위에 열 번호(1/2/3) + 아래 이름."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_title = _font("Bold", 84)
    f_rule = _font("Medium", 42)
    _center(draw, 130, title, f_title)
    _center(draw, 250, rule, f_rule, fill=MUTED)

    grid_top, grid_bot = 360, CANVAS[1] - 170
    row_label_w = 90
    gx0, gx1 = 40 + row_label_w, CANVAS[0] - 40
    n_rows, n_cols = len(rows), 3
    gap = 14
    cw = (gx1 - gx0 - gap * (n_cols - 1)) // n_cols
    ch = (grid_bot - grid_top - gap * (n_rows - 1)) // n_rows
    f_row = _font("Bold", 64)
    f_name = _font("SemiBold", 34)
    f_col = _font("Bold", 36)

    for r, row in enumerate(rows):
        y0 = grid_top + r * (ch + gap)
        # 행 번호
        draw.text((44, y0 + ch // 2 - 40), f"{r + 1}", font=f_row, fill=GOLD)
        for c, cell in enumerate(row):
            x0 = gx0 + c * (cw + gap)
            tile = _photo_or_gradient(cell.get("photo_path"), cell.get("group", ""), (cw, ch))
            # 하단 이름 가독 그라디언트
            g = Image.new("L", (1, 110))
            for y in range(110):
                g.putpixel((0, y), int(220 * (y / 109)))
            a = g.resize((cw, 110))
            b = Image.new("RGB", (cw, 110), (5, 5, 10))
            tile.paste(b, (0, ch - 110), a)
            # 라운드 마스크
            mask = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw, ch], radius=22, fill=255)
            img.paste(tile, (x0, y0), mask)
            td = ImageDraw.Draw(img)
            # 열 번호 뱃지 (첫 행에만)
            if r == 0:
                td.text((x0 + 14, y0 + 10), f"{c + 1}", font=f_col, fill=GOLD,
                        stroke_width=4, stroke_fill=(5, 5, 10))
            name = cell.get("name", "")
            nw = td.textlength(name, font=f_name)
            td.text((x0 + (cw - nw) / 2, y0 + ch - 56), name, font=f_name, fill=INK)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_duo_card(num: int, group: str, members: List[dict], out: Path,
                  tagline: str = "") -> Path:
    """케미 투표 후보 카드 — 같은 그룹 2인 나란히. members[i] = {photo_path, name}."""
    img = _base()
    draw = ImageDraw.Draw(img)
    gc = GROUP_COLORS.get(group, DEFAULT_GROUP_COLOR)
    f_num = _font("Bold", 96)
    f_grp = _font("Bold", 66)
    f_name = _font("SemiBold", 48)
    f_tag = _font("Medium", 42)

    # 번호 원
    cx = CANVAS[0] // 2
    draw.ellipse([cx - 74, 130, cx + 74, 278], fill=gc)
    nw = draw.textlength(str(num), font=f_num)
    draw.text((cx - nw / 2, 148), str(num), font=f_num, fill=(255,) * 3)
    _center(draw, 320, group, f_grp, fill=gc)

    # 2인 사진 나란히
    pw, ph = 470, 940
    py = 470
    for i, m in enumerate(members[:2]):
        x0 = 45 + i * (pw + 50)
        tile = _photo_or_gradient(m.get("photo_path"), group, (pw, ph))
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], radius=30, fill=255)
        img.paste(tile, (x0, py), mask)
        d2 = ImageDraw.Draw(img)
        name = m.get("name", "")
        w = d2.textlength(name, font=f_name)
        d2.rounded_rectangle([x0 + (pw - w) / 2 - 22, py + ph + 18,
                              x0 + (pw + w) / 2 + 22, py + ph + 90],
                             radius=18, fill=(30, 28, 44))
        d2.text((x0 + (pw - w) / 2, py + ph + 28), name, font=f_name, fill=INK)
    if tagline:
        _center(draw, py + ph + 130, tagline, f_tag, fill=MUTED)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_result_bar_card(title: str, items: List[dict], out: Path,
                         sub: str = "") -> Path:
    """결과 카드 — items = [{label, pct, color?}] 상위부터. 가로 바."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_title = _font("Bold", 80)
    f_label = _font("SemiBold", 48)
    f_pct = _font("Bold", 52)
    f_sub = _font("Medium", 40)
    y = _center(draw, 160, title, f_title)
    if sub:
        y = _center(draw, y + 10, sub, f_sub, fill=MUTED)
    y += 70
    bar_x0, bar_x1 = 90, CANVAS[0] - 90
    bw = bar_x1 - bar_x0
    for i, it in enumerate(items):
        color = it.get("color") or (GOLD if i == 0 else ACCENT)
        pct = max(0.0, min(100.0, float(it["pct"])))
        draw.text((bar_x0, y), it["label"], font=f_label, fill=INK)
        pw = draw.textlength(f"{pct:.0f}%", font=f_pct)
        draw.text((bar_x1 - pw, y - 6), f"{pct:.0f}%", font=f_pct, fill=color)
        by = y + 78
        draw.rounded_rectangle([bar_x0, by, bar_x1, by + 46], radius=23, fill=BAR_BG)
        fill_w = int(bw * pct / 100)
        if fill_w > 46:
            draw.rounded_rectangle([bar_x0, by, bar_x0 + fill_w, by + 46], radius=23, fill=color)
        y = by + 130
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_cta_card(lines: List[str], out: Path, emphasis: str = "") -> Path:
    """마무리 참여 유도 카드. emphasis 는 골드 대형 라인."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_emp = _font("Bold", 96)
    f_line = _font("SemiBold", 54)
    total = (110 if emphasis else 0) + len(lines) * 78
    y = (CANVAS[1] - total) // 2 - 40
    if emphasis:
        y = _center(draw, y, emphasis, f_emp, fill=GOLD) + 30
    for ln in lines:
        y = _center(draw, y, ln, f_line) + 8
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_calendar_card(period: str, entries: list, out: Path,
                       disclaimer: str = "공식 발표 기준 · 일정은 변동될 수 있음") -> Path:
    """컴백 캘린더 리스트 카드 — 저장형 자산 (2026-W34 트렌드 스카우트 채택안 1번).
    entries[i] = {date:'YYYY-MM-DD', name, detail, kind}. 최대 10건/장(9건↑은 행 축소)."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_title = _font("Bold", 92)
    f_sub = _font("Medium", 40)
    f_date = _font("Bold", 46)
    f_name = _font("Bold", 56)
    f_detail = _font("Medium", 36)
    f_kind = _font("SemiBold", 30)
    f_disc = _font("Medium", 30)

    _center(draw, 140, "걸그룹 컴백 캘린더", f_title)
    _center(draw, 265, period, f_sub, fill=GOLD)

    # 8건까지 170px, 그 이상(최대 10건)은 행 높이를 줄여 디스클레이머 영역
    # (CANVAS 높이 -210) 안에 들어가게 한다. 2026-10: 9건에서 마지막 줄이
    # 잘리고 디스클레이머와 겹쳤던 문제.
    shown = entries[:10]
    y = 420
    avail = (CANVAS[1] - 240) - y
    row_h = min(170, avail // max(1, len(shown)))
    if row_h < 150:
        f_name = _font("Bold", 48)
        f_detail = _font("Medium", 32)
    for e in shown:
        mm, dd = e["date"][5:7], e["date"][8:10]
        # 날짜 배지
        draw.rounded_rectangle([70, y, 250, y + 110], radius=20,
                               fill=(30, 28, 44), outline=ACCENT, width=3)
        ds = f"{int(mm)}/{int(dd)}"
        w = draw.textlength(ds, font=f_date)
        draw.text((160 - w / 2, y + 30), ds, font=f_date, fill=INK)
        # 이름 + 상세
        draw.text((290, y), e["name"], font=f_name, fill=INK)
        draw.text((290, y + 70), e.get("detail", ""), font=f_detail, fill=MUTED)
        # 종류 태그 (데뷔/컴백/발매)
        kind = e.get("kind", "")
        if kind:
            kw = draw.textlength(kind, font=f_kind)
            kx = CANVAS[0] - 80 - kw
            color = ACCENT2 if kind == "데뷔" else ACCENT
            draw.rounded_rectangle([kx - 20, y + 8, kx + kw + 20, y + 62],
                                   radius=16, outline=color, width=3)
            draw.text((kx, y + 18), kind, font=f_kind, fill=INK)
        y += row_h

    _center(draw, CANVAS[1] - 210, disclaimer, f_disc, fill=MUTED)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_quiz_card(q_num: int, q_total: int, question: str, options: list,
                   out: Path, answer_idx: int = -1, countdown: str = "") -> Path:
    """상식 등급전 문항 카드 (스카우트 채택안 3번). answer_idx>=0 면 정답 리빌 버전
    (정답 옵션만 골드 하이라이트). options 는 4개."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_tag = _font("Medium", 40)
    f_q = _font("Bold", 62)
    f_opt = _font("SemiBold", 48)
    f_num = _font("Bold", 44)

    _center(draw, 150, f"Q{q_num}/{q_total}" + (f"  ·  {countdown}" if countdown else ""),
            f_tag, fill=MUTED)
    qy = 260
    for line in _wrap(draw, question, f_q, CANVAS[0] - 140)[:3]:
        qy = _center(draw, qy, line, f_q)

    y = max(qy + 60, 640)
    for i, opt in enumerate(options[:4]):
        is_answer = (i == answer_idx)
        color = GOLD if is_answer else (BAR_BG if answer_idx >= 0 else ACCENT)
        fill = (60, 52, 20) if is_answer else (26, 24, 38)
        draw.rounded_rectangle([90, y, CANVAS[0] - 90, y + 150], radius=26,
                               fill=fill, outline=color, width=4 if is_answer else 3)
        draw.ellipse([120, y + 45, 180, y + 105], fill=color)
        nw = draw.textlength(str(i + 1), font=f_num)
        draw.text((150 - nw / 2, y + 50), str(i + 1), font=f_num, fill=(20, 20, 25))
        tfill = GOLD if is_answer else (INK if answer_idx < 0 else MUTED)
        draw.text((215, y + 48), opt[:18], font=f_opt, fill=tfill)
        y += 185

    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def split_emojis(text: str) -> List[str]:
    """이모지 문자열 → 개별 이모지 리스트 (FE0F/키캡/스킨톤 수식자는 앞 글자에 붙임)."""
    out: List[str] = []
    for ch in text:
        cp = ord(ch)
        if out and (cp in (0xFE0F, 0x20E3) or 0x1F3FB <= cp <= 0x1F3FF):
            out[-1] += ch
        elif ch.strip():
            out.append(ch)
    return out


def make_emoji_quiz_card(q_num: int, q_total: int, emoji_text: str, options: list,
                         out: Path, answer_idx: int = -1, countdown: str = "",
                         hint: str = "") -> Path:
    """이모지 → 걸그룹 맞히기 문항 카드 (벤치마크: YT 이모지 퀴즈 75만/42만 조회).

    이모지는 Twemoji PNG(make_comparison_matrix._get_emoji_image)로 그린다 —
    Pretendard 는 이모지 글리프가 없어 텍스트로 찍으면 □ 가 나온다. 한 개라도
    이미지를 못 받으면 RuntimeError → 호출자가 게시를 중단한다 (깨진 카드 방지).
    """
    from make_comparison_matrix import _get_emoji_image
    img = _base()
    draw = ImageDraw.Draw(img)
    f_tag = _font("Medium", 40)
    f_q = _font("Bold", 56)
    f_opt = _font("SemiBold", 48)
    f_num = _font("Bold", 44)
    f_hint = _font("Medium", 38)

    _center(draw, 150, f"Q{q_num}/{q_total}" + (f"  ·  {countdown}" if countdown else ""),
            f_tag, fill=MUTED)
    _center(draw, 230, "이 이모지는 어떤 걸그룹?", f_q)

    emojis = split_emojis(emoji_text)
    size = 220 if len(emojis) <= 3 else 170
    gap = 40
    total_w = len(emojis) * size + (len(emojis) - 1) * gap
    x = (CANVAS[0] - total_w) // 2
    ey = 360
    for e in emojis:
        em = _get_emoji_image(e, size)
        if em is None:
            raise RuntimeError(f"이모지 이미지 로드 실패: {e!r} (Q{q_num})")
        img.paste(em, (x, ey), em)
        x += size + gap

    y = 660
    for i, opt in enumerate(options[:4]):
        is_answer = (i == answer_idx)
        color = GOLD if is_answer else (BAR_BG if answer_idx >= 0 else ACCENT)
        fill = (60, 52, 20) if is_answer else (26, 24, 38)
        draw.rounded_rectangle([90, y, CANVAS[0] - 90, y + 150], radius=26,
                               fill=fill, outline=color, width=4 if is_answer else 3)
        draw.ellipse([120, y + 45, 180, y + 105], fill=color)
        nw = draw.textlength(str(i + 1), font=f_num)
        draw.text((150 - nw / 2, y + 50), str(i + 1), font=f_num, fill=(20, 20, 25))
        tfill = GOLD if is_answer else (INK if answer_idx < 0 else MUTED)
        draw.text((215, y + 48), opt[:18], font=f_opt, fill=tfill)
        y += 185
    if answer_idx >= 0 and hint:
        _center(draw, y + 20, hint, f_hint, fill=MUTED)

    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_bingo_card(title: str, items: List[str], out: Path,
                    kicker: str = "", rule: str = "해당하는 칸 체크 → 몇 칸?") -> Path:
    """덕질 체크리스트 빙고 5×5 (스카우트 2026-W40 채택안 1).

    items 는 25개, index 12 는 가운데 FREE 칸. 사진·인물 0 — 텍스트 타일만.
    저장해서 캡처·체크하도록 타일 글씨를 크게, 줄바꿈은 2줄까지.
    """
    assert len(items) == 25, "bingo needs exactly 25 items"
    img = _base()
    draw = ImageDraw.Draw(img)
    f_kick = _font("SemiBold", 40)
    f_title = _font("Bold", 84)
    f_rule = _font("Medium", 40)
    y = 110
    if kicker:
        y = _center(draw, y, kicker, f_kick, fill=(196, 181, 253))
    y = _center(draw, y + 4, title, f_title)
    _center(draw, y + 2, rule, f_rule, fill=MUTED)

    n = 5
    margin, gap = 36, 10
    gx0, gx1 = margin, CANVAS[0] - margin
    cw = (gx1 - gx0 - gap * (n - 1)) // n
    ch = cw  # 정사각 타일
    grid_top = 470
    f_cell = _font("SemiBold", 27)
    f_free = _font("Bold", 44)
    for idx, text in enumerate(items):
        r, c = divmod(idx, n)
        x0 = gx0 + c * (cw + gap)
        y0 = grid_top + r * (ch + gap)
        is_free = idx == 12
        fill = (60, 52, 20) if is_free else (28, 26, 42)
        outline = GOLD if is_free else (70, 66, 96)
        draw.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=18, fill=fill,
                               outline=outline, width=2)
        if is_free:
            w = draw.textlength("FREE", font=f_free)
            draw.text((x0 + (cw - w) / 2, y0 + ch / 2 - 26), "FREE", font=f_free, fill=GOLD)
            continue
        lines = _wrap(draw, text, f_cell, cw - 18)
        if len(lines) > 3:  # 공백 없는 긴 문구 — 글자 단위 폴백
            lines, cur = [], ""
            for chx in text:
                if draw.textlength(cur + chx, font=f_cell) <= cw - 18:
                    cur += chx
                else:
                    lines.append(cur); cur = chx
            if cur:
                lines.append(cur)
        lines = lines[:3]
        lh = f_cell.size * 1.25
        ty = y0 + (ch - lh * len(lines)) / 2
        for ln in lines:
            w = draw.textlength(ln, font=f_cell)
            draw.text((x0 + (cw - w) / 2, ty), ln, font=f_cell, fill=INK)
            ty += lh
    # 하단 안내
    f_hint = _font("Medium", 36)
    _center(draw, grid_top + n * (ch + gap) + 24, f"저장 → 캡처해서 체크 → 스토리에 {handle_tag()}", f_hint, fill=MUTED)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_bingo_score_card(tiers: list, out: Path, title: str = "몇 칸 체크했나요?") -> Path:
    """빙고 점수 → 등급 해설 카드. tiers = [{min,max,name,desc}]."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_title = _font("Bold", 84)
    f_range = _font("Bold", 52)
    f_name = _font("Bold", 64)
    f_desc = _font("Medium", 38)
    y = _center(draw, 170, title, f_title)
    _center(draw, y + 4, "댓글에 숫자만 남겨주세요 (0~25)", _font("Medium", 42), fill=MUTED)
    y = 480
    colors = [(124, 58, 237), (14, 165, 233), (219, 39, 119), (250, 204, 21)]
    for i, t in enumerate(tiers[:4]):
        color = colors[i % len(colors)]
        draw.rounded_rectangle([70, y, CANVAS[0] - 70, y + 250], radius=30,
                               fill=tuple(int(v * 0.22) for v in color), outline=color, width=3)
        draw.text((110, y + 34), f"{t['min']}~{t['max']}칸", font=f_range, fill=color)
        draw.text((110, y + 100), t["name"], font=f_name, fill=INK)
        draw.text((110, y + 186), t["desc"], font=f_desc, fill=MUTED)
        y += 290
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def make_pick3_card(question: str, highlight: str, picks: List[dict], out: Path,
                    footer_q: str = "당신의 선택은?", scene_path: Optional[str] = None) -> Path:
    """'딱 한 명' 3지선다 카드 (레퍼런스 @soominiverse 스타일: 흰 배경 + 굵은 검정
    헤드라인 + 빨강 강조, A/B/C 3열 실사, 하단 '이유는 댓글로').

    picks = [{label:'A', name, group, photo_path}] × 3. 9:16 릴스용.
    """
    W, H = CANVAS
    img = Image.new("RGB", CANVAS, (246, 244, 240))
    draw = ImageDraw.Draw(img)
    RED = (214, 32, 39)
    BLACK = (17, 17, 20)
    f_q = _font("Bold", 76)
    # 헤드라인 2~3줄, 강조어는 빨강
    import re as _re

    def _wrap_q(font):
        # 쉼표에서 먼저 끊고, '딱 한 명X' 는 한 덩어리로 유지(어절 중간 줄바꿈 방지).
        out = []
        for seg in [x.strip() for x in question.split(",") if x.strip()]:
            seg = seg + ("," if seg != question.split(",")[-1].strip() else "")
            toks = _re.findall(r"딱 한 명\S*|\S+", seg)
            cur = ""
            for t in toks:
                cand = (cur + " " + t).strip()
                if draw.textlength(cand, font=font) <= W - 100 or not cur:
                    cur = cand
                else:
                    out.append(cur); cur = t
            if cur:
                out.append(cur)
        return out

    lines = _wrap_q(f_q)
    while (len(lines) > 3 or any(draw.textlength(l, font=f_q) > W - 60 for l in lines)) and f_q.size > 52:
        f_q = _font("Bold", f_q.size - 6)
        lines = _wrap_q(f_q)
    y = 150
    for ln in lines[:3]:
        lw = draw.textlength(ln, font=f_q)
        x = (W - lw) / 2
        if highlight and highlight in ln:
            pre, post = ln.split(highlight, 1)
            for seg, col in ((pre, BLACK), (highlight, RED), (post, BLACK)):
                if seg:
                    draw.text((x, y), seg, font=f_q, fill=col)
                    x += draw.textlength(seg, font=f_q)
        else:
            draw.text((x, y), ln, font=f_q, fill=BLACK)
        y += int(f_q.size * 1.28)

    if scene_path:
        return _pick3_scene_body(img, draw, y, picks, scene_path, footer_q, out)

    # 3열 실사
    top = max(y + 50, 520)
    gap, mx = 14, 30
    cw = (W - mx * 2 - gap * 2) // 3
    ch = 760
    colors = [(37, 99, 235), (219, 39, 119), (234, 179, 8)]
    f_lab = _font("Bold", 52)
    f_name = _font("Bold", 50)
    f_grp = _font("Medium", 32)
    for i, p in enumerate(picks[:3]):
        x0 = mx + i * (cw + gap)
        tile = _photo_or_gradient(p.get("photo_path"), p.get("group", ""), (cw, ch))
        img.paste(tile, (x0, top))
        # 라벨 바
        draw.rectangle([x0, top, x0 + cw, top + 70], fill=colors[i])
        lw = draw.textlength(p["label"], font=f_lab)
        draw.text((x0 + (cw - lw) / 2, top + 6), p["label"], font=f_lab, fill=(255, 255, 255))
        # 이름 / 그룹
        nm = f"{p['label']}. {p['name']}"
        nw = draw.textlength(nm, font=f_name)
        draw.text((x0 + (cw - nw) / 2, top + ch + 22), nm, font=f_name, fill=BLACK)
        gl = f"({p.get('group', '')})"
        gw = draw.textlength(gl, font=f_grp)
        draw.text((x0 + (cw - gw) / 2, top + ch + 86), gl, font=f_grp, fill=(110, 110, 120))

    # 하단 CTA
    f_cta = _font("Bold", 66)
    f_sub = _font("SemiBold", 40)
    cy = top + ch + 170
    cw2 = draw.textlength(footer_q, font=f_cta)
    draw.text(((W - cw2) / 2, cy), footer_q, font=f_cta, fill=BLACK)
    sub = "A · B · C 이유는 댓글로 — 친구 소환해서 대결"
    sw = draw.textlength(sub, font=f_sub)
    draw.text(((W - sw) / 2, cy + 92), sub, font=f_sub, fill=RED)
    hl = handle_tag()
    f_h = _font("Medium", 32)
    hw = draw.textlength(hl, font=f_h)
    draw.text(((W - hw) / 2, H - 90), hl, font=f_h, fill=(140, 140, 150))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


def _pick3_scene_body(img, draw, y, picks, scene_path, footer_q, out):
    """장면판 본문: AI 장면 일러스트(인물 없음) 밴드 + A/B/C 이름 카드.

    실존 인물 얼굴을 쓰지 않으므로 커먼즈 실사 풀(30명) 제약 없이 검증 로스터
    전체 성인 멤버를 출제할 수 있다.
    """
    W, H = CANVAS
    BLACK = (17, 17, 20)
    RED = (214, 32, 39)
    top = max(y + 40, 470)
    band_h = 608
    try:
        sc = Image.open(scene_path).convert("RGB")
        sc = _cover_crop(sc, W - 60, band_h)
        mask = Image.new("L", (W - 60, band_h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 60, band_h], radius=28, fill=255)
        img.paste(sc, (30, top), mask)
    except Exception:
        draw.rounded_rectangle([30, top, W - 30, top + band_h], radius=28, fill=(230, 226, 220))
    colors = [(37, 99, 235), (219, 39, 119), (234, 179, 8)]
    f_lab = _font("Bold", 64)
    f_name = _font("Bold", 56)
    f_grp = _font("Medium", 34)
    cy0 = top + band_h + 34
    gap, mx = 14, 30
    cw = (W - mx * 2 - gap * 2) // 3
    ch = 300
    for i, p in enumerate(picks[:3]):
        x0 = mx + i * (cw + gap)
        draw.rounded_rectangle([x0, cy0, x0 + cw, cy0 + ch], radius=24, fill=(255, 255, 255),
                               outline=colors[i], width=5)
        draw.rounded_rectangle([x0, cy0, x0 + cw, cy0 + 86], radius=24, fill=colors[i])
        draw.rectangle([x0, cy0 + 50, x0 + cw, cy0 + 86], fill=colors[i])
        lw = draw.textlength(p["label"], font=f_lab)
        draw.text((x0 + (cw - lw) / 2, cy0 + 6), p["label"], font=f_lab, fill=(255, 255, 255))
        fn = f_name
        while draw.textlength(p["name"], font=fn) > cw - 30 and fn.size > 36:
            fn = _font("Bold", fn.size - 4)
        nw = draw.textlength(p["name"], font=fn)
        draw.text((x0 + (cw - nw) / 2, cy0 + 118), p["name"], font=fn, fill=BLACK)
        gl = p.get("group", "")
        fg = f_grp
        while draw.textlength(gl, font=fg) > cw - 30 and fg.size > 24:
            fg = _font("Medium", fg.size - 2)
        gw = draw.textlength(gl, font=fg)
        draw.text((x0 + (cw - gw) / 2, cy0 + 200), gl, font=fg, fill=(110, 110, 120))
    f_cta = _font("Bold", 66)
    f_sub = _font("SemiBold", 40)
    cy = cy0 + ch + 60
    cw2 = draw.textlength(footer_q, font=f_cta)
    draw.text(((W - cw2) / 2, cy), footer_q, font=f_cta, fill=BLACK)
    sub = "A · B · C 이유는 댓글로 — 친구 소환해서 대결"
    sw = draw.textlength(sub, font=f_sub)
    draw.text(((W - sw) / 2, cy + 92), sub, font=f_sub, fill=RED)
    f_h = _font("Medium", 30)
    note = f"장면 일러스트: AI 생성 · {handle_tag()}"
    hw = draw.textlength(note, font=f_h)
    draw.text(((W - hw) / 2, H - 90), note, font=f_h, fill=(140, 140, 150))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


# ── VS 카드 장식 헬퍼 (화려한 프레임·글씨 효과) ────────────────────────────

_VS_GOLD_STOPS = [(255, 246, 200), (255, 214, 102), (214, 150, 40), (255, 226, 140)]


def _vs_lin_grad(size, stops, horizontal=False):
    """여러 색 정지점의 선형 그라데이션 RGB 이미지."""
    w, h = size
    n = w if horizontal else h
    col = Image.new("RGB", (n, 1) if horizontal else (1, n))
    px = col.load()
    segs = len(stops) - 1
    for i in range(n):
        t = i / max(n - 1, 1) * segs
        k = min(int(t), segs - 1)
        f = t - k
        a, b = stops[k], stops[k + 1]
        c = tuple(int(a[j] + (b[j] - a[j]) * f) for j in range(3))
        px[(i, 0) if horizontal else (0, i)] = c
    return col.resize((w, h))


def _vs_glow(base, mask, color, radius, strength=1.0):
    """mask(L) 모양대로 color 빛번짐을 base(RGBA) 위에 합성."""
    g = mask.filter(ImageFilter.GaussianBlur(radius))
    if strength != 1.0:
        g = g.point(lambda v: min(255, int(v * strength)))
    layer = Image.new("RGBA", base.size, color + (0,))
    layer.putalpha(g)
    base.alpha_composite(layer)


def _vs_fancy_text(base, xy, text, font, fill_stops=None, fill=None, stroke=6,
                   stroke_col=(40, 8, 16), glow_col=None, glow_r=14, shadow=6, glow_k=1.6):
    """그림자 + 외곽 글로우 + 두꺼운 외곽선 + (그라데이션) 채움 글씨."""
    x, y = xy
    W, H = base.size
    # 그림자
    if shadow:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).text((x + shadow, y + shadow), text, font=font, fill=255,
                               stroke_width=stroke)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.7)))
        base.alpha_composite(sh)
    # 글로우
    if glow_col:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).text((x, y), text, font=font, fill=255, stroke_width=stroke + 4)
        _vs_glow(base, m, glow_col, glow_r, glow_k)
    # 외곽선
    d = ImageDraw.Draw(base)
    d.text((x, y), text, font=font, fill=stroke_col + (255,), stroke_width=stroke,
           stroke_fill=stroke_col + (255,))
    # 채움
    if fill_stops:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).text((x, y), text, font=font, fill=255)
        bb = m.getbbox()
        if bb:
            gw, gh = bb[2] - bb[0], bb[3] - bb[1]
            grad = _vs_lin_grad((gw, gh), fill_stops).convert("RGBA")
            grad.putalpha(m.crop(bb))
            base.alpha_composite(grad, (bb[0], bb[1]))
    else:
        d.text((x, y), text, font=font, fill=(fill or (255, 255, 255)) + (255,))


def _vs_sparkle(draw, cx, cy, r, color):
    """4각 반짝이 별."""
    t = r * 0.22
    draw.polygon([(cx, cy - r), (cx + t, cy - t), (cx + r, cy), (cx + t, cy + t),
                  (cx, cy + r), (cx - t, cy + t), (cx - r, cy), (cx - t, cy - t)], fill=color)


def _vs_burst(cx, cy, r_out, r_in, n=16):
    pts = []
    for i in range(n * 2):
        ang = _m.pi * i / n - _m.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * _m.cos(ang), cy + r * _m.sin(ang)))
    return pts


def make_vs_card_legacy(title: str, question: str, highlight: str, left: dict, right: dict,
                 out: Path, bg_path: Optional[str] = None) -> Path:
    """시즌 1:1 VS 카드 — 화려한 버전 (2026-12-05 운영자 요청: 줌 효과 대신 정지 화면을
    프레임·글씨 효과로 화려하게).

    left/right = {num, name, group, photo_path}. 배경만 AI 이미지(인물 없음),
    인물은 커먼즈 검증 실사만 받는다 — 실존 인물 AI 합성 금지. 사진 자체에는
    필터·변형을 넣지 않고 장식은 프레임·텍스트·배경 레이어에만 둔다.
    """
    W, H = CANVAS
    BURG = (128, 18, 40)
    DARK = (40, 8, 16)
    CREAM = (255, 248, 232)
    SIDE = [(255, 70, 120), (80, 170, 255)]  # 1번 핑크 / 2번 블루 네온
    rng = _rnd.Random(f"{title}|{left.get('name')}|{right.get('name')}")

    if bg_path and Path(bg_path).exists():
        try:
            bg = _cover_crop(Image.open(bg_path).convert("RGB"), W, H)
        except Exception:
            bg = _vgrad(CANVAS, (90, 14, 30), (30, 6, 12))
    else:
        bg = _vgrad(CANVAS, (90, 14, 30), (30, 6, 12))
    bg = Image.blend(bg, Image.new("RGB", CANVAS, (12, 4, 10)), 0.35)
    img = bg.convert("RGBA")

    # 레이아웃 계산 먼저 (질문 줄 수에 따라 사진 위치 결정)
    f_q = _font("Bold", 80)
    lines = [x.strip() for x in question.split(",")]
    lines = [lines[0] + ","] + lines[1:] if len(lines) > 1 else lines
    lines = lines[:2]
    probe = ImageDraw.Draw(img)
    for ln in lines:
        while probe.textlength(ln, font=f_q) > W - 90 and f_q.size > 54:
            f_q = _font("Bold", f_q.size - 4)
    q_top = 290
    q_bottom = q_top + int(f_q.size * 1.28) * len(lines)
    top = max(q_bottom + 50, 560)
    pw, ph, gap = 470, 790, 44
    xs = [(W - pw * 2 - gap) // 2, (W - pw * 2 - gap) // 2 + pw + gap]
    cx, cy = W // 2, top + ph // 2 - 30

    # ① 중앙 방사형 광선 (사진 뒤)
    rays = Image.new("L", CANVAS, 0)
    rd = ImageDraw.Draw(rays)
    for i in range(24):
        a0 = 2 * _m.pi * i / 24
        a1 = a0 + _m.pi / 40
        R = 1500
        rd.polygon([(cx, cy), (cx + R * _m.cos(a0), cy + R * _m.sin(a0)),
                    (cx + R * _m.cos(a1), cy + R * _m.sin(a1))], fill=70)
    rays = rays.filter(ImageFilter.GaussianBlur(6))
    _vs_glow(img, rays, (255, 220, 140), 1, 1.0)
    # 중앙 후광
    halo = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(halo).ellipse([cx - 360, cy - 360, cx + 360, cy + 360], fill=150)
    _vs_glow(img, halo, (255, 200, 120), 120, 1.0)

    # ② 보케 점 + 반짝이
    bok = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bok)
    for _ in range(46):
        x, y = rng.randint(0, W), rng.randint(0, H)
        r = rng.randint(4, 16)
        c = rng.choice([(255, 225, 150), (255, 160, 190), (170, 210, 255)])
        bd.ellipse([x - r, y - r, x + r, y + r], fill=c + (rng.randint(60, 140),))
    img.alpha_composite(bok.filter(ImageFilter.GaussianBlur(2)))

    draw = ImageDraw.Draw(img)

    # ③ 상단 리본 배너 (꼬리 달린 리본 + 금색 이중 테두리 + 금박 글씨)
    f_t = _font("Bold", 70)
    tw = draw.textlength(title, font=f_t)
    bx0, bx1, by0, by1 = (W - tw) / 2 - 80, (W + tw) / 2 + 80, 120, 240
    tail = 70
    for sgn, xe in ((-1, bx0), (1, bx1)):
        xo = xe + sgn * tail
        draw.polygon([(xe, by0 + 22), (xo, by0 + 22), (xo - sgn * 26, (by0 + by1) / 2 + 11),
                      (xo, by1 + 22), (xe, by1 + 22)], fill=(92, 10, 26))
    m = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(m).rounded_rectangle([bx0, by0, bx1, by1], radius=26, fill=255)
    _vs_glow(img, m, (255, 210, 120), 22, 1.2)
    rib = _vs_lin_grad((int(bx1 - bx0), by1 - by0), [(176, 30, 58), (120, 14, 36), (90, 8, 26)])
    rm = Image.new("L", rib.size, 0)
    ImageDraw.Draw(rm).rounded_rectangle([0, 0, rib.size[0] - 1, rib.size[1] - 1], radius=26, fill=255)
    img.paste(rib, (int(bx0), by0), rm)
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=26, outline=(255, 214, 102), width=6)
    draw.rounded_rectangle([bx0 + 12, by0 + 12, bx1 - 12, by1 - 12], radius=18,
                           outline=(255, 236, 170), width=2)
    _vs_fancy_text(img, ((W - tw) / 2, by0 + 16), title, f_t, fill_stops=_VS_GOLD_STOPS,
                   stroke=4, stroke_col=DARK, shadow=4)
    draw = ImageDraw.Draw(img)
    for sx in (bx0 - tail - 30, bx1 + tail + 30):
        _vs_sparkle(draw, sx, by0 + 30, 22, (255, 240, 190))

    # ④ 질문 — 흰 글씨 + 강조어 금박 그라데이션, 굵은 외곽선·글로우
    y = q_top
    for ln in lines:
        lw = draw.textlength(ln, font=f_q)
        x = (W - lw) / 2
        parts = ln.split(highlight, 1) if highlight and highlight in ln else [ln]
        segs = ([(parts[0], False), (highlight, True), (parts[1], False)]
                if len(parts) == 2 else [(ln, False)])
        for seg, is_hl in segs:
            if seg:
                if is_hl:
                    _vs_fancy_text(img, (x, y), seg, f_q, fill_stops=_VS_GOLD_STOPS, stroke=7,
                                   stroke_col=DARK, glow_col=(255, 190, 80), glow_r=16)
                else:
                    _vs_fancy_text(img, (x, y), seg, f_q, fill=(255, 255, 255), stroke=7,
                                   stroke_col=DARK, glow_col=(255, 210, 140), glow_r=18,
                                   glow_k=0.7)
                x += draw.textlength(seg, font=f_q)
        y += int(f_q.size * 1.28)
    draw = ImageDraw.Draw(img)

    # ⑤ 좌우 사진 패널 — 네온 글로우 + 금색 그라데이션 이중 프레임 + 모서리 장식
    for idx, (x0, who) in enumerate(zip(xs, (left, right))):
        side = SIDE[idx]
        fm = Image.new("L", CANVAS, 0)
        ImageDraw.Draw(fm).rounded_rectangle([x0 - 8, top - 8, x0 + pw + 8, top + ph + 8],
                                             radius=40, fill=255)
        _vs_glow(img, fm, side, 34, 1.3)
        # 금색 그라데이션 프레임 (사진 바깥 14px)
        fr = 14
        gold = _vs_lin_grad((pw + fr * 2, ph + fr * 2), _VS_GOLD_STOPS + [(190, 130, 30)])
        gm = Image.new("L", gold.size, 0)
        ImageDraw.Draw(gm).rounded_rectangle([0, 0, gold.size[0] - 1, gold.size[1] - 1],
                                             radius=44, fill=255)
        img.paste(gold, (x0 - fr, top - fr), gm)
        tile = _photo_or_gradient(who.get("photo_path"), who.get("group", ""), (pw, ph))
        pm = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(pm).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=32, fill=255)
        img.paste(tile, (x0, top), pm)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([x0 + 6, top + 6, x0 + pw - 6, top + ph - 6], radius=28,
                               outline=(255, 244, 200), width=2)
        # 모서리 다이아 장식
        for (qx, qy) in ((x0 - fr, top - fr), (x0 + pw + fr, top - fr),
                         (x0 - fr, top + ph + fr), (x0 + pw + fr, top + ph + fr)):
            draw.polygon([(qx, qy - 22), (qx + 22, qy), (qx, qy + 22), (qx - 22, qy)],
                         fill=(255, 226, 140), outline=DARK)
            draw.ellipse([qx - 6, qy - 6, qx + 6, qy + 6], fill=side)
        # 번호 메달 (좌상단/우상단)
        mx = x0 + 62 if idx == 0 else x0 + pw - 62
        my = top + 62
        draw.ellipse([mx - 52, my - 52, mx + 52, my + 52], fill=side, outline=(255, 236, 170), width=6)
        f_num = _font("Bold", 70)
        ns = str(who["num"])
        nw = draw.textlength(ns, font=f_num)
        _vs_fancy_text(img, (mx - nw / 2, my - 46), ns, f_num, fill=(255, 255, 255), stroke=4,
                       stroke_col=DARK, shadow=3)
        draw = ImageDraw.Draw(img)
        # 이름판 — 그라데이션 리본 + 금 테두리 + 네온 밑줄
        py0 = top + ph - 60
        plate_w, plate_h = pw - 20, 150
        px0 = x0 + 10
        pg = _vs_lin_grad((plate_w, plate_h), [(170, 26, 56), (110, 12, 34)])
        plm = Image.new("L", (plate_w, plate_h), 0)
        ImageDraw.Draw(plm).rounded_rectangle([0, 0, plate_w - 1, plate_h - 1], radius=28, fill=255)
        img.paste(pg, (px0, py0), plm)
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([px0, py0, px0 + plate_w, py0 + plate_h], radius=28,
                               outline=(255, 214, 102), width=5)
        draw.line([px0 + 60, py0 + plate_h - 18, px0 + plate_w - 60, py0 + plate_h - 18],
                  fill=side, width=5)
        f_n = _font("Bold", 62)
        name = who["name"]
        while draw.textlength(name, font=f_n) > plate_w - 60 and f_n.size > 40:
            f_n = _font("Bold", f_n.size - 4)
        lw = draw.textlength(name, font=f_n)
        _vs_fancy_text(img, (px0 + (plate_w - lw) / 2, py0 + 12), name, f_n,
                       fill=CREAM, stroke=3, stroke_col=DARK, shadow=3)
        draw = ImageDraw.Draw(img)
        f_g = _font("SemiBold", 34)
        g = who.get("group", "")
        gw = draw.textlength(g, font=f_g)
        draw.text((px0 + (plate_w - gw) / 2, py0 + 88), g, font=f_g, fill=(255, 220, 130))

    # ⑥ 가운데 VS — 금색 폭발 배지 + 그라데이션 글씨 + 글로우
    bm = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(bm).polygon(_vs_burst(cx, cy, 150, 112, 18), fill=255)
    _vs_glow(img, bm, (255, 200, 90), 30, 1.6)
    draw = ImageDraw.Draw(img)
    draw.polygon(_vs_burst(cx, cy, 146, 110, 18), fill=(255, 214, 102), outline=DARK)
    draw.ellipse([cx - 100, cy - 100, cx + 100, cy + 100], fill=BURG,
                 outline=(255, 236, 170), width=6)
    f_vs = _font("Bold", 112)
    vw = draw.textlength("VS", font=f_vs)
    _vs_fancy_text(img, (cx - vw / 2, cy - 74), "VS", f_vs,
                   fill_stops=[(255, 255, 255), (255, 226, 140), (255, 170, 60)],
                   stroke=6, stroke_col=DARK, glow_col=(255, 240, 200), glow_r=12, shadow=5)
    draw = ImageDraw.Draw(img)

    # 반짝이 흩뿌리기 — 글씨·사진·버튼 영역은 피한다
    cyb = top + ph + 150
    busy = [(0, by0 - 10, W, by1 + 30), (40, q_top - 20, W - 40, q_bottom + 10),
            (xs[0] - 40, top - 40, xs[1] + pw + 40, top + ph + 120),
            (60, cyb - 40, W - 60, cyb + 210)]
    placed = 0
    for _ in range(80):
        if placed >= 16:
            break
        r = rng.randint(10, 24)
        sx, sy = rng.randint(30, W - 30), rng.randint(120, H - 130)
        if any(a - r < sx < c + r and b - r < sy < d + r for a, b, c, d in busy):
            continue
        _vs_sparkle(draw, sx, sy, r, (255, 240, 190))
        placed += 1

    # ⑦ 하단 CTA — 그라데이션 알약 버튼 + 글로우
    f_c = _font("Bold", 58)
    cta = "1 or 2 댓글로 — 이유도 같이!"
    cw = draw.textlength(cta, font=f_c)
    cx0, cx1 = (W - cw) / 2 - 56, (W + cw) / 2 + 56
    cm = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(cm).rounded_rectangle([cx0, cyb - 18, cx1, cyb + 92], radius=55, fill=255)
    _vs_glow(img, cm, (255, 120, 160), 26, 1.3)
    pill = _vs_lin_grad((int(cx1 - cx0), 110), [SIDE[0], (200, 60, 200), SIDE[1]], horizontal=True)
    pm = Image.new("L", pill.size, 0)
    ImageDraw.Draw(pm).rounded_rectangle([0, 0, pill.size[0] - 1, 109], radius=55, fill=255)
    img.paste(pill, (int(cx0), cyb - 18), pm)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([cx0, cyb - 18, cx1, cyb + 92], radius=55,
                           outline=(255, 244, 210), width=4)
    _vs_fancy_text(img, ((W - cw) / 2, cyb), cta, f_c, fill=(255, 255, 255), stroke=4,
                   stroke_col=DARK, shadow=3)
    f_sub = _font("Bold", 44)
    sub = "친구 태그하고 누구 편인지 대결!"
    sw = draw.textlength(sub, font=f_sub)
    _vs_fancy_text(img, ((W - sw) / 2, cyb + 130), sub, f_sub, fill_stops=_VS_GOLD_STOPS,
                   stroke=4, stroke_col=DARK, shadow=3)
    draw = ImageDraw.Draw(img)

    f_s = _font("Medium", 28)
    note = f"배경: AI 생성 · 사진: Wikimedia Commons · {handle_tag()}"
    nw = draw.textlength(note, font=f_s)
    draw.text(((W - nw) / 2, H - 80), note, font=f_s, fill=(235, 220, 205),
              stroke_width=2, stroke_fill=(20, 6, 10))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, quality=92)
    return out


def make_grade_card(out: Path) -> Path:
    """퀴즈 엔딩 등급 카드 — 맞은 개수 → 등급 안내."""
    img = _base()
    draw = ImageDraw.Draw(img)
    f_title = _font("Bold", 88)
    f_row = _font("SemiBold", 54)
    f_cta = _font("Medium", 44)
    _center(draw, 260, "몇 개 맞혔나요?", f_title)
    grades = [("0–1개", "뉴비", MUTED), ("2–3개", "라이트 팬", ACCENT),
              ("4개", "찐팬", ACCENT2), ("5개", "고인물 👑", GOLD)]
    y = 560
    for score, label, color in grades:
        draw.rounded_rectangle([120, y, CANVAS[0] - 120, y + 140], radius=26,
                               fill=(26, 24, 38), outline=color, width=3)
        draw.text((170, y + 42), score, font=f_row, fill=MUTED)
        w = draw.textlength(label, font=f_row)
        draw.text((CANVAS[0] - 170 - w, y + 42), label, font=f_row, fill=color)
        y += 175
    _center(draw, y + 40, "맞은 개수를 댓글로! (0~5)", f_cta, fill=GOLD)
    _brand_footer(draw)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=92)
    return out


# ── 피드 그리드 통일 커버 (2026-12-07, @dailycheck.kr 벤치마크) ─────────────
# 프로필 그리드는 릴스를 3:4(1080x1440, 세로 중앙)로 잘라 보여준다. 포맷마다 첫 프레임이
# 제각각이면 그리드가 산만해 프로필 방문자가 팔로우하지 않는다. 모든 릴스에 같은 틀의
# 커버를 붙인다: 꽉 찬 사진/배경 + 하단 어두운 그라데이션 + 굵은 흰 2줄 헤드라인 +
# 작은 브랜드 태그 + 좌상단 시리즈 칩. 글씨는 전부 3:4 안전영역(y 240~1680) 안에 둔다.
COVER_SAFE_TOP, COVER_SAFE_BOT = 240, 1680
SERIES_COLORS = {
    "VS": (226, 54, 92), "딱 한 명": (37, 99, 235), "퀴즈": (234, 140, 8),
    "만원 조합": (22, 163, 74), "랭킹": (147, 51, 234), "멈춰 게임": (219, 39, 119),
}


def _top_bias_crop(im: Image.Image, tw: int, th: int, bias: float = 0.18) -> Image.Image:
    """cover 크롭이되 세로는 위쪽으로 치우쳐(얼굴 보존) 자른다."""
    sw, sh = im.size
    s = max(tw / sw, th / sh)
    im = im.resize((max(tw, int(sw * s + 0.5)), max(th, int(sh * s + 0.5))), Image.LANCZOS)
    x = (im.width - tw) // 2
    y = int((im.height - th) * bias)
    return im.crop((x, y, x + tw, y + th))


def make_feed_cover(out: Path, headline: List[str], series: str,
                    photos: Optional[List[str]] = None, bg_path: Optional[str] = None,
                    names: Optional[List[str]] = None) -> Path:
    """릴스 커버(1080x1920). photos 1~3장이면 세로 분할 꽉 채움, 없으면 bg_path, 둘 다 없으면 그라데이션.

    names 를 주면 각 사진 칸 하단(헤드라인 위)에 이름 라벨. 사진엔 필터를 넣지 않는다.
    """
    W, H = CANVAS
    img = _vgrad(CANVAS, (40, 30, 60), (12, 10, 20))
    photos = [p for p in (photos or []) if p and Path(p).exists()]
    # 사진 영역은 3:4 크롭 안에서 얼굴이 보이도록 y=COVER_SAFE_TOP 부터 채운다
    if photos:
        n = len(photos)
        gap = 6
        cw = (W - gap * (n - 1)) // n
        for i, p in enumerate(photos):
            try:
                tile = _top_bias_crop(Image.open(p).convert("RGB"), cw, H - COVER_SAFE_TOP + 40)
                img.paste(tile, (i * (cw + gap), COVER_SAFE_TOP - 40))
            except Exception:
                pass
        ImageDraw.Draw(img).rectangle([0, 0, W, COVER_SAFE_TOP - 40], fill=(12, 10, 20))
    elif bg_path and Path(bg_path).exists():
        try:
            img = _cover_crop(Image.open(bg_path).convert("RGB"), W, H)
        except Exception:
            pass
    img = img.convert("RGBA")
    # 하단 그라데이션 (헤드라인 가독)
    grad = Image.new("L", (1, H), 0)
    g0 = 980
    for y in range(H):
        grad.putpixel((0, y), 0 if y < g0 else min(235, int((y - g0) / (COVER_SAFE_BOT - g0) * 235)))
    shade = Image.new("RGBA", (W, H), (8, 6, 14, 255))
    shade.putalpha(grad.resize((W, H)))
    img.alpha_composite(shade)
    draw = ImageDraw.Draw(img)

    # 시리즈 칩 (좌상단, 안전영역 안)
    col = SERIES_COLORS.get(series, (226, 54, 92))
    f_chip = _font("Bold", 46)
    cw_ = draw.textlength(series, font=f_chip)
    cx0, cy0 = 44, COVER_SAFE_TOP + 30
    draw.rounded_rectangle([cx0, cy0, cx0 + cw_ + 56, cy0 + 82], radius=41, fill=col)
    draw.text((cx0 + 28, cy0 + 12), series, font=f_chip, fill=(255, 255, 255))

    # 사진별 이름 라벨
    if photos and names:
        n = len(photos)
        cw = (W - 6 * (n - 1)) // n
        f_nm = _font("Bold", 52 if n <= 2 else 44)
        for i, nm in enumerate(names[:n]):
            tw = draw.textlength(nm, font=f_nm)
            x = i * (cw + 6) + (cw - tw) / 2
            draw.text((x, 1170), nm, font=f_nm, fill=(255, 255, 255),
                      stroke_width=4, stroke_fill=(10, 8, 16))
    if series == "VS" and len(photos) == 2:
        f_vs = _font("Bold", 120)
        vw = draw.textlength("VS", font=f_vs)
        _vs_fancy_text(img, ((W - vw) / 2, 700), "VS", f_vs,
                       fill_stops=[(255, 255, 255), (255, 226, 140), (255, 170, 60)],
                       stroke=7, stroke_col=(30, 6, 12), glow_col=(255, 220, 160), glow_r=14)
        draw = ImageDraw.Draw(img)

    # 브랜드 태그 + 2줄 헤드라인 (dailycheck 식: 하단, 굵게, 좌측 정렬)
    lines = [l for l in headline if l][:2]
    f_h = _font("Bold", 84)
    for ln in lines:
        while draw.textlength(ln, font=f_h) > W - 100 and f_h.size > 56:
            f_h = _font("Bold", f_h.size - 4)
    lh = int(f_h.size * 1.22)
    y = COVER_SAFE_BOT - 60 - lh * len(lines)
    f_tag = _font("SemiBold", 30)
    draw.ellipse([52, y - 44, 66, y - 30], fill=col)
    draw.text((76, y - 54), handle_tag().lstrip("@"), font=f_tag, fill=(235, 235, 240))
    for ln in lines:
        draw.text((50, y), ln, font=f_h, fill=(255, 255, 255), stroke_width=2, stroke_fill=(10, 8, 16))
        y += lh
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, quality=92)
    return out



# ── VS 카드 v2 (2026-12-21 운영자: "프레임이 너무 촌스러워") ──────────────────
# 금테·다이아·리본·광선 전부 제거. 에디토리얼/스포츠 매치업 포스터 문법:
# 사진 2장을 화면 끝까지 사선 분할 + 위·아래 어둠 그라데이션 + 흰 타이포 + 포인트 컬러 1개.
VS_ACCENT = (255, 61, 127)


def make_vs_card(title: str, question: str, highlight: str, left: dict, right: dict,
                 out: Path, bg_path: Optional[str] = None, accent=VS_ACCENT) -> Path:
    W, H = CANVAS
    img = Image.new("RGB", CANVAS, (10, 10, 16))
    split_top, split_bot = 600, 480  # 사선 분할 x (위·아래)
    tw = 680
    for who, xoff, poly in (
            (left, 0, [(0, 0), (split_top, 0), (split_bot, H), (0, H)]),
            (right, W - tw, [(split_top, 0), (W, 0), (W, H), (split_bot, H)])):
        try:
            src = Image.open(who["photo_path"]).convert("RGB")
            # 배경: 같은 사진을 흐리고 어둡게(과확대 없이 화면을 채움)
            from PIL import ImageEnhance
            tile = ImageEnhance.Brightness(
                _cover_crop(src, tw, H).filter(ImageFilter.GaussianBlur(38))).enhance(0.45)
            # 본 사진: 원 비율 유지, 폭 맞춤, 높이 최대 1150(위쪽 우선 크롭) → 위아래 부드럽게 페이드
            sh_ = min(1150, int(src.height * tw / src.width))
            sharp = _top_bias_crop(src, tw, sh_, bias=0.0)
            fm = Image.new("L", (tw, sh_), 255)
            fd_ = ImageDraw.Draw(fm)
            for yy in range(90):
                v = int(255 * yy / 90)
                fd_.line([(0, yy), (tw, yy)], fill=v)
                fd_.line([(0, sh_ - 1 - yy), (tw, sh_ - 1 - yy)], fill=v)
            tile.paste(sharp, (0, 400), fm)
        except Exception:
            tile = Image.new("RGB", (tw, H), (40, 40, 60))
        m = Image.new("L", CANVAS, 0)
        ImageDraw.Draw(m).polygon(poly, fill=255)
        layer = Image.new("RGB", CANVAS, (0, 0, 0))
        layer.paste(tile, (xoff, 0))
        img = Image.composite(layer, img, m)
    img = img.convert("RGBA")
    # 위·아래 그라데이션
    g = Image.new("L", (1, H), 0)
    for y in range(H):
        if y < 820:
            a = int(245 * (1 - y / 820) ** 1.1)
        elif y > 1180:
            a = int(250 * ((y - 1180) / (H - 1180)) ** 1.2)
        else:
            a = 0
        g.putpixel((0, y), min(250, a))
    sh = Image.new("RGBA", CANVAS, (8, 8, 12, 255))
    sh.putalpha(g.resize(CANVAS))
    img.alpha_composite(sh)
    # 분할선 (얇은 포인트 컬러 + 글로우)
    ln = Image.new("L", CANVAS, 0)
    def _sx(yy):  # 분할선 위의 x
        return split_top + (split_bot - split_top) * yy / H
    LY0, LY1 = 470, 1720  # 제목·CTA 구간은 선을 끊는다
    ImageDraw.Draw(ln).line([(_sx(LY0), LY0), (_sx(LY1), LY1)], fill=255, width=6)
    glow = Image.new("RGBA", CANVAS, accent + (0,))
    glow.putalpha(ln.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    d.line([(_sx(LY0), LY0), (_sx(LY1), LY1)], fill=accent + (255,), width=5)

    from make_stopball import _heavy
    # 상단: 시리즈 라벨 + 질문
    f_lab = _font("SemiBold", 30)
    lab = title.upper()
    lw = d.textlength(lab, font=f_lab)
    d.rounded_rectangle([(W - lw) / 2 - 26, 92, (W + lw) / 2 + 26, 144], radius=26,
                        outline=(255, 255, 255, 140), width=2)
    d.text(((W - lw) / 2, 100), lab, font=f_lab, fill=(255, 255, 255, 220))
    f_q = _heavy(80)
    parts = [x.strip() for x in question.split(",")]
    lines = [parts[0] + ",", " ".join(parts[1:])] if len(parts) > 1 else [question]
    for ln_ in lines:
        while d.textlength(ln_, font=f_q) > W - 100 and f_q.size > 52:
            f_q = _heavy(f_q.size - 4)
    y = 176
    for ln_ in lines:
        lw = d.textlength(ln_, font=f_q)
        x = (W - lw) / 2
        if highlight and highlight in ln_:
            a_, b_ = ln_.split(highlight, 1)
            for seg, col in ((a_, (255, 255, 255)), (highlight, accent), (b_, (255, 255, 255))):
                if seg:
                    d.text((x, y), seg, font=f_q, fill=col)
                    x += d.textlength(seg, font=f_q)
        else:
            d.text((x, y), ln_, font=f_q, fill=(255, 255, 255))
        y += int(f_q.size * 1.22)
    # 중앙 VS
    f_vs = _heavy(150)
    vx, vy = (split_top + split_bot) / 2, 960
    vw = d.textlength("VS", font=f_vs)
    shadow = Image.new("L", CANVAS, 0)
    ImageDraw.Draw(shadow).text((vx - vw / 2, vy - 95), "VS", font=f_vs, fill=200)
    sl = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
    sl.putalpha(shadow.filter(ImageFilter.GaussianBlur(18)))
    img.alpha_composite(sl)
    d = ImageDraw.Draw(img)
    d.text((vx - vw / 2, vy - 95), "VS", font=f_vs, fill=(255, 255, 255))
    # 하단 이름
    f_num = _heavy(40)
    f_nm = _heavy(84)
    f_gp = _font("SemiBold", 34)
    for who, side in ((left, "L"), (right, "R")):
        nm, gp, num = who["name"], who.get("group", ""), f"{who['num']:02d}"
        fn = f_nm
        while d.textlength(nm, font=fn) > 460 and fn.size > 50:
            fn = _heavy(fn.size - 4)
        if side == "L":
            x = 60
            d.text((x, 1500), num, font=f_num, fill=accent)
            d.text((x, 1548), nm, font=fn, fill=(255, 255, 255))
            d.text((x + 2, 1548 + fn.size + 14), gp, font=f_gp, fill=(255, 255, 255, 170))
        else:
            for txt, f, yy, col in ((num, f_num, 1500, accent), (nm, fn, 1548, (255, 255, 255)),
                                    (gp, f_gp, 1548 + fn.size + 14, (255, 255, 255, 170))):
                d.text((W - 60 - d.textlength(txt, font=f), yy), txt, font=f, fill=col)
    # CTA + 크레딧
    f_c = _font("Bold", 38)
    cta = "1 or 2 — 댓글로 이유까지"
    cw = d.textlength(cta, font=f_c)
    d.rounded_rectangle([(W - cw) / 2 - 34, 1752, (W + cw) / 2 + 34, 1818], radius=33, fill=accent)
    d.text(((W - cw) / 2, 1762), cta, font=f_c, fill=(255, 255, 255))
    f_s = _font("Medium", 24)
    note = f"사진: Wikimedia Commons · {handle_tag()}"
    d.text(((W - d.textlength(note, font=f_s)) / 2, H - 58), note, font=f_s, fill=(255, 255, 255, 150))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out, quality=92)
    return out
