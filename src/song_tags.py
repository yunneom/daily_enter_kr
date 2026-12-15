"""게시물 속 아이돌에 맞춘 '추천곡' 캡션 줄 + 해시태그.

[왜 오디오가 아니라 캡션인가] (2026-12-15 운영자 요청 "최신 유행곡/아이돌 맞춤곡 넣기")
- 실제 음원을 mp4 에 넣으면 IG 저작권 매칭으로 음소거·삭제·계정 경고가 난다.
  비즈니스 계정은 앱 안 음악 라이브러리의 인기곡도 상업 이용 라이선스가 없다.
- Graph API 는 IG 음악 라이브러리 트랙을 붙이는 기능이 없다(원본 오디오만).
→ 영상 BGM 은 자체 합성 트랙을 유지하고, 곡은 캡션에 '같이 들을 곡'으로 표기 +
  그룹·멤버·곡 해시태그로 검색 유입을 받는다.

데이터: data/girlgroup_songs.json (월 1회 갱신 — 출처 기사/차트 확인값만).
"""

import json
import re
from pathlib import Path
from typing import Iterable, List, Tuple

ROOT = Path(__file__).parent.parent
SONGS_PATH = ROOT / "data" / "girlgroup_songs.json"

# 사진 오버라이드/로스터의 그룹 표기 → 곡 데이터 키
_GROUP_KEY = {
    "IVE": "아이브", "aespa": "에스파", "ILLIT": "아일릿", "LE SSERAFIM": "르세라핌",
    "NMIXX": "엔믹스", "있지": "ITZY", "(여자)아이들": "아이들", "fromis_9": "프로미스나인",
    "KIIIKIII": "키키", "Hearts2Hearts": "하츠투하츠", "BABYMONSTER": "베이비몬스터",
    "MEOVV": "미야오", "izna": "이즈나", "KISS OF LIFE": "키스오브라이프", "Kep1er": "케플러",
    "STAYC": "스테이씨",
}


def _load() -> dict:
    try:
        return json.loads(SONGS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _tag(s: str) -> str:
    """해시태그용 정규화 — 공백·기호 제거 (한글/영문/숫자만)."""
    t = re.sub(r"[^0-9A-Za-z가-힣]", "", s or "")
    return f"#{t}" if len(t) >= 2 else ""


def song_for(member: str, group: str, data: dict = None) -> Tuple[str, str]:
    """(아티스트 표기, 곡명) — 멤버 솔로 최신곡이 그룹곡보다 최근이면 솔로, 없으면 ('', '')."""
    data = data if data is not None else _load()
    g = _GROUP_KEY.get(group, group)
    grp = (data.get("groups") or {}).get(g) or {}
    solo = (data.get("solos") or {}).get(member) or {}
    if solo.get("title") and (not grp.get("date") or solo.get("date", "") >= grp.get("date", "")):
        return member, solo["title"]
    if grp.get("title"):
        return g, grp["title"]
    return "", ""


def caption_and_tags(members: Iterable[Tuple[str, str]], max_tags: int = 8) -> Tuple[str, List[str]]:
    """[(멤버, 그룹)] → ('🎧 같이 들을 곡: …' 한 줄, [해시태그]). 데이터가 없으면 ('', [])."""
    data = _load()
    chart = {(c.get("title") or "").lower(): c.get("rank")
             for c in ((data.get("chart") or {}).get("top") or [])}
    parts, tags = [], []
    for member, group in members:
        artist, title = song_for(member, group, data)
        g = _GROUP_KEY.get(group, group)
        for t in (_tag(g), _tag(member)):
            if t and t not in tags:
                tags.append(t)
        if not title:
            continue
        rank = chart.get(title.lower())
        hot = f" (차트 {rank}위🔥)" if rank else ""
        parts.append(f"{artist} '{title}'{hot}")
        t = _tag(title)
        # 'With'·'Motto' 같은 짧은 영어 일반 단어 태그는 엉뚱한 피드로 새므로 뺀다.
        if t.isascii() and len(t) <= 7:
            t = ""
        if t and t not in tags:
            tags.append(t)
    line = ("🎧 같이 들을 곡: " + " · ".join(parts)) if parts else ""
    return line, tags[:max_tags]
