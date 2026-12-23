"""예약 게시 러너 — data/clay_schedule.json 의 시각(KST)에 맞춰 1편씩 게시.

GitHub cron 은 2~7시간 늦어 못 믿으므로, 잡 안에서 기다리다가 시간 예산(약 5시간)이 끝나면
워크플로를 스스로 다시 띄우고(exit 10) 이어서 기다린다. 게시 여부는 ledger 로 판단해 재실행에 안전하다.
"""
import json, os, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
KST = timezone(timedelta(hours=9))
BUDGET = float(os.environ.get("BUDGET_SEC", 5 * 3600))
MAX_IDLE = 20 * 3600
MIN_GAP = timedelta(minutes=45)   # 늦게 시작해도 몰아서 올리지 않는다
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")


def git(*a):
    subprocess.run(["git", *a], cwd=ROOT, check=True)


def next_slot(now=None):
    """(게시할 시각, key) 또는 None."""
    now = now or datetime.now(KST)
    slots = json.loads((ROOT / "data" / "clay_schedule.json").read_text(encoding="utf-8"))["slots"]
    ent = [e for e in json.loads((ROOT / "post_ledger.json").read_text(encoding="utf-8"))["entries"]
           if (e.get("topic_id") or "").startswith("eng_clay_")]
    done = {e["topic_id"][9:] for e in ent}
    todo = sorted((s for s in slots if s["key"] not in done), key=lambda s: s["at"])
    if not todo:
        return None
    at = datetime.fromisoformat(todo[0]["at"]).replace(tzinfo=KST)
    if ent:
        at = max(at, max(datetime.fromisoformat(e["posted_at"]) for e in ent) + MIN_GAP)
    return max(at, now), todo[0]["key"]


def main() -> int:
    end = time.monotonic() + BUDGET
    while True:
        git("pull", "--rebase", "--autostash", "origin", BRANCH)
        nx = next_slot()
        if nx is None:
            print("✅ 예약분 모두 게시 완료")
            return 0
        at, key = nx
        wait = (at - datetime.now(KST)).total_seconds()
        left = end - time.monotonic()
        print(f"⏱ 다음: {key} @ {at:%m-%d %H:%M} KST ({max(0, wait) / 60:.0f}분 뒤)", flush=True)
        if wait > MAX_IDLE:       # 며칠 뒤 슬롯을 기다리며 러너를 붙잡지 않는다 — 매일 새벽 cron 이 이어받음
            print("💤 다음 슬롯이 멀어 종료 (매일 cron 이 다시 확인)")
            return 0
        if wait > left:
            time.sleep(max(0, left))
            print("🔁 시간 예산 종료 — 다음 실행으로 이어감")
            return 10
        if wait > 60:             # 기다리는 동안 일정이 바뀔 수 있으니 10분마다 다시 읽는다
            time.sleep(min(wait, 600))
            continue
        time.sleep(max(0, wait))
        subprocess.run([sys.executable, "scripts/engagement_daily.py", "--format", "clay"], cwd=ROOT, check=True,
                       env={**os.environ, "CLAY_KEY": key})
        git("add", "post_ledger.json")
        git("commit", "-m", f"engagement: 크리스마스 솔로탈출 게임 {key} [skip ci]")
        git("pull", "--rebase", "--autostash", "origin", BRANCH)
        git("push", "origin", f"HEAD:{BRANCH}")


if __name__ == "__main__":
    sys.exit(main())
