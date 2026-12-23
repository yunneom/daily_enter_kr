"""
참여형(engagement) 데일리 오케스트레이터 — 요일 로테이션으로 포맷 자동 게시.

로테이션 (KST 기준, 2026-09 축소 편성 — ROTATION 참고):
  금: friday    ISO 홀수주 quiz(상식 등급전) / 짝수주 emoji_quiz(이모지로 걸그룹 맞히기)
  (휴면 — --format 으로 수동만: unit 드림 유닛 / balance 밸런스게임 / pause 멈춰라 /
   chemi 케미 듀오 투표 / chemi_result 결과. 반응 0 으로 편성 제외)
  + 월간(창 안에서 미게시분 1회): calendar 1~10일 / rookie 2~12일 / brandrep 15~24일

사용:
  python scripts/engagement_daily.py                # 오늘 요일 포맷 자동
  python scripts/engagement_daily.py --format pause # 특정 포맷 강제
  python scripts/engagement_daily.py --dry-run      # 렌더만, 게시 안 함

안전 규칙 (완화 금지):
- 사진은 idol_photo.fetch_photo() 통과분만 (커먼즈 검증 + 만 18세 게이트)
- 인물 A vs B 외모/서열 비교 금지 — 밸런스게임은 상황/취향만
- 케미 = 같은 그룹 멤버 조합만 (검증 가능한 사실), 우정/무대 프레임 고정
- 클릭베이트 어휘 금지, 캡션에 사진 출처(attribution) 표기
"""

import argparse
import hashlib
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "src"))

KST = timezone(timedelta(hours=9))
OUT = ROOT / "output_enter" / "publish" / "engagement"
BAL_PATH = ROOT / "data" / "balance_questions.json"
OVERRIDES_PATH = ROOT / "data" / "idol_photo_overrides.json"
BRANDREP_PATH = ROOT / "data" / "girlgroup_brand_rep_top100.json"

# 해시태그는 날짜 시드로 풀에서 6개를 뽑아 매 게시마다 조합이 달라지게 한다 —
# 모든 게시물에 똑같은 태그 문자열이 붙는 건 IG 가 보는 반복/스팸 신호 중 하나.
_HASHTAG_POOL = ["#걸그룹", "#케이팝", "#kpop", "#아이돌", "#kpopgirlgroup", "#4세대걸그룹",
                 "#5세대걸그룹", "#걸그룹추천", "#아이돌추천", "#덕질", "#최애", "#kpopidol",
                 "#girlgroup", "#케이팝걸그룹"]


def _rotating_hashtags(n: int = 6) -> str:
    today = datetime.now(KST).date()
    rng = random.Random(int(hashlib.sha256(f"{today.isoformat()}:tags".encode()).hexdigest()[:12], 16))
    picks = ["#걸그룹"] + rng.sample([t for t in _HASHTAG_POOL if t != "#걸그룹"], n - 1)
    return " ".join(picks)


HASHTAGS = _rotating_hashtags()

# "팔로우할 이유 = 다음 걸 볼 이유" — 편성표를 예고로 노출해 시리즈성을 만든다.
# 2026-09 편성 축소 후: 월·수·금 18:00 만원 조합(매트릭스) / 금 11:30 상식 등급전 /
# 매월 1일 컴백 캘린더 · 2일 신인 랭킹 · 15일 브랜드평판.
_NEXT_TEASER = {  # 2026-12-07 편성: 화·목 딱 한 명 / 수·토 VS / 금 퀴즈 / 일·목 만원 조합
    0: "내일 12:00 딱 한 명",                 # 월
    1: "내일 12:00 걸그룹 VS",                # 화
    2: "내일 12:00 딱 한 명",                 # 수
    3: "내일 12:00 걸그룹 퀴즈",              # 목
    4: "내일 12:00 걸그룹 VS",                # 금
    5: "월요일 12:00 티켓팅 타이밍 게임",     # 토
    6: "내일 12:00 멈춰서 티켓팅",            # 일
}


def _follow_loop(date) -> str:
    """캡션 말미 공통 팔로우 루프 — 예고 + 저장 프레임."""
    teaser = _NEXT_TEASER.get(date.weekday(), "")
    lines = ["🔔 월 타이밍 게임 · 화·목 딱 한 명 · 수·토 VS · 금 퀴즈"]
    if teaser:
        lines.append(f"⏭ {teaser}")
    lines.append("🔖 저장해두면 다음 편 나왔을 때 비교하기 편해요")
    return "\n".join(lines)
WEB_URL = "https://dailyenterkr.com"


# ─────────────────────────────────────────────────────────────── 공통 유틸 ──
def _today():
    return datetime.now(KST).date()


def _seed_for(date, salt: str) -> random.Random:
    h = hashlib.sha256(f"{date.isoformat()}:{salt}".encode()).hexdigest()
    return random.Random(int(h[:12], 16))


def _load_pool():
    """실사 사용 가능한 멤버 풀 [(rank, member, group)].

    overrides(사람이 검증한 커먼즈 파일) ∩ 저장소에 실제로 커밋된 사진.
    커밋 캐시에 없는 멤버는 애초에 뽑지 않는다 — 폴백 카드가 섞이는 것을 사전에
    막고, 캐시가 아직 다 안 찼어도 확보분만으로 정상 게시가 이어지게 한다.
    (런타임 실패에 대비한 최종 방어선은 _require_all_photos.)
    """
    from idol_photo import repo_cached_photo
    ov = json.loads(OVERRIDES_PATH.read_text(encoding="utf-8"))
    pool = [(int(r), v["member"], v["group"]) for r, v in ov.items()
            if repo_cached_photo(v["member"], v["group"])]
    if not pool:
        raise PhotoCoverageError(
            "실사 캐시가 비어 있습니다 — warm_photo_cache 워크플로우를 먼저 실행하세요.")
    return pool


class PhotoCoverageError(Exception):
    """실사 사진을 확보하지 못한 멤버가 있어 게시를 중단한다."""


def _fetch_photos(members):
    """[(rank, member, group)] → [{rank, name, group, photo_path}] (게이트 통과분만 path)."""
    from idol_photo import fetch_photo, repo_cached_photo
    out = []
    for rank, name, group in members:
        # 소속까지 대조해 동명이인 오표기를 차단한다.
        rec = repo_cached_photo(name, group) or fetch_photo(name)
        out.append({"rank": rank, "name": name, "group": group,
                    "photo_path": (rec or {}).get("path")})
    return out


def _require_all_photos(fetched, fmt: str):
    """실사 전원 확보 강제 — 한 명이라도 없으면 게시하지 않고 중단한다.

    운영자 요구(2026-07): 그라디언트 폴백이 섞인 카드는 올리지 말고 알릴 것.
    여기서 예외를 던지면 main() 이 exit 1 → 워크플로우 실패 → GitHub 이슈 자동 생성.
    """
    missing = [f"{m['group']} {m['name']}(#{m['rank']})" for m in fetched if not m.get("photo_path")]
    if missing:
        raise PhotoCoverageError(
            f"[{fmt}] 실사 미확보 {len(missing)}/{len(fetched)}명: " + ", ".join(missing)
        )


def _already_posted(topic_id: str) -> bool:
    import post_ledger
    led = post_ledger.load_ledger()
    return any((e.get("topic_id") or "") == topic_id for e in led.get("entries", []))


def _ledger_media_id(topic_prefix: str):
    """topic_id 가 prefix 로 시작하는 가장 최근 엔트리의 media_id."""
    import post_ledger
    led = post_ledger.load_ledger()
    for e in reversed(led.get("entries", [])):
        if (e.get("topic_id") or "").startswith(topic_prefix) and e.get("ig_media_id"):
            return e["ig_media_id"], e.get("meta") or {}
    return None, {}


def _record(topic_id: str, title: str, style: str, media_id, youtube_id=None, meta=None):
    import post_ledger
    entry = {"ok": True, "topic_id": topic_id, "title": title, "style": style,
             "seed": None, "media_id": media_id, "youtube_id": youtube_id,
             "threads_id": None, "bgm": None}
    if meta:
        entry["meta"] = meta
    post_ledger.record_results([entry])


def _publisher():
    from post_instagram import InstagramPublisher
    ig_user = os.environ.get("INSTAGRAM_USER_ID")
    ig_token = os.environ.get("INSTAGRAM_ACCESS_TOKEN")
    if not (ig_user and ig_token):
        print("❌ INSTAGRAM_USER_ID/ACCESS_TOKEN 미설정")
        return None
    pub = InstagramPublisher(ig_user, ig_token)
    hc = pub.health_check()
    if not hc.get("ok"):
        print(f"❌ IG 토큰 무효: {hc.get('error', '')}")
        print("   → exchange_token.py 재발급 후 Secrets 업데이트 필요")
        return None
    return pub


def _bgm(date) -> Path:
    tracks = sorted((ROOT / "assets" / "bgm").glob("*.mp3"))
    if not tracks:
        return None
    return _seed_for(date, "bgm").choice(tracks)


def _attribution(members) -> str:
    try:
        from idol_photo import attribution_line
        return attribution_line(members)
    except Exception:
        return ""


def _post_carousel(jpgs, caption, first_comment, topic_id, title, style, dry, meta=None):
    if dry:
        print(f"🔍 dry-run — 카드 {len(jpgs)}장 렌더 완료, 게시 생략")
        for j in jpgs:
            print(f"   {j}")
        return 0
    from post_instagram import upload_image
    pub = _publisher()
    if pub is None:
        return 1
    urls = [upload_image(Path(j)) for j in jpgs]
    media_id = pub.post_carousel(urls, caption)
    print(f"✅ 캐러셀 게시 완료: {media_id}")
    _comment(pub, media_id, first_comment)
    _record(topic_id, title, style, media_id, meta=meta)
    return 0


def _post_reel(mp4, caption, first_comment, topic_id, title, style, dry,
               yt_title=None, meta=None, cover=None):
    """cover: 그리드 통일 커버 jpg (make_feed_cover). 업로드 실패 시 첫 프레임으로 폴백."""
    if dry:
        print(f"🔍 dry-run — 영상 렌더 완료: {mp4}" + (f", 커버: {cover}" if cover else "") + ", 게시 생략")
        return 0
    from post_instagram import upload_video, upload_image
    pub = _publisher()
    if pub is None:
        return 1
    video_url = upload_video(Path(mp4))
    cover_url = None
    if cover:
        try:
            cover_url = upload_image(Path(cover))
        except Exception as e:
            print(f"⚠️ 커버 업로드 실패(첫 프레임 사용): {e}")
    media_id = pub.post_reel(video_url, caption, cover_url=cover_url)
    print(f"✅ Reels 게시 완료: {media_id}")
    _comment(pub, media_id, first_comment)
    youtube_id = None
    try:
        import post_youtube
        if post_youtube.is_configured() and yt_title:
            youtube_id = post_youtube.upload_short(
                Path(mp4), yt_title, caption.split("\n")[0],
                ["kpop", "걸그룹", "shorts"])
            print(f"✅ YT Shorts: {youtube_id}")
    except Exception as e:
        print(f"⚠️ YT 업로드 실패(비치명): {e}")
    _record(topic_id, title, style, media_id, youtube_id=youtube_id, meta=meta)
    return 0


def _song_bits(members):
    """[(멤버, 그룹)] → (캡션 추천곡 줄, 해시태그 문자열). 실패해도 게시는 진행."""
    try:
        from song_tags import caption_and_tags
        line, tags = caption_and_tags(members)
        return (f"\n{line}" if line else ""), (" " + " ".join(tags) if tags else "")
    except Exception as e:
        print(f"⚠️ 추천곡 태그 실패(비치명): {e}")
        return "", ""


def _split_q(q: str):
    """질문을 커버 2줄로: 쉼표 기준 (없으면 통째 1줄)."""
    a, _, b = q.partition(",")
    return [a.strip() + ("," if b else ""), b.strip()] if b else [q.strip()]


def _cover(out_dir, headline, series, photos=None, bg=None, names=None):
    from make_engagement_cards import make_feed_cover
    try:
        return make_feed_cover(Path(out_dir) / "cover.jpg", headline, series,
                               photos=photos, bg_path=str(bg) if bg else None, names=names)
    except Exception as e:  # 커버는 부가 — 실패해도 게시는 진행
        print(f"⚠️ 커버 생성 실패(비치명): {e}")
        return None


def _quiz_bg():
    return _cloud_bg("manwon/vs_bg/studio_neon", "c_fill,w_1080,h_1920,q_88",
                     VS_CACHE / "studio_neon.jpg")


def _comment(pub, media_id, text):
    if not text:
        return
    time.sleep(5)
    try:
        pub.post_comment(media_id, text)
    except Exception as e:
        print(f"⚠️ 댓글 실패(비치명): {e}")


# ──────────────────────────────────────────────────────── 1) 밸런스게임 ──
def run_balance(date, dry):
    topic_id = f"eng_balance_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print(f"✅ 오늘 밸런스게임 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_balance_card, make_cta_card
    bank = json.loads(BAL_PATH.read_text(encoding="utf-8"))["questions"]
    rng = _seed_for(date, "balance")
    # 날짜 시드 셔플 후 2문항 — 최근 14일 사용 문항 제외
    recent = set()
    try:
        import post_ledger
        led = post_ledger.load_ledger()
        for e in led.get("entries", []):
            if (e.get("topic_id") or "").startswith("eng_balance_"):
                for qi in (e.get("meta") or {}).get("q_idx", []):
                    recent.add(qi)
    except Exception:
        pass
    order = list(range(len(bank)))
    rng.shuffle(order)
    picks = [i for i in order if i not in recent][:2] or order[:2]
    qs = [bank[i] for i in picks]

    out = OUT / f"balance_{date.isoformat()}"
    jpgs = [make_text_cover(["오늘의", "밸런스게임"], "당신의 선택은? 1 or 2",
                            out / "00_cover.jpg", kicker="K-POP 덕질 편")]
    for n, q in enumerate(qs, 1):
        jpgs.append(make_balance_card(n, len(qs), q["q"], q["a"], q["b"],
                                      out / f"{n:02d}_q.jpg"))
    jpgs.append(make_cta_card(["문항별로 1 or 2", "댓글로 남겨주세요", "", "내일 또 새로운 밸런스로!"],
                              out / "09_cta.jpg", emphasis="당신의 픽은?"))
    caption = (f"오늘의 K-POP 밸런스게임 🎯\n"
               + "\n".join(f"Q{n}. {q['q']} — ① {q['a']} ② {q['b']}" for n, q in enumerate(qs, 1))
               + f"\n\n문항별 선택을 댓글로! (예: 1-2)\n\n{HASHTAGS}")
    return _post_carousel(jpgs, caption, "Q1, Q2 당신의 선택은? 예: 1-2",
                          topic_id, f"밸런스게임 {date.isoformat()}", "eng_balance",
                          dry, meta={"q_idx": picks})


# ─────────────────────────────────────────────────── 2) 멈춰라 챌린지 ──
def run_pause(date, dry):
    topic_id = f"eng_pause_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 퍼즈 챌린지 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_member_photo_card, make_cta_card
    from make_video import make_slideshow_video

    pool = _load_pool()
    rng = _seed_for(date, "pause")
    members = rng.sample(pool, min(12, len(pool)))
    cards_meta = _fetch_photos(members)
    _require_all_photos(cards_meta, "pause")

    out = OUT / f"pause_{date.isoformat()}"
    intro = make_text_cover(["화면을 멈춰서", "오늘의 최애 뽑기"], "지금 스크린샷 준비!",
                            out / "00_intro.jpg", kicker="멈춰라 챌린지")
    frames = []
    for i, m in enumerate(cards_meta):
        frames.append(make_member_photo_card(
            m["photo_path"], m["name"], m["group"],
            out / f"f{i:02d}.jpg", sub="오늘 당신을 응원하는 멤버"))
    outro = make_cta_card(["멈춘 화면 속 멤버가", "오늘의 최애!", "", "결과를 댓글로 인증해주세요"],
                          out / "99_outro.jpg", emphasis="누가 나왔나요?")

    cycles = 3
    paths = [intro] + frames * cycles + [outro]
    durations = [1.6] + [0.15] * (len(frames) * cycles) + [2.2]
    mp4 = make_slideshow_video(paths, out / "pause.mp4", durations=durations,
                               crossfade=0.0, bgm_path=_bgm(date), bgm_volume=0.4)
    names = [m["name"] for m in cards_meta]
    attribution = _attribution(names)
    caption = ("멈춰서 뽑는 오늘의 최애 ✋\n"
               "영상을 아무 때나 멈춰보세요 — 멈춘 화면의 멤버가 오늘 당신을 응원합니다.\n"
               "누가 나왔는지 댓글로 인증!\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}"
               + (f"\n\n{attribution}" if attribution else ""))
    return _post_reel(mp4, caption, "몇 번 만에 최애가 나왔나요? 댓글로!",
                      topic_id, f"퍼즈 챌린지 {date.isoformat()}", "eng_pause", dry,
                      yt_title=f"화면을 멈춰서 오늘의 최애 뽑기 #{date.strftime('%m%d')}")


# ─────────────────────────────────────────────── 3) 드림 유닛 빌더 ──
def run_unit(date, dry):
    topic_id = f"eng_unit_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 유닛 빌더 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_unit_grid_card, make_cta_card, make_text_cover

    pool = _load_pool()
    rng = _seed_for(date, "unit")
    # 12명 — 같은 그룹이 한 행에 겹치지 않게 그리디 배치
    members = rng.sample(pool, min(12, len(pool)))
    cards_meta = _fetch_photos(members)
    _require_all_photos(cards_meta, "unit")
    rng.shuffle(cards_meta)
    rows = []
    remaining = list(cards_meta)
    for r in range(4):
        row, used_groups = [], set()
        for m in list(remaining):
            if len(row) >= 3:
                break
            if m["group"] in used_groups:
                continue
            row.append(m)
            used_groups.add(m["group"])
            remaining.remove(m)
        while len(row) < 3 and remaining:
            row.append(remaining.pop(0))
        rows.append([{"photo_path": m["photo_path"], "name": m["name"],
                      "group": m["group"]} for m in row])

    out = OUT / f"unit_{date.isoformat()}"
    grid = make_unit_grid_card(rows, out / "01_grid.jpg")
    rule = make_text_cover(["각 줄에서 1명씩", "나만의 4인조 완성"],
                           "댓글로 조합 남기기 — 예: 1-3-2-1",
                           out / "02_rule.jpg", kicker="드림 유닛 빌더")
    cta = make_cta_card(["정답은 없습니다", "당신의 조합이 곧 유닛!", "",
                         "가장 많이 나온 조합은", "다음 주에 공개"],
                        out / "03_cta.jpg", emphasis="너의 유닛을 보여줘")
    names = [c["name"] for row in rows for c in row]
    attribution = _attribution(names)
    caption = ("나만의 드림 유닛 만들기 🎤\n"
               "각 줄(1~4)에서 한 명씩 골라 4인조를 완성하세요.\n"
               "조합을 댓글로! 예: 1-3-2-1\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}"
               + (f"\n\n{attribution}" if attribution else ""))
    return _post_carousel([grid, rule, cta], caption,
                          "당신의 유닛 조합은? 예: 1-3-2-1",
                          topic_id, f"드림 유닛 빌더 {date.isoformat()}", "eng_unit", dry)


# ─────────────────────────────────────────────── 4) 케미 듀오 투표 ──
def _weekly_duos(date):
    """이번 주(ISO 주차 시드) 같은 그룹 듀오 4팀 — 서로 다른 그룹."""
    pool = _load_pool()
    by_group = {}
    for rank, name, group in pool:
        by_group.setdefault(group, []).append((rank, name))
    eligible = {g: ms for g, ms in by_group.items() if len(ms) >= 2}
    iso = date.isocalendar()
    rng = _seed_for(date.fromisocalendar(iso[0], iso[1], 1), "chemi")
    groups = rng.sample(sorted(eligible), min(4, len(eligible)))
    duos = []
    for g in groups:
        pair = rng.sample(eligible[g], 2)
        duos.append({"group": g, "members": [{"rank": r, "name": n} for r, n in pair]})
    return duos, iso


def run_chemi(date, dry):
    iso = date.isocalendar()
    topic_id = f"eng_chemi_w{iso[0]}{iso[1]:02d}"
    if not dry and _already_posted(topic_id):
        print("✅ 이번 주 케미 투표 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_duo_card, make_cta_card
    duos, iso = _weekly_duos(date)
    out = OUT / f"chemi_w{iso[0]}{iso[1]:02d}"
    jpgs = [make_text_cover(["이 주의", "케미 듀오 4팀"], "가장 보고 싶은 듀오 무대는?",
                            out / "00_cover.jpg", kicker="케미 맛집 투표")]
    duo_names = []
    for i, duo in enumerate(duos, 1):
        fetched = _fetch_photos([(m["rank"], m["name"], duo["group"]) for m in duo["members"]])
        _require_all_photos(fetched, "chemi")
        duo_names += [m["name"] for m in fetched]
        jpgs.append(make_duo_card(
            i, duo["group"],
            [{"photo_path": f["photo_path"], "name": f["name"]} for f in fetched],
            out / f"{i:02d}_duo.jpg", tagline="같은 팀, 다른 매력"))
    jpgs.append(make_cta_card(["1 ~ 4 중에서", "댓글로 투표해주세요", "", "결과는 일요일 발표!"],
                              out / "09_cta.jpg", emphasis="당신의 픽은?"))
    labels = [f"{i}. {d['group']} " + "·".join(m['name'] for m in d['members'])
              for i, d in enumerate(duos, 1)]
    attribution = _attribution(duo_names)
    caption = ("이 주의 케미 듀오 4팀 💜 어떤 듀오 무대가 가장 보고 싶나요?\n"
               + "\n".join(labels)
               + "\n\n번호를 댓글로! 결과는 일요일에 공개됩니다.\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}"
               + (f"\n\n{attribution}" if attribution else ""))
    return _post_carousel(jpgs, caption, "1~4 번호로 투표! 결과는 일요일에",
                          topic_id, f"케미 듀오 투표 {iso[0]}-W{iso[1]}", "eng_chemi", dry,
                          meta={"duos": labels})


def run_chemi_result(date, dry):
    iso = date.isocalendar()
    vote_prefix = f"eng_chemi_w{iso[0]}{iso[1]:02d}"
    topic_id = f"{vote_prefix}_result"
    if not dry and _already_posted(topic_id):
        print("✅ 이번 주 케미 결과 이미 게시 — skip")
        return 0
    media_id, meta = _ledger_media_id(vote_prefix)
    if not media_id:
        print("⚠️ 이번 주 투표 게시물이 없어 결과 생략")
        return 0
    labels = meta.get("duos") or ["1", "2", "3", "4"]

    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "")
    counts = {str(i): 0 for i in range(1, 5)}
    voters = set()
    if token:
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            from worldcup_tally import fetch_all_comments
            for c in fetch_all_comments(media_id, token):
                m = re.search(r"[1-4]", c.get("text", ""))
                uid = c.get("username") or c.get("id")
                if m and uid not in voters:
                    voters.add(uid)
                    counts[m.group()] += 1
        except Exception as e:
            print(f"⚠️ 댓글 집계 실패: {e}")
    total = sum(counts.values())
    if total == 0 and not dry:
        print("⚠️ 유효 투표 0 — 결과 게시 생략 (다음 주 재도전)")
        return 0

    from make_engagement_cards import make_result_bar_card
    items = []
    for i in range(1, 5):
        pct = (counts[str(i)] / total * 100) if total else 0
        label = labels[i - 1] if i - 1 < len(labels) else str(i)
        label = re.sub(r"^\d+\.\s*", "", label)[:18]
        items.append({"label": label, "pct": pct})
    items.sort(key=lambda x: -x["pct"])
    out = OUT / f"chemi_w{iso[0]}{iso[1]:02d}"
    card = make_result_bar_card("케미 듀오 투표 결과", items, out / "10_result.jpg",
                                sub=f"총 {total}표 · 팔로워 픽")
    caption = (f"이 주의 케미 듀오 투표 결과 🏆\n1위: {items[0]['label']} ({items[0]['pct']:.0f}%)\n"
               f"총 {total}표 참여 감사합니다!\n다음 주 새로운 듀오로 돌아올게요.\n\n{HASHTAGS}")
    return _post_carousel([card], caption, "다음 주 보고 싶은 듀오를 추천해주세요!",
                          topic_id, f"케미 결과 {iso[0]}-W{iso[1]}", "eng_chemi_result", dry)


# ─────────────────────────────────── 5) 브랜드평판 카운트다운 ──
def run_brandrep(date, dry):
    data = json.loads(BRANDREP_PATH.read_text(encoding="utf-8"))
    period = data.get("period", "").replace(" ", "")
    topic_id = f"eng_brandrep_{period}"
    if not dry and _already_posted(topic_id):
        print(f"✅ {period} 브랜드평판 카운트다운 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_member_photo_card, make_cta_card
    from make_video import make_slideshow_video
    from idol_photo import fetch_photo

    # 자유 라이선스 실사가 검증된 멤버만 카운트다운에 올린다. 검증 사진이 없는
    # 멤버(예: 커먼즈에 개인 식별 가능한 파일이 없는 경우)를 넣으면 폴백 카드가
    # 섞여 나가므로 제외하고, 제외 사실은 캡션에 명시해 오해가 없게 한다.
    ov_names = {name for _, name, _ in _load_pool()}
    ordered = sorted(data["rankings"], key=lambda r: r["rank"])
    top10 = [r for r in ordered if r["member"] in ov_names][:10]
    if len(top10) < 10:
        raise PhotoCoverageError(
            f"[brandrep] 실사 검증 멤버가 {len(top10)}명뿐이라 TOP10 구성 불가")
    skipped = [r["member"] for r in ordered[: top10[-1]["rank"]] if r["member"] not in ov_names]
    _require_all_photos(
        _fetch_photos([(r["rank"], r["member"], r["group"]) for r in top10]), "brandrep")
    out = OUT / f"brandrep_{period}"
    cover = make_text_cover([period.replace("년", "년 "), "걸그룹 브랜드평판", "TOP 10"],
                            "내 최애는 몇 위? 끝까지 확인!",
                            out / "00_cover.jpg", kicker="공식 데이터", accent_line_idx=2)
    frames, names = [cover], []
    for r in sorted(top10, key=lambda x: -x["rank"]):  # 10위 → 1위
        rec = fetch_photo(r["member"])
        names.append(r["member"])
        frames.append(make_member_photo_card(
            (rec or {}).get("path"), r["member"], r["group"],
            out / f"rank{r['rank']:02d}.jpg",
            sub=f"브랜드평판 지수 {r['score']:,}", big_text=f"{r['rank']}"))
    outro = make_cta_card(["출처: 한국기업평판연구소", f"{data.get('source_date','')} 발표", "",
                           "최애 순위 예측 성공했나요?", "댓글로 알려주세요"],
                          out / "99_outro.jpg", emphasis="1위까지 확인 완료!")
    frames.append(outro)
    durations = [1.8] + [2.2] * 10 + [2.5]
    mp4 = make_slideshow_video(frames, out / "brandrep.mp4", durations=durations,
                               crossfade=0.25, bgm_path=_bgm(date), bgm_volume=0.35)
    attribution = _attribution(names)
    skip_note = (f"\n(사진 사용이 가능한 멤버 기준 — {', '.join(skipped)} 제외)"
                 if skipped else "")
    caption = (f"{period} 걸그룹 개인 브랜드평판 TOP10 📊\n"
               "10위부터 1위까지 — 내 최애는 몇 위일까요?\n"
               f"출처: 한국기업평판연구소 ({data.get('source_date','')}){skip_note}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}"
               + (f"\n\n{attribution}" if attribution else ""))
    return _post_reel(mp4, caption, "최애 순위 맞히셨나요? 댓글로!",
                      topic_id, f"브랜드평판 TOP10 {period}", "eng_brandrep", dry,
                      yt_title=f"{period} 걸그룹 브랜드평판 TOP10 카운트다운")


# ─────────────────────────────── 6) 컴백 캘린더 (저장형 자산) ──
# 2026-W34 트렌드 스카우트 채택안 1번 — "저장 0을 깨라". 데이터는
# data/comeback_calendar.json (2개 이상 출처 교차 확인된 확정 일정만, 수기 갱신).
CAL_PATH = ROOT / "data" / "comeback_calendar.json"


def run_calendar(date, dry):
    data = json.loads(CAL_PATH.read_text(encoding="utf-8"))
    # 지난 일정은 자동 제외 — 오늘 이후만
    entries = [e for e in data["entries"] if e["date"] >= date.isoformat()]
    topic_id = f"eng_calendar_{data['updated']}"
    if not dry and _already_posted(topic_id):
        print("✅ 이 버전 캘린더 이미 게시 — skip (데이터 갱신 시 updated 날짜 변경)")
        return 0
    if len(entries) < 2:
        print(f"⚠️ 남은 확정 일정 {len(entries)}건 — 캘린더 게시 생략 (데이터 갱신 필요)")
        return 0
    from make_engagement_cards import make_text_cover, make_calendar_card, make_cta_card
    out = OUT / f"calendar_{data['updated']}"
    cover = make_text_cover(["다가오는", "걸그룹 컴백"], f"{data['period']} · 확정 {len(entries)}건",
                            out / "00_cover.jpg", kicker="저장해두고 챙기세요")
    cal = make_calendar_card(data["period"], entries, out / "01_cal.jpg",
                             disclaimer=data.get("disclaimer", ""))
    cta = make_cta_card(["빠진 일정이 있다면", "댓글로 제보해주세요", "",
                         "제보 반영해서 갱신본으로 올립니다"],
                        out / "02_cta.jpg", emphasis="🔖 저장 필수")
    listing = " · ".join(f"{int(e['date'][5:7])}/{int(e['date'][8:10])} {e['name']}"
                         for e in entries)
    caption = (f"걸그룹 컴백 캘린더 📅 {data['period']}\n"
               f"{listing}\n\n"
               f"저장해두면 놓칠 일 없어요. 빠진 일정은 댓글로 제보 — 갱신본에 반영합니다.\n"
               f"({data.get('disclaimer','')})\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}")
    return _post_carousel([cover, cal, cta], caption,
                          "빠진 컴백 일정 제보 받아요 ⬇️ 갱신본에 반영!",
                          topic_id, f"컴백 캘린더 {data['period']}", "eng_calendar", dry)


# ─────────────── 6.5) 신인 걸그룹 브랜드평판 카운트다운 (월간, 릴스) ──
# 2026-09 신설 — 한국기업평판연구소 "신인 아이돌그룹 브랜드평판"(보이+걸 통합
# TOP30, 매월 1일경 발표)에서 걸그룹만 발췌한 월간 랭킹. 데이터는
# data/rookie_girlgroup_brand_rep.json (뉴스 매체 2곳 이상 교차 검증 후 수기 갱신).
# 사진은 개인이 아니라 "그룹 단체 사진"(assets/group_photos/, 커먼즈 자유
# 라이선스 + 다운로드 시점 재검증) — 단체 사진이 없는 그룹은 카드에서 빼되,
# 순위 번호는 발췌 랭킹 그대로 유지하고 캡션에 전체 순위+제외 사실을 명기한다.
ROOKIE_PATH = ROOT / "data" / "rookie_girlgroup_brand_rep.json"
ROOKIE_MIN_CARDS = 6


def _group_attribution(groups) -> str:
    """그룹 단체사진 출처 표기 — 캐시된 그룹당 한 줄."""
    from warm_group_photo_cache import load_group_cache
    attr = load_group_cache()
    lines = []
    for g in groups:
        rec = attr.get(g, {})
        if not rec.get("path"):
            continue
        a = rec.get("artist") or "Wikimedia 기여자"
        lic = rec.get("license") or "CC"
        lines.append(f"사진 출처: {g} — {a} ({lic}, Wikimedia Commons)")
    return "\n".join(lines[:12])


def run_rookie(date, dry):
    from warm_group_photo_cache import group_cached_photo
    data = json.loads(ROOKIE_PATH.read_text(encoding="utf-8"))
    period = data["period"].replace(" ", "")
    topic_id = f"eng_rookie_brandrep_{period}"
    if not dry and _already_posted(topic_id):
        print(f"✅ {period} 신인 걸그룹 랭킹 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_group_rank_card, make_cta_card
    from make_video import make_slideshow_video

    ordered = sorted(data["rankings"], key=lambda r: r["gg_rank"])
    with_photo = [r for r in ordered if group_cached_photo(r["group"])]
    if len(with_photo) < ROOKIE_MIN_CARDS:
        raise PhotoCoverageError(
            f"[rookie] 단체 실사 확보 그룹이 {len(with_photo)}/{len(ordered)}개뿐 "
            f"(최소 {ROOKIE_MIN_CARDS}) — warm_group_photo_cache.py 로 캐시를 채우세요. "
            "미확보: " + ", ".join(r["group"] for r in ordered
                                  if not group_cached_photo(r["group"])))
    skipped = [r["group"] for r in ordered if not group_cached_photo(r["group"])]

    out = OUT / f"rookie_{period}"
    cover = make_text_cover([period.replace("년", "년 "), "신인 걸그룹", "브랜드평판 랭킹"],
                            "이번 달 대세 신인은? 끝까지 확인!",
                            out / "00_cover.jpg", kicker="공식 데이터", accent_line_idx=1)
    frames = [cover]
    for r in sorted(with_photo, key=lambda x: -x["gg_rank"]):  # 하위 → 1위
        rec = group_cached_photo(r["group"])
        chg = r.get("change_pct")
        chg_txt = ("" if chg is None else
                   f" · 전월 {'▲' if chg >= 0 else '▼'}{abs(chg):.1f}%")
        frames.append(make_group_rank_card(
            rec["path"], r["gg_rank"], r["group"], r.get("group_en", ""),
            (f"브랜드평판 지수 {r['score']:,}{chg_txt}" if r.get("score")
             else f"보이그룹 포함 통합 {r['overall_rank']}위{chg_txt}"),
            out / f"rank{r['gg_rank']:02d}.jpg"))
    frames.append(make_cta_card(
        ["출처: 한국기업평판연구소", f"{data.get('source_date', '')} 발표",
         "2023년 이후 데뷔 그룹 대상", "", "다음 달 1위 예측은?", "댓글로 남겨주세요"],
        out / "99_outro.jpg", emphasis="내 최애 신인 몇 위?"))
    durations = [1.8] + [2.2] * len(with_photo) + [2.5]
    mp4 = make_slideshow_video(frames, out / "rookie.mp4", durations=durations,
                               crossfade=0.25, bgm_path=_bgm(date), bgm_volume=0.35)

    listing = " · ".join(f"{r['gg_rank']}위 {r['group']}" for r in ordered)
    skip_note = (f"\n(영상은 자유 라이선스 단체 사진이 있는 그룹 기준 — "
                 f"{', '.join(skipped)}는 순위 텍스트로만 표기)" if skipped else "")
    attribution = _group_attribution([r["group"] for r in with_photo])
    caption = (f"{period} 신인 걸그룹 브랜드평판 랭킹 🌱\n"
               f"{listing}\n"
               f"출처: 한국기업평판연구소 ({data.get('source_date', '')} 발표, "
               f"2023년 이후 데뷔 보이+걸그룹 통합 TOP30 중 걸그룹 발췌){skip_note}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #신인걸그룹 #4세대걸그룹"
               + (f"\n\n{attribution}" if attribution else ""))
    return _post_reel(mp4, caption, "다음 달 신인 1위 예측 댓글로! 🌱",
                      topic_id, f"신인 걸그룹 랭킹 {period}", "eng_rookie", dry,
                      yt_title=f"{period} 신인 걸그룹 브랜드평판 랭킹 카운트다운")


# ─────────────────────────────── 7) 걸그룹 상식 등급전 (퀴즈 릴스) ──
# 스카우트 채택안 3번. 문항은 저장소에서 이미 검증된 데이터(group_rosters·
# 브랜드평판)에서만 프로그램으로 생성 — 날조 위험 0. 분쟁/활동중단 이슈가 있는
# 그룹(뉴진스·베이비몬스터)과 보이그룹은 문항에서 제외.
QUIZ_EXCLUDE_GROUPS = {"뉴진스", "BABYMONSTER", "RIIZE", "ATEEZ", "CORTIS",
                       "KickFlip", "NCT", "P1Harmony", "TWS", "TXT", "더보이즈",
                       "보이넥스트도어", "스트레이키즈", "엔하이픈", "제로베이스원", "트레저"}


def _quiz_pool():
    rosters = json.loads((ROOT / "data" / "group_rosters.json").read_text(encoding="utf-8"))["groups"]
    return {g: r for g, r in rosters.items()
            if g not in QUIZ_EXCLUDE_GROUPS and len(r.get("members", [])) >= 4}


def _build_quiz(date, n=5):
    """검증 데이터 기반 5문항 — (질문, 보기4, 정답 인덱스)."""
    rng = _seed_for(date, "quiz")
    pool = _quiz_pool()
    groups = sorted(pool)
    qs = []

    def member_of(g):
        return rng.choice(pool[g]["members"])

    # 유형1·2: "다음 중 ○○ 멤버는?" x2 — 정답 1 + 타 그룹 멤버 3
    for g in rng.sample(groups, 2):
        others = [x for x in groups if x != g]
        opts = [member_of(g)] + [member_of(o) for o in rng.sample(others, 3)]
        ans = opts[0]; rng.shuffle(opts)
        qs.append((f"다음 중 {g} 멤버는?", opts, opts.index(ans)))
    # 유형3: 역매칭 "'○○'가 속한 그룹은?"
    g = rng.choice(groups)
    m = member_of(g)
    opts = [g] + rng.sample([x for x in groups if x != g], 3)
    ans = opts[0]; rng.shuffle(opts)
    qs.append((f"'{m}' — 소속 그룹은?", opts, opts.index(ans)))
    # 유형4: 멤버 수
    g = rng.choice([x for x in groups if x not in ("소녀시대",)])  # 활동 형태 논쟁 여지 그룹 제외
    correct = len(pool[g]["members"])
    opts_n = sorted({correct, correct + 1, max(2, correct - 1), correct + 2})[:4]
    while len(opts_n) < 4:
        opts_n.append(max(opts_n) + 1)
    rng.shuffle(opts_n)
    qs.append((f"{g} — 현재 몇 인조? (2026년 기준)",
               [f"{x}인조" for x in opts_n], opts_n.index(correct)))
    # 유형5: 브랜드평판 (자체 데이터)
    br = json.loads(BRANDREP_PATH.read_text(encoding="utf-8"))
    top = sorted(br["rankings"], key=lambda r: r["rank"])
    first = top[0]
    distract = [r["member"] for r in top[1:4]]
    opts = [first["member"]] + distract
    ans = opts[0]; rng.shuffle(opts)
    qs.append((f"{br['period']} 걸그룹 개인 브랜드평판 1위는?", opts, opts.index(ans)))

    rng.shuffle(qs)
    return qs[:n]


def run_quiz(date, dry):
    topic_id = f"eng_quiz_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 상식 등급전 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_quiz_card, make_grade_card
    from make_video import make_slideshow_video

    qs = _build_quiz(date)
    out = OUT / f"quiz_{date.isoformat()}"
    cover = make_text_cover(["걸그룹 상식", "등급전"], "5문항 · 3초 안에 답하기",
                            out / "00_cover.jpg", kicker="너 얼마나 아는데?")
    paths, durations = [cover], [1.8]
    for i, (q, opts, ans) in enumerate(qs, 1):
        paths.append(make_quiz_card(i, len(qs), q, opts, out / f"q{i}_q.jpg",
                                    countdown="3초"))
        durations.append(3.5)
        paths.append(make_quiz_card(i, len(qs), q, opts, out / f"q{i}_a.jpg",
                                    answer_idx=ans))
        durations.append(1.2)
    paths.append(make_grade_card(out / "99_grade.jpg"))
    durations.append(3.0)

    mp4 = make_slideshow_video(paths, out / "quiz.mp4", durations=durations,
                               crossfade=0.0, bgm_path=_bgm(date), bgm_volume=0.35)
    caption = ("걸그룹 상식 등급전 🎓 5문항, 문항당 3초!\n"
               "몇 개 맞혔는지 댓글로 (0~5) — 5개면 고인물 인정 👑\n"
               "출처: 공식 프로필 · 한국기업평판연구소\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS}")
    cov = _cover(out, ["걸그룹 상식 등급전", "5문항, 몇 개 맞힐까?"], "퀴즈", bg=_quiz_bg())
    return _post_reel(mp4, caption, "몇 개 맞혔어요? 0~5 댓글로!",
                      topic_id, f"상식 등급전 {date.isoformat()}", "eng_quiz", dry,
                      yt_title=f"걸그룹 상식 등급전 — 너 얼마나 아는데? #{date.strftime('%m%d')}",
                      cover=cov)


# ─────────────────────────── 7b) 이모지로 걸그룹 맞히기 (퀴즈 릴스, 시즌제) ──
# 2026-09 벤치마크 채택 — YT 'Guess The K-Pop Group (Emoji)' 75만·42만 조회.
# 사진·음원 0(그룹명 리버스만)이라 저작권 리스크 0. 금요일 퀴즈 슬롯에서 상식
# 등급전과 격주 교대. Part 번호는 ledger 의 게시 횟수 + 1.
EMOJI_QUIZ_PATH = ROOT / "data" / "emoji_group_quiz.json"
EMOJI_QUIZ_N = 6


def _emoji_part_no() -> int:
    import post_ledger
    led = post_ledger.load_ledger()
    return 1 + sum(1 for e in led.get("entries", [])
                   if (e.get("topic_id") or "").startswith("eng_emoji_quiz_"))


def _build_emoji_quiz(date, n=EMOJI_QUIZ_N):
    """(이모지, 보기4, 정답 idx, 힌트) × n — 최근 4회 출제 그룹은 제외해 시즌 내 중복 최소화."""
    rng = _seed_for(date, "emoji_quiz")
    items = json.loads(EMOJI_QUIZ_PATH.read_text(encoding="utf-8"))["items"]
    recent = set()
    try:
        import post_ledger
        led = post_ledger.load_ledger()
        for e in led.get("entries", [])[-40:]:
            if (e.get("topic_id") or "").startswith("eng_emoji_quiz_"):
                recent.update((e.get("meta") or {}).get("groups") or [])
    except Exception:
        pass
    fresh = [i for i in items if i["group"] not in recent] or items
    picks = rng.sample(fresh, min(n, len(fresh)))
    all_groups = [i["group"] for i in items]
    qs = []
    for it in picks:
        opts = [it["group"]] + rng.sample([g for g in all_groups if g != it["group"]], 3)
        rng.shuffle(opts)
        qs.append((it["emoji"], opts, opts.index(it["group"]), it.get("hint", "")))
    return qs


def run_emoji_quiz(date, dry):
    topic_id = f"eng_emoji_quiz_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 이모지 퀴즈 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_text_cover, make_emoji_quiz_card, make_cta_card
    from make_video import make_slideshow_video

    part = _emoji_part_no()
    qs = _build_emoji_quiz(date)
    out = OUT / f"emoji_quiz_{date.isoformat()}"
    cover = make_text_cover(["이모지로", "걸그룹 맞히기", f"Part {part}"],
                            f"{len(qs)}문항 · 3초 안에 답하기",
                            out / "00_cover.jpg", kicker="찐팬 테스트", accent_line_idx=2)
    paths, durations = [cover], [1.8]
    try:
        for i, (emo, opts, ans, hint) in enumerate(qs, 1):
            paths.append(make_emoji_quiz_card(i, len(qs), emo, opts, out / f"q{i}_q.jpg",
                                              countdown="3초"))
            durations.append(3.5)
            paths.append(make_emoji_quiz_card(i, len(qs), emo, opts, out / f"q{i}_a.jpg",
                                              answer_idx=ans, hint=hint))
            durations.append(1.4)
    except RuntimeError as e:
        raise PhotoCoverageError(f"[emoji_quiz] {e}")  # 깨진 카드로 게시하지 않음
    paths.append(make_cta_card([f"{len(qs)}개 중 몇 개 맞혔어요?", "댓글로 점수 남기기", "",
                                f"다음 Part {part + 1}은 2주 뒤 금요일"],
                               out / "99_cta.jpg", emphasis=f"{len(qs)}/{len(qs)} = 찐팬 인정 👑"))
    durations.append(3.0)
    mp4 = make_slideshow_video(paths, out / "emoji_quiz.mp4", durations=durations,
                               crossfade=0.0, bgm_path=_bgm(date), bgm_volume=0.35)
    caption = (f"이모지로 걸그룹 맞히기 Part {part} 🧩 {len(qs)}문항, 문항당 3초!\n"
               f"몇 개 맞혔는지 댓글로 (0~{len(qs)}) — 전부 맞히면 찐팬 인정 👑\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #이모지퀴즈 #걸그룹퀴즈")
    cov = _cover(out, ["이모지로 걸그룹 맞히기", f"Part {part}, 찐팬 테스트"], "퀴즈", bg=_quiz_bg())
    return _post_reel(mp4, caption, f"몇 개 맞혔어요? 0~{len(qs)} 댓글로! 🧩",
                      topic_id, f"이모지 퀴즈 Part {part}", "eng_emoji_quiz", dry,
                      yt_title=f"이모지로 걸그룹 맞히기 Part {part} — 찐팬 테스트",
                      meta={"groups": [q[1][q[2]] for q in qs], "part": part}, cover=cov)


def run_friday(date, dry):
    """금요일 퀴즈 슬롯 — ISO 주차 짝수: 이모지 퀴즈 / 홀수: 상식 등급전 (격주 교대)."""
    week = date.isocalendar()[1]
    return run_emoji_quiz(date, dry) if week % 2 == 0 else run_quiz(date, dry)


# ─────────────────────────── 8) 덕질 체크리스트 빙고 (저장형 캐러셀) ──
# 스카우트 2026-W40 채택안 1 (추천도 9/10). 사진·실존 인물·사실검증 0 — 팬의
# '행동' 25칸만. 체크하려면 저장이 필수라 저장 지표를 구조적으로 만든다.
# 시즌은 data/bingo_seasons.json 순서로 소비(ledger 게시 수 = 다음 시즌 index).
BINGO_PATH = ROOT / "data" / "bingo_seasons.json"


def _bingo_posted_ids() -> set:
    import post_ledger
    led = post_ledger.load_ledger()
    return {(e.get("topic_id") or "")[len("eng_bingo_"):]
            for e in led.get("entries", []) if (e.get("topic_id") or "").startswith("eng_bingo_")}


def run_bingo(date, dry):
    data = json.loads(BINGO_PATH.read_text(encoding="utf-8"))
    done = _bingo_posted_ids()
    pending = [s for s in data["seasons"] if s["id"] not in done]
    if not pending:
        print("✅ 빙고 시즌 전부 게시됨 — data/bingo_seasons.json 에 시즌을 추가하면 재개")
        return 0
    season = pending[0]
    topic_id = f"eng_bingo_{season['id']}"
    from make_engagement_cards import make_text_cover, make_bingo_card, make_bingo_score_card, make_cta_card
    out = OUT / f"bingo_{season['id']}"
    n_prev = len(done)
    cover = make_text_cover(["덕질", "체크리스트 빙고"], f"{season['title'].split('·')[-1].strip()} · 25칸 중 몇 칸?",
                            out / "00_cover.jpg", kicker=season.get("kicker", ""), accent_line_idx=1)
    grid = make_bingo_card(season["title"], season["items"], out / "01_bingo.jpg",
                           kicker=season.get("kicker", ""))
    score = make_bingo_score_card(data["tiers"], out / "02_score.jpg")
    cta = make_cta_card(["캡처해서 체크한 다음", "스토리에 올리고 @daily_enter_kr 태그", "",
                         "댓글엔 숫자만 (0~25)", "다음 시즌은 다음 주 화요일"],
                        out / "03_cta.jpg", emphasis="저장 필수 🔖")
    items_txt = " / ".join(i for i in season["items"] if i != "FREE")
    caption = (f"{season['title']} ✅ 25칸 중 몇 칸?\n"
               f"{items_txt}\n\n"
               "🔖 저장해서 캡처 → 체크 → 스토리에 @daily_enter_kr 태그하면 리그램!\n"
               "댓글에는 숫자만 (0~25) — 20칸 이상이면 고인물 👑\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #덕질빙고 #덕질체크리스트")
    return _post_carousel([cover, grid, score, cta], caption,
                          "몇 칸 체크했어요? 숫자만 댓글로! (0~25)",
                          topic_id, f"덕질 빙고 {season['title']}", "eng_bingo", dry,
                          meta={"season": season["id"], "n_prev": n_prev})


# ─────────────────────── 9) '딱 한 명' 3지선다 (레퍼런스 카피, 2026-10-29) ──
# @soominiverse(3만 팔로워) 의 'OO에 딱 한 명을 데려갈 수 있다면? A/B/C' 포맷을
# 채널 규칙으로 변형: 상황/능력 질문만(연애·외모·친척사칭 금지), 만 18세 이상 +
# 커먼즈 검증 실사 멤버만, 3명 모두 다른 그룹. 정지 카드 + Ken Burns 릴스.
PICK3_PATH = ROOT / "data" / "pick3_scenarios.json"


def _build_pick3(date):
    from idol_photo import _adult_gate
    cfg = json.loads(PICK3_PATH.read_text(encoding="utf-8"))
    rng = _seed_for(date, "pick3")
    import post_ledger
    recent_q, recent_m = set(), set()
    for e in post_ledger.load_ledger().get("entries", [])[-60:]:
        if (e.get("topic_id") or "").startswith("eng_pick3_"):
            m = e.get("meta") or {}
            recent_q.add(m.get("q")); recent_m.update(m.get("members") or [])
    sc = [x for x in cfg["scenarios"] if x["q"] not in recent_q] or cfg["scenarios"]
    scenario = rng.choice(sc)
    pool = [(r, n, g) for r, n, g in _load_pool()
            if n not in cfg.get("exclude_members", []) and _adult_gate(n)]
    fresh = [p for p in pool if p[1] not in recent_m] or pool
    rng.shuffle(fresh)
    picks, groups = [], set()
    for r, n, g in fresh:
        if g in groups:
            continue
        picks.append((r, n, g)); groups.add(g)
        if len(picks) == 3:
            break
    if len(picks) < 3:
        raise PhotoCoverageError("[pick3] 서로 다른 그룹의 성인 실사 멤버 3명을 확보하지 못함")
    return scenario, picks


SCENE_CACHE = ROOT / "output_enter" / "pick3_scenes"


def _pick3_style(date) -> str:
    """'scene'(AI 장면 + 이름 카드) / 'photo'(커먼즈 실사). ISO 주차 격주 A/B.
    PICK3_STYLE 환경변수로 강제 가능."""
    forced = os.environ.get("PICK3_STYLE", "").strip()
    if forced in ("scene", "photo"):
        return forced
    return "scene" if date.isocalendar()[1] % 2 == 0 else "photo"


_KO_GROUP = {"Billlie": "빌리", "Hearts2Hearts": "하츠투하츠", "ITZY": "있지", "KIIIKIII": "키키",
             "KISS OF LIFE": "키스오브라이프", "Kep1er": "케플러", "MEOVV": "미야오", "STAYC": "스테이씨"}


def _korean_group_name(key: str, roster: dict) -> str:
    if key in _KO_GROUP:
        return _KO_GROUP[key]
    if re.search(r"[가-힣]", key):
        return key
    for a in roster.get("aliases_of_group") or []:
        if re.search(r"[가-힣]", a):
            return a
    return key


def _build_pick3_names(date, scenario):
    """장면판 인물: 검증 로스터 전체의 성인 걸그룹 멤버(생년 확인 필수), 3명 다른 그룹."""
    cfg = json.loads(PICK3_PATH.read_text(encoding="utf-8"))
    rosters = json.loads((ROOT / "data" / "group_rosters.json").read_text(encoding="utf-8"))["groups"]
    excl = set(cfg.get("scene_exclude_members", [])) | set(cfg.get("exclude_members", []))
    rng = _seed_for(date, "pick3_names")
    import post_ledger
    recent = set()
    for e in post_ledger.load_ledger().get("entries", [])[-60:]:
        if (e.get("topic_id") or "").startswith("eng_pick3_"):
            recent.update((e.get("meta") or {}).get("members") or [])
    pool = []
    for gkey, r in rosters.items():
        if gkey in QUIZ_EXCLUDE_GROUPS:  # 보이그룹·분쟁/활동중단 그룹 제외
            continue
        gname = _korean_group_name(gkey, r)
        for m in r.get("members", []):
            b = (r.get("birthdays") or {}).get(m)
            if not b or m in excl or m in (r.get("former") or []):
                continue
            by, bm, bd = (int(x) for x in b.split("-"))
            age = date.year - by - ((date.month, date.day) < (bm, bd))
            if age >= 18:
                pool.append((m, gname))
    fresh = [p for p in pool if p[0] not in recent] or pool
    rng.shuffle(fresh)
    picks, groups = [], set()
    for m, g in fresh:
        if g in groups:
            continue
        picks.append((m, g)); groups.add(g)
        if len(picks) == 3:
            break
    if len(picks) < 3:
        raise PhotoCoverageError("[pick3] 장면판 성인 멤버 3명을 확보하지 못함")
    return picks


def _scene_image(slug: str):
    """Cloudinary manwon/pick3_scenes/<slug> → 로컬 캐시. 실패 시 None."""
    path = SCENE_CACHE / f"{slug}.jpg"
    if path.exists() and path.stat().st_size > 5000:
        return path
    cloud = os.environ.get("CLOUDINARY_CLOUD_NAME", "").strip()
    if not cloud:
        return None
    import requests
    url = (f"https://res.cloudinary.com/{cloud}/image/upload/"
           f"c_fill,w_1020,h_608,q_88/manwon/pick3_scenes/{slug}.jpg")
    try:
        r = requests.get(url, timeout=30)
        if r.ok and len(r.content) > 5000:
            SCENE_CACHE.mkdir(parents=True, exist_ok=True)
            path.write_bytes(r.content)
            return path
        print(f"⚠️ 장면 이미지 HTTP {r.status_code}: {slug}")
    except Exception as e:
        print(f"⚠️ 장면 이미지 다운로드 실패: {slug} — {e}")
    return None


def run_pick3(date, dry):
    topic_id = f"eng_pick3_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 3지선다 이미 게시 — skip")
        return 0
    from make_engagement_cards import make_pick3_card
    from make_video import make_motion_video
    scenario, photo_picks = _build_pick3(date)
    style = _pick3_style(date)
    scene = _scene_image(scenario["scene"]) if style == "scene" and scenario.get("scene") else None
    if style == "scene" and scene is None:
        print("⚠️ 장면 이미지 없음 — 실사판으로 대체")
        style = "photo"
    labels = "ABC"
    out = OUT / f"pick3_{date.isoformat()}"
    if style == "scene":
        cards = [{"label": labels[i], "name": m, "group": g}
                 for i, (m, g) in enumerate(_build_pick3_names(date, scenario))]
        jpg = make_pick3_card(scenario["q"], scenario.get("hl", ""), cards, out / "pick3.jpg",
                              scene_path=str(scene))
        credit = "장면 일러스트: AI 생성"
    else:
        fetched = _fetch_photos(photo_picks)
        _require_all_photos(fetched, "pick3")
        cards = [{"label": labels[i], "name": f["name"], "group": f["group"],
                  "photo_path": f["photo_path"]} for i, f in enumerate(fetched)]
        jpg = make_pick3_card(scenario["q"], scenario.get("hl", ""), cards, out / "pick3.jpg")
        credit = _attribution([c["name"] for c in cards])
    mp4 = make_motion_video(image_path=jpg, output_path=out / "pick3.mp4",
                            duration=12.0, bgm_path=_bgm(date), motion="static")
    names = [c["name"] for c in cards]
    listing = " / ".join(f"{c['label']}. {c['name']}({c['group']})" for c in cards)
    song_line, song_tags = _song_bits([(c["name"], c["group"]) for c in cards])
    caption = (f"{scenario['q']}\n{listing}\n\n"
               "A · B · C 중 하나 + 이유를 댓글로!\n"
               "👥 친구 태그해서 누구 픽이 맞는지 대결"
               f"{song_line}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #밸런스게임 #걸그룹조합{song_tags}"
               + (f"\n\n{credit}" if credit else ""))
    if style == "scene":
        cov = _cover(out, _split_q(scenario["q"]), "딱 한 명", bg=scene)
    else:
        cov = _cover(out, _split_q(scenario["q"]), "딱 한 명",
                     photos=[c["photo_path"] for c in cards], names=names)
    return _post_reel(mp4, caption, "A · B · C 중 당신의 선택은? 이유도 같이!",
                      topic_id, f"딱 한 명 3지선다 {date.isoformat()}", "eng_pick3", dry,
                      yt_title=f"{scenario['q']} #걸그룹 #밸런스게임",
                      meta={"q": scenario["q"], "members": names, "style": style}, cover=cov)


# ──────────────────────── 10) 시즌 1:1 VS 대결 (2026-12, 크리스마스 시즌) ──
# 레퍼런스: brakiioo '카리나 잡기 04 — 이중 누가 더 좋아?' (공유 4,281·투표 4,735).
# 가져온 것: 1 vs 2 구도, 시즌 테마(버건디·골드), 시리즈 번호, '1 or 2' 댓글 투표.
# 가져오지 않은 것: 실존 아이돌 AI 합성·노출 의상, 외모 맞대결 질문.
VS_PATH = ROOT / "data" / "vs_scenarios.json"
VS_CACHE = ROOT / "output_enter" / "vs_bg"


def _cloud_bg(public_id: str, transform: str, cache: Path):
    # 저장소 사본(sync_cloud_assets.yml) 우선 — 네트워크 없이 검수된 배경을 쓴다.
    repo = ROOT / "assets" / "cloud_bg" / (public_id.replace("/", "_") + ".jpg")
    if repo.exists() and repo.stat().st_size > 5000:
        return repo
    if cache.exists() and cache.stat().st_size > 5000:
        return cache
    cloud = os.environ.get("CLOUDINARY_CLOUD_NAME", "").strip()
    if not cloud:
        return None
    import requests
    url = f"https://res.cloudinary.com/{cloud}/image/upload/{transform}/{public_id}.jpg"
    try:
        r = requests.get(url, timeout=30)
        if r.ok and len(r.content) > 5000:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(r.content)
            return cache
        print(f"⚠️ 배경 HTTP {r.status_code}: {public_id}")
    except Exception as e:
        print(f"⚠️ 배경 다운로드 실패: {public_id} — {e}")
    return None


def run_vs(date, dry):
    from datetime import date as _d
    cfg = json.loads(VS_PATH.read_text(encoding="utf-8"))
    # 날짜에 맞는 시즌 → 없으면 evergreen. 둘 다 없으면 skip.
    sea = next((s for s in cfg.get("seasons", [])
                if _d.fromisoformat(s["start"]) <= date <= _d.fromisoformat(s["end"])),
               cfg.get("evergreen"))
    if not sea:
        print("📅 해당 날짜 VS 시즌 없음 — skip")
        return 0
    print(f"🎯 VS 시즌: {sea['id']} ({sea['title']})")
    topic_id = f"eng_vs_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 VS 이미 게시 — skip")
        return 0
    from idol_photo import _adult_gate
    from make_engagement_cards import make_vs_card
    from make_video import make_motion_video
    import post_ledger
    rng = _seed_for(date, "vs")
    past = [e for e in post_ledger.load_ledger().get("entries", [])
            if (e.get("topic_id") or "").startswith("eng_vs_")]
    in_season = [e for e in past if (e.get("meta") or {}).get("season") == sea["id"]]
    used_q = {(e.get("meta") or {}).get("q") for e in in_season}
    recent_q = {(e.get("meta") or {}).get("q") for e in past[-6:]}
    recent_m = {m for e in past[-6:] for m in (e.get("meta") or {}).get("members") or []}
    # 시즌 안에서는 질문 재사용 없이 소진 → 다 쓰면 최근 6개만 피함.
    qs = ([q for q in sea["questions"] if q["q"] not in used_q]
          or [q for q in sea["questions"] if q["q"] not in recent_q] or sea["questions"])
    q = rng.choice(qs)
    pool = [(r, n, g) for r, n, g in _load_pool()
            if n not in cfg.get("exclude_members", []) and _adult_gate(n)]
    fresh = [p for p in pool if p[1] not in recent_m] or pool
    rng.shuffle(fresh)
    picks, groups = [], set()
    for r, n, g in fresh:
        if g not in groups:
            picks.append((r, n, g)); groups.add(g)
        if len(picks) == 2:
            break
    fetched = _fetch_photos(picks)
    _require_all_photos(fetched, "vs")
    n = len(in_season) + 1
    bg_id = sea["backgrounds"][(n - 1) % len(sea["backgrounds"])]
    bg = _cloud_bg(f"manwon/vs_bg/{bg_id}", "c_fill,w_1080,h_1920,q_88", VS_CACHE / f"{bg_id}.jpg")
    L, R = ({"num": i + 1, "name": f["name"], "group": f["group"], "photo_path": f["photo_path"]}
            for i, f in enumerate(fetched))
    title = f"{sea['title']} {n:02d}"
    out = OUT / f"vs_{date.isoformat()}"
    jpg = make_vs_card(title, q["q"], q.get("hl", ""), L, R, out / "vs.jpg",
                       bg_path=str(bg) if bg else None)
    mp4 = make_motion_video(image_path=jpg, output_path=out / "vs.mp4",
                            duration=10.0, bgm_path=_bgm(date), motion="static")
    names = [L["name"], R["name"]]
    attr = _attribution(names)
    emoji = sea.get("emoji", "⚡")
    song_line, song_tags = _song_bits([(L["name"], L["group"]), (R["name"], R["group"])])
    caption = (f"{title} {emoji} {q['q']}\n1. {L['name']}({L['group']}) vs 2. {R['name']}({R['group']})\n\n"
               "1 or 2 댓글로 — 이유도 같이!\n👥 친구 태그해서 누구 편인지 대결"
               f"{song_line}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} {sea.get('tags', '#VS #밸런스게임')}{song_tags}"
               + (f"\n\n{attr}" if attr else "") + "\n배경 이미지: AI 생성")
    cov = _cover(out, _split_q(q["q"]), "VS", photos=[L["photo_path"], R["photo_path"]],
                 names=names)
    return _post_reel(mp4, caption, f"1 or 2? 이유도 댓글로! {emoji}",
                      topic_id, title, "eng_vs", dry,
                      yt_title=f"{title} {q['q']} #걸그룹",
                      meta={"q": q["q"], "members": names, "season": sea["id"], "n": n},
                      cover=cov)


# ───────────────────────────────────────────────────── 멈춰 게임(공 홉) ──
STOPBALL_PATH = ROOT / "data" / "stopball_topics.json"


def run_stopball(date, dry):
    """3x3 멤버판 위를 공이 튀어다님 → 시청자가 멈춘 순간 빛나는 칸이 결과.
    (구 run_pause 의 0.15초 사진 깜빡임은 반응 0 — 판 전체가 보이고 공만 움직이는 게임형으로 교체)"""
    topic_id = f"eng_stopball_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 멈춰 게임 이미 게시 — skip")
        return 0
    from make_stopball import make_stopball_video
    import post_ledger
    cfg = json.loads(STOPBALL_PATH.read_text(encoding="utf-8"))
    past = [e for e in post_ledger.load_ledger().get("entries", [])
            if (e.get("topic_id") or "").startswith("eng_stopball_")]
    recent_q = {tuple((e.get("meta") or {}).get("q") or []) for e in past[-6:]}
    recent_m = {m for e in past[-2:] for m in (e.get("meta") or {}).get("members") or []}
    topics = [t for t in cfg["topics"] if tuple(t["q"]) not in recent_q] or cfg["topics"]
    rng = _seed_for(date, "stopball")
    topic = topics[len(past) % len(topics)]
    from idol_photo import _adult_gate
    excl = set(json.loads(VS_PATH.read_text(encoding="utf-8")).get("exclude_members", []))
    pool = [p for p in _load_pool() if p[1] not in excl and _adult_gate(p[1])]
    fresh = [p for p in pool if p[1] not in recent_m]
    if len(fresh) < 9:
        fresh = pool
    rng.shuffle(fresh)
    picks, per_group = [], {}
    for r, n, g in fresh:  # 한 그룹 최대 2명 — 판이 한 그룹으로 쏠리지 않게
        if per_group.get(g, 0) >= 2:
            continue
        picks.append((r, n, g)); per_group[g] = per_group.get(g, 0) + 1
        if len(picks) == 9:
            break
    fetched = _fetch_photos(picks)
    _require_all_photos(fetched, "stopball")
    out = OUT / f"stopball_{date.isoformat()}"
    members = [{"name": f["name"], "group": f["group"], "photo_path": f["photo_path"]} for f in fetched]
    mp4 = make_stopball_video(topic["q"], members, out / "stopball.mp4", bgm_path=_bgm(date),
                              seconds=15.0, seed=int(date.strftime("%Y%m%d")))
    names = [m["name"] for m in members]
    attr = _attribution(names)
    song_line, song_tags = _song_bits([(m["name"], m["group"]) for m in members[:3]])
    q = " ".join(topic["q"])
    caption = (f"✋ 멈춰 게임 — {q}\n"
               "영상을 아무 때나 멈춰보세요. 빛나는 칸의 멤버가 결과!\n"
               "누가 나왔는지 댓글로 인증 · 친구도 해보라고 태그 👥"
               f"{song_line}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #멈춰게임 #멈춰챌린지 #스크린샷챌린지{song_tags}"
               + (f"\n\n{attr}" if attr else ""))
    cov = _cover(out, [topic["q"][0], topic["q"][1]], "멈춰 게임",
                 photos=[m["photo_path"] for m in members[:3]], names=names[:3])
    return _post_reel(mp4, caption, "누가 나왔어요? 결과 댓글로! ✋",
                      topic_id, f"멈춰 게임 {date.isoformat()}", "eng_stopball", dry,
                      yt_title=f"멈춰 게임 — {q} #걸그룹 #shorts",
                      meta={"q": topic["q"], "members": names}, cover=cov)


def _adult_groups_with_photo(on_date):
    """그룹 단체사진 캐시가 있고, 로스터상 현 멤버 전원 생일 확인 + 만 18세 이상인 그룹."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from warm_group_photo_cache import load_group_cache, group_cached_photo
    ros = json.loads((ROOT / "data" / "group_rosters.json").read_text(encoding="utf-8"))["groups"]
    ok = []
    for g_kr in sorted(load_group_cache()):
        rec = next((r for k, r in ros.items() if g_kr == k or g_kr in r.get("aliases_of_group", [])), None)
        if not rec or not group_cached_photo(g_kr):
            continue
        bd = rec.get("birthdays") or {}
        mem = rec.get("members") or []
        if not mem or any(m not in bd for m in mem):
            continue
        def age(b):
            y, mo, dd = map(int, b.split("-"))
            return on_date.year - y - ((on_date.month, on_date.day) < (mo, dd))
        if all(age(bd[m]) >= 18 for m in mem):
            ok.append(g_kr)
    return ok


def run_ticketing(date, dry):
    """「멈춰서 티켓팅」 — STOP THE PITCH 레퍼런스. 공이 좌석 링 사다리를 한 번 빠르게 지나가고
    멈춘 프레임에 결과("VIP 1열 성공!")가 크게 뜬다. 무대 화면 = 성인 그룹 커먼즈 단체사진."""
    topic_id = f"eng_ticketing_{date.isoformat()}"
    if not dry and _already_posted(topic_id):
        print("✅ 오늘 티켓팅 게임 이미 게시 — skip")
        return 0
    from make_pixel_ticketing import make_pixel_ticketing_video
    from warm_group_photo_cache import group_cached_photo
    import post_ledger
    groups = _adult_groups_with_photo(date)
    if not groups:
        raise PhotoCoverageError("[ticketing] 성인 확인된 그룹 단체사진 없음")
    past = [e for e in post_ledger.load_ledger().get("entries", [])
            if (e.get("topic_id") or "").startswith("eng_ticketing_")]
    group = groups[len(past) % len(groups)]
    out = OUT / f"ticketing_{date.isoformat()}"
    # v3(2026-12-18): 픽셀 아트 + ms 타이밍 — 0ms 는 정확히 1프레임(간신히 가능한 난이도).
    # 장면은 코드로 그린 픽셀 그림이라 실사·AI 이미지 없음.
    # v4(2026-12-21): 실사판 — 손에 든 폰(AI 배경, 인물 식별 없음) 화면에 티켓팅 앱 UI 합성.
    # 배경 파일이 없으면 픽셀판으로 폴백.
    from make_real_ticketing import make_real_ticketing_video, BG as _REAL_BG
    if _REAL_BG.exists():
        mp4 = make_real_ticketing_video(group, out / "ticketing.mp4", bgm_path=_bgm(date),
                                        seed=int(date.strftime("%Y%m%d")))
        credit = "배경: AI 생성(인물 식별 없음) · 앱 화면: 자체 제작"
    else:
        mp4 = make_pixel_ticketing_video(group, out / "ticketing.mp4", bgm_path=_bgm(date),
                                         seed=int(date.strftime("%Y%m%d")))
        credit = "픽셀 아트: 자체 제작"
    song_line = ""
    try:
        from song_tags import _load, _tag
        sg = (_load().get("groups") or {}).get(group) or {}
        if sg.get("title"):
            song_line = f"\n🎧 {group} 최신곡 '{sg['title']}' 들으면서 재도전!"
    except Exception:
        pass
    caption = (f"🎫 20:00:00 정각, {group} 가상 티켓팅 게임 — 딱! 멈춰봐\n(실제 공연·예매 일정이 아닌 타이밍 게임이에요)\n"
               "정확히 0ms에 멈추면 VIP 1열. 8번의 기회, 갈수록 빨라지고 0ms 는 딱 한 프레임뿐!\n"
               "내 기록(-33ms · 0ms · +33ms?) 댓글로 남기기 · 티켓팅 메이트 태그 👥"
               f"{song_line}\n\n"
               f"{_follow_loop(date)}\n\n{HASHTAGS} #티켓팅 #멈춰챌린지 #{group} #{group}콘서트"
               f"\n\n{credit}")
    cov = _cover(out, ["20:00:00 정각에 딱! 멈춰봐", f"{group} 티켓팅 0ms 도전"], "멈춰 게임",
                 bg=out / "ticketing.jpg")
    return _post_reel(mp4, caption, "몇 ms 나왔어요? 기록 댓글로! 🎫",
                      topic_id, f"멈춰서 티켓팅 {group}", "eng_ticketing", dry,
                      yt_title=f"20:00:00 정각에 딱! 멈춰봐 — {group} 티켓팅 0ms 도전 #shorts",
                      meta={"group": group}, cover=cov)


# ───────────────────────────────────────── 블록 아이돌 타이밍 5부작(복셀 3D) ──
VOXEL_GAMES = {  # key: (커버 한 줄, 캡션 첫 줄, 전용 태그) — 영상은 tools/voxel 로 미리 렌더해 커밋
    "hat": ("산타 모자가 머리에 닿는 순간", "🎅 산타 모자가 머리에 닿는 순간, 딱! 멈춰봐", "#크리스마스 #산타"),
    "mic": ("날아온 마이크를 잡는 순간", "🎤 날아온 마이크를 잡는 순간, 딱! 멈춰봐", "#마이크 #무대"),
    "five": ("둘의 하이파이브가 닿는 순간", "🙌 둘의 하이파이브가 닿는 순간, 딱! 멈춰봐", "#하이파이브 #친구태그"),
    "star": ("점프해서 별을 콩! 닿는 순간", "⭐ 점프해서 별을 콩! 닿는 순간, 딱! 멈춰봐", "#점프 #별"),
    "heart": ("하트 반쪽이 합쳐지는 순간", "💗 하트 반쪽이 합쳐지는 순간, 딱! 멈춰봐", "#하트 #하트챌린지"),
}


def run_voxel(date, dry):
    """미게시분 중 다음 1편을 게시 (topic_id=eng_voxel_<key> 멱등). 창작 캐릭터라 실존 인물 없음."""
    key = next((k for k in VOXEL_GAMES if not _already_posted(f"eng_voxel_{k}")), None)
    if key is None:
        print("✅ 블록 아이돌 5부작 모두 게시됨 — skip")
        return 0
    name, head, tags = VOXEL_GAMES[key]
    no = list(VOXEL_GAMES).index(key) + 1
    base = ROOT / "assets" / "voxel"
    caption = (f"{head}\n"
               "기회는 8번, 0ms 는 딱 한 프레임뿐!\n\n"
               "0ms 센터 확정 · ±33ms 데뷔조 · ±133ms 연습생\n"
               "💬 내 기록 댓글로 남기고 👥 친구랑 대결하기\n\n"
               f"블록 아이돌 타이밍 게임 {no}/{len(VOXEL_GAMES)}편\n\n"
               f"#타이밍게임 #멈춰챌린지 #멈춰봐 #반응속도테스트 #복셀아트 #픽셀아트 #아이돌 {tags}")
    return _post_reel(base / f"{key}.mp4", caption, "몇 ms 나왔어요? 기록 댓글로! ⏱️",
                      f"eng_voxel_{key}", f"블록 아이돌 타이밍 — {name}", "eng_voxel", dry,
                      yt_title=f"{name} 딱! 멈춰봐 #타이밍게임 #shorts",
                      meta={"game": key}, cover=base / f"{key}.jpg")


# ─────────────────────────────── 크리스마스 솔로탈출 타이밍 게임(클레이 3D) ──
CLAY_SKILL = ("멈춘 화면에 솔로탈출 확률이 떠요. 100%는 딱 0.03초!\n\n"
              "💬 몇 % 나왔는지 댓글로 · 👥 솔로 친구한테 보내서 같이 확인하기")
CLAY_DRAW = ("영상을 아무 데서나 멈추면 결과가 나와요. 첫 번째 결과만 인정!\n\n"
             "💬 뭐 나왔는지 댓글로 · 👥 솔로 친구한테 보내서 같이 뽑기")
CLAY_GAMES = {  # key: (제목, 캡션 첫 줄, 본문)
    "heart": ("두 하트가 만날 때 멈춰봐", "💕 크리스마스 1일 애인 구합니다. 진지합니다.\n두 하트가 딱 만날 때 멈추면 생긴대요", CLAY_SKILL),
    "type": ("멈추면 나오는 크리스마스 내 애인", "🎁 크리스마스에 생길 내 애인은 어떤 스타일?", CLAY_DRAW),
    "arrow": ("큐피드 화살이 꽂히는 순간", "💘 큐피드 화살이 하트에 꽂히는 순간 멈춰봐", CLAY_SKILL),
    "hands": ("두 사람 손끝이 스치는 순간", "🧤 눈 오는 날, 손끝이 스치는 순간 멈춰봐", CLAY_SKILL),
    "thread": ("인연의 빨간 실이 이어지는 순간", "🎀 인연의 빨간 실이 이어지는 순간 멈춰봐", CLAY_SKILL),
    "star": ("별이 트리 꼭대기에 꽂히는 순간", "⭐ 크리스마스이브! 별이 트리에 꽂히는 순간 멈추면 소원 성취", CLAY_SKILL),
    "when": ("멈추면 나오는 내 솔로 탈출 날짜", "📅 나 솔로 언제 탈출해? 멈추면 날짜가 나와요", CLAY_DRAW),
    "bubble": ("내 고백 톡이 도착하는 순간", "💌 내 고백 톡이 도착하는 순간 멈춰봐 (읽씹 주의)", CLAY_SKILL),
    "mug": ("핫초코 두 잔이 짠 하는 순간", "☕ 핫초코 두 잔이 짠! 하는 순간 멈춰봐", CLAY_SKILL),
    "snowman": ("눈사람 머리가 얹히는 순간", "⛄ 눈사람 머리가 쏙 얹히는 순간 멈춰봐", CLAY_SKILL),
    # 후속편(2026-12-23) — '친구에게 보내는 것 자체가 놀이'가 되는 소재. 4번째 값 = 해시태그
    "cookie": ("친구랑 나, 쿠키 반쪽이 맞는 순간", "🍪 이거 친구한테 보내고 같이 멈춰봐. 우리 케미 몇 %?",
               "각자 한 번씩만! 더 낮게 나온 사람이 쿠키 사기 🍪\n\n💬 둘 다 몇 % 나왔는지 댓글로", "#크리스마스 #친구태그 #찐친 #케미테스트"),
    "friend": ("멈추면 나오는 이거 보낸 친구의 정체", "📩 나한테 이 영상 보낸 사람의 정체는?",
               "멈추면 결과가 나와요. 첫 번째 결과만 인정!\n\n👥 친구한테 보내고 뭐 나왔는지 캡처로 답장받기", "#크리스마스 #찐친 #친구테스트 #친구태그"),
    "coin": ("복주머니에 동전이 쏙 들어가는 순간", "🧧 2027년 내 재물운은 몇 %? 동전이 쏙! 들어갈 때 멈춰봐",
             "100%는 딱 0.03초!\n\n💬 몇 % 나왔는지 댓글로 · 👥 새해 복 보내고 싶은 사람한테 공유하기", "#2027 #새해운세 #재물운 #새해복많이받으세요"),
    "bell": ("제야의 종이 울리는 순간", "🔔 올해의 마지막 날! 소원 빌고 제야의 종이 울리는 순간 멈춰봐",
             "100%는 딱 0.03초!\n\n💬 새해 소원이랑 몇 % 나왔는지 댓글로 · 👥 같이 새해 맞을 친구한테 보내기", "#제야의종 #새해소원 #2027 #새해복많이받으세요"),
}


def run_clay(date, dry):
    """CLAY_KEY 1편 게시(clay_scheduler.py 가 시각 관리). 창작 캐릭터 — 실존 인물 없음."""
    key = os.environ.get("CLAY_KEY", "")
    if key not in CLAY_GAMES:
        print(f"❌ CLAY_KEY 필요: {', '.join(CLAY_GAMES)}")
        return 1
    if not dry and _already_posted(f"eng_clay_{key}"):
        print(f"✅ {key} 이미 게시 — skip")
        return 0
    title, head, body, *extra = CLAY_GAMES[key]
    tags = extra[0] if extra else "#크리스마스 #솔로탈출 #솔크 #크리스마스이브"
    base = ROOT / "assets" / "clay"
    caption = (f"{head}\n\n{body}\n\n※ 재미로 보는 게임이에요\n\n"
               f"{tags} #멈춰챌린지 #타이밍게임 #pausechallenge")
    return _post_reel(base / f"{key}.mp4", caption, "첫 판에 뭐 나왔어요? 솔직하게 댓글로 👇",
                      f"eng_clay_{key}", f"클레이 타이밍 게임 — {title}", "eng_clay", dry,
                      yt_title=f"{title}, 멈춰봐! #멈춰챌린지 #shorts", meta={"game": key}, cover=base / f"{key}.jpg")


# ─────────────────────────────────────────── 2027 생일별 운세 랭킹(캐러셀) ──
def run_birthday_rank(date, dry):
    """레퍼런스 '2027 생일별 운세 랭킹'(공유 2.6만·저장 2,238) — 자체 수비학 공식 순위 +
    걸그룹(성인) 멤버 생일 표시. 연 1회성(topic_id 연도 멱등)."""
    topic_id = "eng_birthday_rank_2027"
    if not dry and _already_posted(topic_id):
        print("✅ 2027 생일 운세 랭킹 이미 게시 — skip")
        return 0
    from make_birthday_rank import make_slides, ranking
    out = OUT / "birthday_rank_2027"
    slides = make_slides(out, 2027, date)
    top = ranking(2027)[:3]
    top_txt = " · ".join(f"{r}위 {m}월 {d}일" for r, m, d in top)
    caption = ("🔮 2027 생일별 운세 랭킹 — 내 생일은 몇 위? 최애 생일도 찾아봐!\n"
               f"{top_txt}\n"
               "365일 전체 순위는 옆으로 넘겨서 확인 · 핑크 점 = 걸그룹 멤버 생일\n\n"
               "💬 내 생일 순위 댓글로 남기기 · 👥 친구 생일도 태그해서 확인시켜주기\n"
               "📌 저장해두고 새해에 다시 보기\n\n"
               "※ 수비학 개인년 수로 계산한 자체 순위예요(동수는 임의 순). 근거 없는 재미용이니 가볍게 즐겨주세요.\n\n"
               f"{HASHTAGS} #2027운세 #생일운세 #신년운세 #생일랭킹 #최애생일")
    return _post_carousel(slides, caption, "내 생일은 몇 위였어요? 최애 생일 순위도 댓글로! 🔮",
                          topic_id, "2027 생일별 운세 랭킹", "eng_birthday_rank", dry)


# ──────────────────────────────────────────────────────────── main ──
FORMATS = {
    "balance": run_balance, "pause": run_pause, "unit": run_unit,
    "chemi": run_chemi, "chemi_result": run_chemi_result, "brandrep": run_brandrep,
    "quiz": run_quiz, "calendar": run_calendar, "rookie": run_rookie,
    "emoji_quiz": run_emoji_quiz, "friday": run_friday, "bingo": run_bingo,
    "pick3": run_pick3, "vs": run_vs, "stopball": run_stopball, "ticketing": run_ticketing, "birthday_rank": run_birthday_rank, "voxel": run_voxel, "clay": run_clay,
}
# 2026-09 편성 축소 — 조회수 붕괴(계정 전체 20~30 조회) 대응.
# 인사이트 누적(8/22~9/2): pause 27·7·22·0 조회, unit/balance/chemi 캐러셀 좋아요 0~1,
# chemi_result 는 투표 0표로 매주 생략 → 5개 포맷이 매일 슬롯만 소모하며 계정 품질
# 신호(반응 0 게시물 누적)를 깎았다. 반응이 있던 quiz(1,225 조회)만 주 1회 유지.
# 나머지 포맷은 코드 유지(--format 으로 수동 호출 가능), 로테이션에서만 뺀다.
# 되돌리기: 아래 dict 에 요일 항목 추가.
# 2026-10 채널 재설정(만원 조합 올인): 정기 참여형은 금요일 퀴즈만. 빙고·캘린더·
# 신인랭킹·브랜드평판은 코드 유지(--format 수동) 하되 자동 편성에서 제외.
ROTATION = {0: "ticketing", 1: "pick3", 2: "vs", 3: "pick3", 4: "friday", 5: "vs"}  # 월 픽셀 티켓팅(멈춰 게임) / 화·목 딱 한 명 / 수·토 VS / 금 퀴즈
MONTHLY_FORMATS_ENABLED = False
_ROTATION_LEGACY = {0: "unit", 1: "balance", 2: "pause", 3: "chemi",
                    5: "pause", 6: "chemi_result"}  # 참고용 (미사용)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=sorted(FORMATS), default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    from ops_schedule import guard as _ops_guard
    if not args.dry_run and _ops_guard("engagement"):
        return 0
    date = _today()
    fmt = args.format or ROTATION.get(date.weekday())
    wd = ['월', '화', '수', '목', '금', '토', '일'][date.weekday()]
    if fmt is None:
        print(f"📅 {date} ({wd}) → 정기 포맷 없음 (편성 축소) — 월간 추가 게시만 확인")
        rc = 0
    else:
        print(f"📅 {date} ({wd}) → 포맷: {fmt}")
    try:
        if fmt is not None:
            rc = FORMATS[fmt](date, args.dry_run)
    except PhotoCoverageError as e:
        # 실사가 하나라도 빠지면 폴백 카드로 나가지 않게 게시를 중단하고 실패로 끝낸다.
        # 워크플로우가 실패를 감지해 GitHub 이슈로 알린다.
        print(f"\n🛑 실사 미확보로 게시 중단\n   {e}")
        print("   조치: python scripts/warm_photo_cache.py 로 캐시를 채운 뒤 재실행하세요.")
        return 1

    # 월간 포맷은 "특정 날짜"가 아니라 "그 달의 게시 창(window) 안에서 아직 안 나간
    # 경우"에 시도한다. 토큰 만료·cron 유실로 1일/2일/15일 실행이 깨지면 그 달
    # 게시가 통째로 빠지던 문제(2026-10: 토큰 만료로 10/1 캘린더 누락) 방지.
    # 각 포맷은 topic_id(데이터 period/updated)로 멱등이라 창 안에서 매일 돌아도
    # 한 번만 게시된다.
    if args.format is None and MONTHLY_FORMATS_ENABLED:
        for label, lo, hi, fn in (("컴백 캘린더", 1, 10, run_calendar),
                                  ("신인 걸그룹 랭킹", 2, 12, run_rookie),
                                  ("브랜드평판 카운트다운", 15, 24, run_brandrep)):
            if not (lo <= date.day <= hi):
                continue
            print(f"\n📅 {date.day}일 — 월간 {label} 시도 (창 {lo}~{hi}일, 미게시분만)")
            try:
                rc = max(rc, fn(date, args.dry_run))
            except PhotoCoverageError as e:
                print(f"🛑 {label} 실사 미확보로 중단: {e}")
                rc = 1
            except Exception as e:
                print(f"⚠️ {label} 게시 실패(비치명): {e}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
