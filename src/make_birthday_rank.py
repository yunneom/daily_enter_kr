"""「2027 생일별 운세 랭킹 — 내 생일·최애 생일은 몇 위?」 캐러셀 (2026-12-21).

레퍼런스: 생일 365개를 1~365위로 세운 '2027 생일별 운세 랭킹'(공유 2.6만·저장 2,238).
그 계정의 순위를 베끼지 않고 자체 공식으로 계산한다 — 수비학 '개인년(Personal Year)' 수:
  PY = 숫자근(월 + 일 + 2027 의 각 자릿수 합). 2027년 PY 선호 순서로 정렬, 동수는 고정 해시 순.
재미용임을 슬라이드·캡션에 명시. 걸그룹(성인) 멤버 생일을 표에 핑크 점으로 표시해
'내 최애 생일은 몇 위?' 훅을 더한다(외모·연애와 무관한 공개 프로필 정보).
"""

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

from make_engagement_cards import _font
from make_stopball import _heavy
from brand import handle_tag

ROOT = Path(__file__).parent.parent
W, H = 1080, 1350
BG = (14, 11, 26)
GOLD = (245, 200, 90)
PINK = (255, 61, 127)
INK = (236, 232, 245)
MUTED = (150, 144, 170)
PY_ORDER = [1, 8, 3, 9, 5, 6, 4, 7, 2]  # 2027(새 출발·성취·표현…) 재미용 선호 순서
BOY_GROUPS = {"RIIZE", "ATEEZ", "CORTIS", "KickFlip", "NCT", "P1Harmony", "TWS", "TXT", "더보이즈",
              "보이넥스트도어", "스트레이키즈", "엔하이픈", "제로베이스원", "트레저"}


def _root(n: int) -> int:
    while n > 9:
        n = sum(int(c) for c in str(n))
    return n


def ranking(year: int = 2027) -> List[Tuple[int, int, int]]:
    """[(rank, month, day)] 1..365 (2월 29일 제외)."""
    days, d = [], date(2027, 1, 1)
    while d.year == 2027:
        days.append((d.month, d.day))
        d += timedelta(days=1)

    def key(md):
        m, dd = md
        py = _root(sum(int(c) for c in f"{m}{dd}{year}"))
        h = int(hashlib.sha256(f"{year}-{m}-{dd}".encode()).hexdigest()[:8], 16)
        return (PY_ORDER.index(py), h)
    return [(i + 1, m, dd) for i, (m, dd) in enumerate(sorted(days, key=key))]


def idol_birthdays(on: date) -> Dict[Tuple[int, int], List[Tuple[str, str]]]:
    """(월,일) → [(멤버, 그룹)] — 걸그룹 현역 + 생일 확인 + 만 18세 이상만."""
    ros = json.loads((ROOT / "data" / "group_rosters.json").read_text(encoding="utf-8"))["groups"]
    out: Dict[Tuple[int, int], List[Tuple[str, str]]] = {}
    for g, rec in ros.items():
        if g in BOY_GROUPS:
            continue
        label = (rec.get("aliases_of_group") or [g])[0] if g.isascii() else g
        label = {"(여자)아이들": "아이들"}.get(label, label)
        for m in rec.get("members") or []:
            b = (rec.get("birthdays") or {}).get(m)
            if not b:
                continue
            y, mo, dd = map(int, b.split("-"))
            age = on.year - y - ((on.month, on.day) < (mo, dd))
            if age < 18 or (mo, dd) == (2, 29):
                continue
            out.setdefault((mo, dd), []).append((m, label))
    return out


def _bg():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for y in range(H):  # 은은한 세로 그라데이션
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(14 + 22 * (1 - t)), int(11 + 6 * (1 - t)), int(26 + 26 * (1 - t))))
    return im, d


def _header(d, sub: str):
    f1, f2 = _heavy(64), _font("SemiBold", 28)
    t = "2027 생일별 운세 랭킹"
    d.text(((W - d.textlength(t, font=f1)) / 2, 44), t, font=f1, fill=GOLD)
    d.text(((W - d.textlength(sub, font=f2)) / 2, 126), sub, font=f2, fill=MUTED)


def _footer(d):
    f = _font("Medium", 24)
    t = f"수비학 개인년 수 기반 자체 순위 · 동수는 임의 순 · 재미로 보세요 · {handle_tag()}"
    d.text(((W - d.textlength(t, font=f)) / 2, H - 50), t, font=f, fill=MUTED)


def make_slides(out_dir: Path, year: int = 2027, on: date = None) -> List[Path]:
    on = on or date.today()
    rk = ranking(year)
    idols = idol_birthdays(on)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    # 1) 표지
    im, d = _bg()
    f_k = _font("SemiBold", 34)
    d.text(((W - d.textlength("2027 운세 · 재미로 보는", font=f_k)) / 2, 170), "2027 운세 · 재미로 보는",
           font=f_k, fill=MUTED)
    for i, (t, f, c) in enumerate([("생일별", _heavy(120), INK), ("운세 랭킹", _heavy(140), GOLD)]):
        d.text(((W - d.textlength(t, font=f)) / 2, 230 + i * 150), t, font=f, fill=c)
    f_q = _heavy(58)
    for i, t in enumerate(["내 생일은 몇 위?", "최애 생일도 찾아봐"]):
        col = INK if i == 0 else PINK
        d.text(((W - d.textlength(t, font=f_q)) / 2, 620 + i * 80), t, font=f_q, fill=col)
    # TOP3 미리보기
    f_r, f_dt = _heavy(44), _heavy(52)
    for i, (r, m, dd) in enumerate(rk[:3]):
        y = 860 + i * 104
        d.rounded_rectangle([200, y, W - 200, y + 86], radius=43, fill=(34, 28, 56),
                            outline=GOLD if i == 0 else (70, 62, 100), width=3)
        d.text((240, y + 18), f"{r}위", font=f_r, fill=GOLD)
        dt = f"{m}월 {dd}일"
        d.text((W - 240 - d.textlength(dt, font=f_dt), y + 14), dt, font=f_dt, fill=INK)
    f_s = _font("SemiBold", 32)
    t = "365일 전체 순위 → 옆으로 넘기기"
    d.text(((W - d.textlength(t, font=f_s)) / 2, 1200), t, font=f_s, fill=MUTED)
    _footer(d)
    p = out_dir / "01_cover.jpg"; im.save(p, quality=93); paths.append(p)

    # 2~3) 전체 표 (4열 × 46행)
    f_rank, f_date = _font("Bold", 24), _font("SemiBold", 24)
    halves = [rk[:184], rk[184:]]
    for hi, part in enumerate(halves):
        im, d = _bg()
        _header(d, f"{part[0][0]}위 ~ {part[-1][0]}위   ·      = 걸그룹 멤버 생일")
        # 범례 점은 핑크로 따로 그린다
        f2 = _font("SemiBold", 28)
        sub = f"{part[0][0]}위 ~ {part[-1][0]}위   ·   "
        full = sub + "   = 걸그룹 멤버 생일"
        lx = (W - d.textlength(full, font=f2)) / 2 + d.textlength(sub, font=f2)
        d.ellipse([lx + 2, 136, lx + 22, 156], fill=PINK)
        cols, rows = 4, 46
        x0, y0, cw, rh = 40, 190, (W - 80) / 4, 22.8
        for i, (r, m, dd) in enumerate(part):
            c, rr = divmod(i, rows)
            x, y = x0 + c * cw, y0 + rr * rh
            if rr % 2 == 0:
                d.rectangle([x, y, x + cw - 6, y + rh - 1], fill=(26, 22, 44))
            top = r <= 10
            d.text((x + 8, y - 1), f"{r}위", font=f_rank, fill=GOLD if top else MUTED)
            d.text((x + 96, y - 1), f"{m}월{dd}일", font=f_date, fill=GOLD if top else INK)
            if (m, dd) in idols:
                d.ellipse([x + cw - 30, y + 6, x + cw - 18, y + 18], fill=PINK)
        _footer(d)
        p = out_dir / f"0{hi + 2}_table.jpg"; im.save(p, quality=95); paths.append(p)

    # 4) 걸그룹 멤버 생일 TOP 20 (상위만 — 하위 순위로 특정인을 깎아내리지 않음)
    im, d = _bg()
    _header(d, "걸그룹 멤버 생일 중 운세 TOP 20")
    pos = {(m, dd): r for r, m, dd in rk}
    rows = sorted(((pos[k], k, v) for k, v in idols.items()), key=lambda x: x[0])[:20]
    f_rk, f_dt, f_nm = _heavy(34), _font("Bold", 32), _font("SemiBold", 30)
    for i, (r, (m, dd), mem) in enumerate(rows):
        y = 200 + i * 52
        if i % 2 == 0:
            d.rounded_rectangle([50, y - 4, W - 50, y + 46], radius=12, fill=(30, 25, 50))
        d.text((80, y), f"{r}위", font=f_rk, fill=GOLD)
        d.text((230, y + 2), f"{m}월 {dd}일", font=f_dt, fill=INK)
        names = " · ".join(f"{n}({g})" for n, g in mem[:2]) + (" 외" if len(mem) > 2 else "")
        fn = f_nm
        while d.textlength(names, font=fn) > W - 480 and fn.size > 20:
            fn = _font("SemiBold", fn.size - 2)
        d.text((430, y + 4), names, font=fn, fill=PINK)
    _footer(d)
    p = out_dir / "04_idols.jpg"; im.save(p, quality=93); paths.append(p)
    return paths
