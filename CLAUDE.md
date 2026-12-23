# CLAUDE.md

이 파일은 Claude Code가 이 저장소에서 작업할 때 참고하는 프로젝트 컨텍스트입니다.

## 프로젝트 개요

**「만원으로 걸그룹 조합하기」 게임 채널** (2026-10-22 재설정). 전 기간 조회 342K 중 98.6%(337K)·공유 1,578 이 '만원 조합' 매트릭스 한 시리즈에서 나왔고 뉴스 캐러셀은 103건 조회 0 — 채널 이름·바이오·편성을 이 포맷에 올인한다. 아이덴티티 단일 소스는 `data/channel.json`(핸들·표시명·바이오) + `src/brand.py` — 카드 푸터·캡션 브랜드 라인·YT 설명이 이걸 읽는다(핸들 변경 시 여기만 수정). 편성: 매트릭스 일·월·수·금 18:00(13토픽 풀, 14일 쿨다운, 재게시 없음) + 금 12:00 퀴즈(상식 등급전↔이모지 격주). **중단**: 뉴스 캐러셀(daily.yml schedule 주석), 빙고·컴백 캘린더·신인 랭킹·브랜드평판 자동 편성(`MONTHLY_FORMATS_ENABLED=False`, `--format` 수동 호출은 가능).

2026-10-29 추가: **화·목 12:00 「딱 한 명」 3지선다** (`run_pick3`, `data/pick3_scenarios.json`) — @soominiverse 의 'OO에 딱 한 명을 데려갈 수 있다면? A/B/C' 포맷 카피. 상황/능력 질문만(연애·외모·친척사칭 프레임 금지), 만 18세 이상 + 커먼즈 검증 실사, 3명 다른 그룹, 최근 출제 질문·멤버 회피.

2026-10-31 추가: 「딱 한 명」 **장면판** — ISO 짝수 주는 AI 장면 일러스트(Cloudinary `manwon/pick3_scenes/<scene>`, 인물·얼굴 없음, 무료 플랜 생성 쿼터 사용) + A/B/C 이름 카드, 홀수 주는 커먼즈 실사판(`_pick3_style`, `PICK3_STYLE` 로 강제). 장면판은 실사 없이 검증 로스터의 성인 걸그룹 멤버 전체를 출제. 실존 인물 AI 이미지는 금지. Gemini API 는 필요할 때만(장면 추가는 Cloudinary 우선).

2026-12-04 추가: **토 12:00 시즌 VS 1:1 대결** (`run_vs`, `data/vs_scenarios.json`, 크리스마스 시즌 12/1~12/31 — 기간 밖이면 자동 skip). 레퍼런스(brakiioo '카리나 잡기')의 1 vs 2 구도·시즌 테마·시리즈 번호만 차용. **실존 아이돌 AI 합성·노출 의상·외모 맞대결은 금지** — 인물은 커먼즈 실사 성인만, 배경만 AI(Cloudinary `manwon/vs_bg/*`).

2026-12-05 확장: **VS 상시 포맷화 — 수·토 12:00** (첫 편 반응 좋아 고정). `vs_scenarios.json` 이 `seasons[]`(크리스마스 12월 → 새해 1월 → 겨울방학 2월 → 봄 3~4월) + `evergreen`(시즌 없을 때 「걸그룹 VS」) 구조 — 날짜로 시즌 자동 선택, 번호는 시즌별 01부터, 시즌 안 질문은 재사용 없이 소진. 새 시즌 = 항목 추가 + Cloudinary 배경 2장(economy 모델, 인물 없음). **영상은 줌·팬 없는 정지 화면**(`make_motion_video(motion="static")` — VS·딱 한 명, 운영자 "어지러워 보임" 피드백) 대신 카드 자체를 화려하게: 방사형 광선·후광·보케, 꼬리 리본 배너 + 금박 그라데이션 글씨, 핑크/블루 네온 글로우 + 금 이중 프레임 + 모서리 다이아 + 번호 메달, 금색 폭발 VS 배지, 그라데이션 알약 CTA. 사진 자체엔 필터·변형 금지(장식은 프레임·텍스트·배경만). 매트릭스는 kenburns 유지.

2026-12-06 갱신: **랭킹 = 걸그룹 개인 브랜드평판 2026년 11월(11.15 발표) TOP100**(6월판은 `girlgroup_brand_rep_top100_202606.json` 보존 — 월드컵 대진표는 이 보존본과 대조), 신인 12월판. `idol_photo_overrides`·`member_birthdays` 는 rank 키라 랭킹 갱신 때 재정렬(TOP100 밖은 101~). **실사 44명**(최신 2025~26 커먼즈로 24명 교체 + 15명 추가). 사진 교체 = overrides 의 file 만 바꿔 main push → `warm_photo_cache` 가 변경분만 재수집·커밋(저장소 캐시 우회) → 받은 사진은 반드시 육안 검수(선글라스·얼굴 가림·전신 무대샷·노출 의상은 되돌림).

2026-12-07 (@dailycheck.kr 벤치마크 — 팔로워 5,093 vs 우리 39): **① 그리드 통일 커버** — 모든 릴스에 `make_feed_cover` 커버(꽉 찬 실사/배경 + 하단 그라데이션 + 굵은 2줄 헤드라인 + 브랜드 태그 + 시리즈 칩 VS/딱 한 명/퀴즈/만원 조합, 글씨는 3:4 그리드 안전영역 y240~1680). 엔게이지먼트는 `_post_reel(cover=)`, 매트릭스는 `_feed_cover`(카드 블러 배경). **② 편성 재조정** — 최근 매트릭스 4~16 조회 vs VS 815·딱 한 명 130~386 → 매트릭스 일·목 18:00 주 2편으로 축소(publish_matrix.yml `0 3 * * 0,4`). 사람 실사가 나오는 포맷이 살아 있음.

2026-12-15 **추천곡 캡션·해시태그** (`src/song_tags.py` + `data/girlgroup_songs.json`): VS·딱 한 명 캡션에 "🎧 같이 들을 곡: 그룹/멤버 솔로 최신 타이틀"(멜론 TOP100 진입곡은 "차트 N위🔥") + #그룹 #멤버 #곡명 태그(짧은 영어 일반어 곡명 태그는 제외, 최대 8개). **실제 음원은 영상에 넣지 않음** — IG 저작권 매칭(음소거·삭제·경고), 비즈니스 계정 인기곡 라이선스 없음, Graph API 는 IG 음악 라이브러리 미지원. 곡 데이터는 월 1회 갱신(출처 확인값만, 저신뢰 제외).

2026-12-17 **월 12:00 「멈춰 게임」** (`run_stopball`, `src/make_stopball.py`, `data/stopball_topics.json`): 운영자 레퍼런스(공 던지는 영상을 멈춰 결과 뽑기). 3x3 성인 멤버 실사판(한 그룹 최대 2명, 모카 제외) 위를 금색 공이 0.24초 간격으로 튀어다니고 "빛나는 칸 = 결과". 카메라·사진 고정, 공·하이라이트만 이동(줌 없음). 9칸을 섞은 묶음으로 이어 붙여 칸별 등장 균등. 착지점은 칸 아래쪽(얼굴 가리지 않게). 주제는 상황형만(운동·여행 메이트 등, 연애 프레임 금지). 구 `run_pause`(0.15초 사진 깜빡임, 반응 0)를 대체. → **같은 날 v2 로 교체: 월 12:00 = 「멈춰서 티켓팅」** (`run_ticketing`, `make_ticketing_video`). 레퍼런스 STOP THE PITCH 의 핵심 — ① 실력 게임(공이 좌석 링 사다리 시야제한석→S석→R석→VIP 1열을 한 번 빠르게 통과, 위로 갈수록 링 작고 공 빠름, 6회 투구 점점 빨라짐, 약 8초 루프) ② 멈춘 프레임에 결과가 크게("축하해! VIP 1열 / 티켓팅 성공") ③ Pretendard Black 굵은 외곽선 글씨. 하단 무대 화면 = 그룹 커먼즈 단체사진, **로스터상 현 멤버 전원 생일 확인 + 만 18세 이상 그룹만**(`_adult_groups_with_photo`), 게시마다 그룹 순환. 3x3 멤버판 버전(`stopball`)은 수동 dispatch 로만.

2026-12-18 **티켓팅 v3 = 픽셀 아트 ms 타이밍** (`src/make_pixel_ticketing.py`, `run_ticketing` 이 사용). 운영자 피드백 "너무 느려, 간신히 할 수 있어야" + 레퍼런스 @pixelartkorea "붕어빵 딱! 멈춰봐"(29.4만): 시계가 19:59:59.xxx → 20:00:00.000 으로 흐르고 **모든 프레임에 기록(±ms)·판정(너무/조금 빨라·느려·완벽!)·좌석(광탈/시야제한석/S석/R석/VIP 1열)** 표기 → 캡처 = 기록 인증. 0ms 는 정확히 1프레임(30fps, 시도 시작을 정수 프레임에 정렬), 8회 시도 약 10.7초. 장면은 코드로 그린 저해상도(216x384→×5 NEAREST) 픽셀 공연장·응원봉 관객·팬 캐릭터·눈(실사·AI 이미지 없음), 텍스트는 고해상도 Pretendard Black. 링 버전(`make_ticketing_video`)은 투구 0.6→0.4초로 빠르게 해서 수동용으로 보존. **v3.1(같은 날, "너무 쉬워")**: 접근 구간 10→4프레임(0.13~0.33초)으로 점점 짧게 + 시간 흐름 |rel|^1.6 가속(-900→…→-98→0, 0 직전 프레임이 크게 튐) + 시도 사이 대기 4~16프레임 무작위(시작 타이밍 예측 불가). 0ms 는 여전히 1프레임, 영상 약 6초 루프. **v3.2(최종, "이건 너무 빨라 — 중간")**: 접근 16→10프레임(0.53→0.33초), 가속 지수 `ACCEL=1.3`(0 직전 약 -72→-34→0ms), 대기 6~16프레임 무작위, 영상 약 8초. 난이도 조절은 `ACCEL`·접근 프레임 수만 바꾸면 됨.

2026-12-21 (운영자 "반응 좀 있네 — 더 어렵고 더 멋지게, 실사면 더 좋고 / VS 프레임 촌스러워"):
- **티켓팅 v4 실사판** (`src/make_real_ticketing.py`, `run_ticketing` 기본, 배경 없으면 픽셀판 폴백): 손에 든 스마트폰 실사풍 AI 사진(얼굴·인물 식별 없음, 화면 검은 빈칸)의 화면 영역 `SCREEN=(207,178,845,1594)` 에 자체 제작 티켓팅 앱 UI 합성 — 시계·기록(±ms)·판정·좌석 판정·좌석 배치도(판정 구역 점등)·예매 버튼(0ms 프레임만 "예매 성공!" + 화면 초록 글로우). 난이도: 접근 13→7프레임(0.43→0.23초), `ACCEL=1.45`, 대기 5~15프레임 무작위, 약 7초.
- **Cloudinary 배경 저장소 동기화**: `data/cloud_assets.json` + `.github/workflows/sync_cloud_assets.yml` → `assets/cloud_bg/<id 의 / 를 _ 로>.jpg`. `_cloud_bg()` 는 저장소 사본 우선. 새 AI 배경은 생성 후 ids 에 추가·push → 동기화 → 육안 검수 후 사용.
- **VS 카드 v2** (`make_vs_card`, 구 디자인은 `make_vs_card_legacy`): 금테·다이아·리본·광선 제거. 사진 2장 사선 분할(분할선은 포인트 핑크 `VS_ACCENT`, 제목·CTA 구간에서 끊김), 본 사진은 원 비율 선명하게 + 같은 사진 블러·어둡게 깐 배경(과확대 금지), 위·아래 어둠 그라데이션, 흰 타이포 + 강조어만 핑크, 이름 크게/그룹 작게, 번호 01/02, 핑크 알약 CTA.
- **2027 생일별 운세 랭킹 캐러셀** (`src/make_birthday_rank.py`, `run_birthday_rank`, 1회성 `post_birthday_now.yml` 12/21 18:00): 레퍼런스(공유 2.6만·저장 2,238) 구조만 차용 — 순위는 자체 공식(수비학 개인년 수 PY_ORDER + 고정 해시 동수 처리), "재미용" 명시. 4장: 표지(TOP3) → 1~184위 → 185~365위 표(핑크 점 = 성인 걸그룹 멤버 생일) → 걸그룹 멤버 생일 TOP20(하위 순위로 특정인 언급 안 함). 1080x1350.

2026-12-22 **블록 아이돌 타이밍 5부작** (운영자 "조회수 나왔다, 비슷한 거 5개 바로 업로드, 더 귀엽게 블록 아이돌+무대"): 산타 모자·마이크 캐치·하이파이브·별 점프·하트 합체. `tools/voxel/`(three.js 복셀 장면 `scene.js` + `render.js` 프레임 렌더 + `mux.py` 효과음/BGM)로 **로컬에서 미리 렌더** → `assets/voxel/<key>.mp4·jpg` 커밋 → `run_voxel` 이 미게시분 1편씩 게시(topic_id `eng_voxel_<key>`), `post_voxel_now.yml` 이 1시간 간격 5편. ms 는 실제 프레임 시간(33ms/프레임), 0ms 는 1프레임. 캐릭터는 전부 창작 — 실존 아이돌·특정 게임의 이름/캐릭터/텍스처를 쓰지 않는다. 재렌더: tools/voxel 을 임시 폴더에 복사 후 `npm i three@0.160.0 galmuri` → `node render.js <key> <key>.mp4` → `mux.py`. 티켓팅 게임은 실제 공연으로 오인되지 않게 '가상 티켓팅 게임 · 실제 공연 아님' 표기 필수.

2026-12-23 **크리스마스 솔로탈출 타이밍 게임 10편** (운영자 레퍼런스 @eumme.lab '두 조각이 만날 때 멈춰 보세요' 공유 3,468): `tools/clay/`(three.js 클레이 3D, 창작 캐릭터 2명) → `assets/clay/<key>.mp4·jpg` → `run_clay`(`CLAY_KEY`). 벤치마크(상위작 1,510만~1,770만 뷰) 공통 문법: 맞출 **점선 윤곽을 첫 프레임부터** 노출, 6~7초 루프, 어디서 멈춰도 결과 표기. 기록은 ms 대신 "솔로탈출 확률 N%"+판정(읽씹 당함 등), 뽑기형 2편(내 애인 유형·탈출 날짜). 예약: `data/clay_schedule.json`(KST 시각) + `scripts/clay_scheduler.py` + `clay_schedule.yml`(cron 지연 회피용으로 5시간마다 스스로 재실행, 편당 최소 45분 간격). 연애 소재는 **창작 캐릭터 한정** — 실존 아이돌 연애 프레임 금지는 그대로.
- **볼륨 데이터**: 12/22 하루 6편 게시 → 블록 5부작 편당 조회 172~241 / 하루 2편이던 12/21 티켓팅은 1,920. 공유는 하트 합체편만 2건. 인사이트 즉시 수집은 `insights_now.yml`.
- **2026-12-23 오후 운영자 승인**: ① **만원 조합(매트릭스) 자동 게시 중단** — 11월 이후 25편 조회 중간값 11(최고 6,556), `publish_matrix.yml` schedule 주석(수동 가능). 인사이트 수집은 `insights_now.yml` cron 하루 2회로 이관. ② 후속편 4편 예약: 12/25 cookie(친구 케미)·friend(보낸 사람의 정체 뽑기), 12/27 coin(복주머니), 12/31 bell(제야의 종). `scene.js` 의 `lab/tier/c` 로 게임별 지표·판정·CTA 지정.
- **조회수 원칙(계정 데이터 + Mosseri)**: 대부분 도달 110~130명에서 멈춤 → 관건은 게시 편수가 아니라 **공유율(sends/reach)·시청 시간**. 새 소재는 '친구에게 보낼 이유'가 한 문장으로 설명돼야 한다. 반복 시청은 타이밍 게임 1.6~1.8회 vs 사진 카드 1.1회.

(구) 걸그룹 뉴스 파이프라인: 뉴스 핫토픽 수집 → Claude 안전 분류·카피 → PIL 9:16 카드 → FFmpeg mp4 → Cloudinary → Instagram Reels. 코드는 유지, 자동 실행만 꺼짐.

> **2026-09 편성 축소 (조회수 붕괴 대응)**: 하루 5~7건 게시 중 같은 매트릭스 영상이 쿨다운 폴백으로 재게시되며(4세대 3티어편 10일간 7회) 계정 전체가 20~30 조회로 강등. 조치 — ① 매트릭스 `_pick_with_cooldown` 재게시 폴백 제거(풀 전체 쿨다운이면 슬롯 스킵), 쿨다운 14일, 슬롯 월·수·금 18:00 1회(18시대 조회 2,000대 vs 09/13시 30~130) ② 참여형 로테이션은 금 quiz 만 유지(pause/unit/balance/chemi 반응 0 → 휴면) ③ 슬롯머신 토픽 화이트리스트 제외 ④ 해시태그 날짜 회전. 목표 볼륨: 하루 ≤2건 (뉴스 1 + 매트릭스/퀴즈). 복구 확인은 일요일 다이제스트 reach/조회 추이로.

> **2026-10 덕질 빙고 + 월간 창(window)**: 스카우트 W40 채택안 1 「덕질 체크리스트 빙고 5×5」 신설(`run_bingo`, 화요일, `data/bingo_seasons.json` 시즌 순차 소비 — 사진·실존 인물·사실검증 0, 저장 유도). 월간 포맷(캘린더/신인랭킹/브랜드평판)은 고정일이 아니라 창(1~10 / 2~12 / 15~24일) 안에서 미게시분만 시도 — 토큰 만료·cron 유실로 그 달 게시가 통째로 빠지던 문제 방지. ⚠ IG 토큰은 2026-09-25 만료 — 재발급 전까지 전 게시 실패(`state.json last_run_status=failed_token_invalid`).

> **2026-09 회복 모드 + cron 지연 보정**: 편성 축소 후에도 reach 985→135, 신규 게시 4~6 조회(계정 노출 제한). 원인 추가 발견 — GitHub schedule 이 예정보다 2~7시간 늦게 시작해 "18시 슬롯"이 23시대에 나감(예전 18시 게시는 04:00 UTC cron 이 5시간 밀린 결과). 조치 — ① `data/ops_schedule.json` `pause_until`(2026-09-14)까지 뉴스·매트릭스·참여형 전부 휴지(`src/ops_schedule.guard`, 수동 dispatch 는 `OPS_IGNORE_PAUSE=1`) ② cron 을 목표보다 5~6h 앞당기고 `scripts/wait_until.py` 로 목표 시각(매트릭스 09:00 UTC=18:00 KST, 참여형 03:00 UTC=12:00 KST)까지 잡 안에서 대기 ③ 릴스 컨테이너 ERROR 시 새 컨테이너로 1회 재시도(`post_reel`). 재개 후 목표: 1일 ≤1건.

> **2026-09 도메인 이전**: `dailyenterkr.com`(apex·www)은 운영자 결정으로 별도 프로젝트 **QuickIQ**(성격/인지 테스트 사이트, 이 저장소 밖)에 연결됨. `web/`(걸그룹 월드컵 웹)은 더 이상 이 도메인에서 서빙되지 않으며 GSC 의 404/발견됨 항목은 옛 월드컵 URL — QuickIQ 쪽 301 맵으로 처리(세션 산출물 quickiq_legacy_redirects.json). IG 캡션·워크플로우는 dailyenterkr.com 링크를 쓰지 않음(확인 2026-09-03). `web/` 를 다시 쓰려면 Vercel Domains 재연결 필요.

> **2026-09 신규 풀 (벤치마킹 기반)**: 내부 데이터상 역대 상위 조회는 전부 "만원 조합" 시리즈(올스타 85,780 · 티어편 13,000~18,500)라 매트릭스 v2 8종을 추가(소속사 SM/JYP/YG/HYBE · 3세대/2세대 레전드 · 신인 · 공식 포지션 드림팀, `topic_registry` + `CHANNEL_TOPICS`). 외부 벤치마크(YT 이모지→그룹 퀴즈 75만·42만 조회)로 `emoji_quiz` 포맷 신설 — 금요일 슬롯에서 상식 등급전과 ISO 주차 격주 교대(`run_friday`). 데이터: `data/emoji_group_quiz.json`. 로스터는 49그룹으로 확장(생년·공식 포지션 포함) + `scripts/check_topic_minors.py` 게이트(가격표 토픽에 만 18세 미만 금지, publish_matrix.yml 에 연결). 미구현 벤치마크 후보: 신인 데뷔 D+1 프로필 카드, 3단서 그룹 맞히기, 세대 테스트.

> **2026-07 전환**: 걸그룹 전문 채널. 비걸그룹 버티컬(운세·트로트·여행·직장 만원 시리즈 등) 자동 게시 중단 — publish_matrix 의 CHANNEL_TOPICS 화이트리스트(걸그룹 6토픽) + daily_fortune.yml 스케줄 주석 처리. 뉴스는 girlgroup 검색 피드 + summarize 스코프 skip(배우/드라마/예능/트로트/보이그룹 단독 소식 제외). 참여형(engagement)·월드컵은 원래 걸그룹 전용.

> **2026-05 전환**: 캐러셀 → Reels. IG 알고리즘이 캐러셀 도달을 거의 안 줘서 (insights.json 4번 스냅샷 21시간 추적, 8건 모두 like/comment 0) 카드 디자인을 9:16 으로 재설계하고 mp4 슬라이드쇼로 합쳐 Reels API 로 게시한다.

운영 계정: `@daily_enter_kr`
스케줄: 매일 한국시간 오전 8시 (UTC 23:00) + 0–30분 random jitter (봇 패턴 회피). 게시 윈도우 08:00-08:30 KST.

## 모듈 구조

| 파일 | 역할 |
|---|---|
| `main.py` | **daily_enter_kr (연예 뉴스)** 전체 파이프라인 오케스트레이션 + 중복 체크 + jitter + 토큰 health check |
| `main_money.py` | **daily_money_kr (절세/재테크 블로그)** 전체 파이프라인. RSS → 핵심요약 bullets → 카드 + CTA → Reels |
| `src/fetch_news.py` | Google News RSS (`entertainment` topic 기본). 20건 수집 |
| `src/fetch_blog.py` | Tistory RSS fetcher. 핵심 요약 블록(`<blockquote>...<b>핵심 요약</b>...<ul>`)에서 bullet 자동 추출 |
| `src/summarize.py` | Claude Haiku 4.5. **안전 분류 (post/respectful/skip) + 제목-only SEO 카피** |
| `src/make_card.py` | PIL 1080x1920 (9:16). **2가지 본문 스타일** — `make_card`(minimal 흰배경) / `make_manhwa_card`(만화: 하프톤+말풍선+의성어). 격일 회전. + 출처/썸네일/표지 카드 |
| `src/make_video.py` | FFmpeg 슬라이드쇼 빌더 (2-pass: 비디오 xfade → BGM mux). 표지 1.5s + 본문/출처 2.5s, 0.3s xfade. BGM: assets/bgm/ 에서 선택 |
| `assets/bgm/` | 자체 합성 ambient pad mp3 3종 (warm/calm/light). FFmpeg sine 합성이라 저작권 0% |
| `src/post_instagram.py` | Instagram Graph v22.0. **Reels + Stories** (mp4 업로드 → 트랜스코딩 대기 → publish). cover_url 지원. IGAA 토큰 + Cloudinary 비디오 호스팅 + health_check |
| `src/post_threads.py` | Threads cross-post (graph.threads.net). top-5 헤드라인 텍스트 게시. THREADS_USER_ID/ACCESS_TOKEN 미설정 시 silent skip |
| `src/tts.py` | TTS 프레임워크 (OpenAI / Google). 한글 카드 제목 → mp3. TTS_PROVIDER 미설정 시 off (BGM-only) |
| `src/notify.py` | Discord webhook helper. 게시 완료 / 다이제스트 생성 등 알림 |
| `src/state.py` | 중복 게시 방지 (14일 윈도우) + 실행 이력 + 토큰 만료 추적 + A/B variant 기록. `state.json` 읽고 씀 |
| `exchange_token.py` | IGAA 단기→장기 토큰 교환, refresh 폴백 자동, `.env` + state 자동 업데이트 |
| `fetch_insights.py` | 최근 게시물 like/comment + Reels 전용(plays/reach/saved/shares) 스냅샷 → `insights.json` (v2). A/B 분석 기반 |
| `weekly_digest.py` | 주간(7일) 인사이트 분석 → `docs/digests/YYYY-WNN.html` + Discord 알림. 일요일 cron 자동 실행 |
| `state.json` | 운영 state — 매 실행마다 워크플로우가 git에 commit 함 |
| `insights.json` | 게시물 인사이트 시계열 — 매 실행 끝에 워크플로우가 commit |
| `.github/workflows/daily.yml` | 매일 실행 + state/insights commit-back + Discord 알림(선택) |
| `.github/workflows/refresh_token.yml` | 수동 트리거 — IGAA 장기 토큰 refresh (60일 만료 임박 시) |
| `web/scripts/check-canonical.mjs` | GSC 재발 방지 게이트 — 사이트맵 라우트별 자기참조 canonical 강제 + redirect 페이지 사이트맵 제외 확인 + 전역 canonical 재도입 차단. `web/vercel.json` buildCommand + `.github/workflows/web_seo_check.yml` 양쪽에서 실행 (`web/DEPLOY.md` 6절) |

생성된 이미지는 `output/YYYYMMDD/` 폴더에 저장 (gitignore).

## 환경변수 (`.env` 또는 GitHub Secrets)

| 변수 | 필수 | 용도 |
|---|---|---|
| `ANTHROPIC_API_KEY` | ✓ | Claude API. 없으면 안전 분류 불가 → 게시 차단 |
| `INSTAGRAM_USER_ID` | 업로드 시 | 17841...로 시작하는 16-17자리 |
| `INSTAGRAM_ACCESS_TOKEN` | 업로드 시 | IGAA... 60일 장기 토큰 |
| `INSTAGRAM_APP_SECRET` | 토큰 갱신 시 | `exchange_token.py`가 사용 |
| `CLOUDINARY_CLOUD_NAME` | 업로드 시 | dwiq...같은 호스트 식별자 |
| `CLOUDINARY_UPLOAD_PRESET` | 업로드 시 | Unsigned upload preset 이름 |
| `DISCORD_WEBHOOK_URL` | 선택 | 워크플로우 실패 시 Discord 알림 (없으면 GH 이메일 폴백) |
| `CHANNEL` | 선택 | 채널 ID (예: `daily_enter_kr`). 미설정 시 기본값 사용 |

API 키 누락 시 안전 분류 없이 게시하는 것을 차단 (안전 우선). 카드 이미지는 생성하지만 인스타 업로드는 스킵됨.

## 안전 정책 (요약 프롬프트)

`src/summarize.py`의 `SUMMARY_PROMPT`가 다음을 보장:

**자동 skip 사유** — 게시하지 않음:
- 자살/극단적 선택/유서/투신 (인용·암시 포함)
- 폭력/성범죄/학대 피해자 신원 추측 가능
- 만 18세 미만 외모/사생활/연애
- 동의 없는 연인 추측, 신체/성형 비교, 의학적 진단명 가십화
- 정치 정쟁
- 사실 확인 안 된 자극적 단독

**respectful 톤 전환** — 부고/투병/공식 사회적 메시지 등.

**클릭베이트 어휘 금지** — "충격", "발칵", "경악", "오열", "폭로", "이럴 수가", "결국", "도대체".

**저작권 변형 강제** — 본문은 원기사 문장 그대로 X, 110자 이내, 출처 자동 표기.

이 정책은 평판/저작권/IG ToS 모두에 직결됨. 카피 톤을 강하게 만들고 싶더라도 이 가드레일은 유지할 것.

## 운영 안전장치

| 메커니즘 | 위치 | 동작 |
|---|---|---|
| 중복 게시 차단 | `state.py.filter_duplicates` | 14일 안 동일 제목 해시 skip |
| 최소 카드 수 | `main.MIN_CARDS=3` | 3개 미만이면 게시 스킵 (1-2장 카루셀 방지) |
| 업로드 재시도 | `main.upload_with_retry` | Cloudinary 업로드 최대 3회 + 지수 백오프 |
| 토큰 health check | `post_instagram.health_check` | 게시 직전 토큰 유효성 확인, 무효 시 가이드 메시지와 함께 종료 |
| Cron jitter | `main.apply_cron_jitter` | CI cron 만 0-30분 랜덤 지연 (봇 패턴 회피). manual dispatch 는 스킵. 워크플로우 `timeout-minutes` 50분(=30 jitter + 20 파이프라인 여유) |
| state commit-back | `daily.yml` 워크플로우 | 매 실행 후 `state.json` 자동 commit (감사 추적) |

## 로컬 실행 (Windows / PowerShell)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env  # 값 채우기
$env:PYTHONIOENCODING="utf-8"
python main.py
```

한글 폰트는 시스템에서 자동 탐색 (Windows: malgunbd.ttf, macOS: AppleSDGothicNeo, Linux: NanumGothicBold/NotoSansCJK).

## 토큰 갱신 (50일째쯤)

```powershell
python exchange_token.py --refresh
# 출력된 새 토큰으로 GitHub Secrets의 INSTAGRAM_ACCESS_TOKEN 업데이트
```

## 자주 나오는 작업 패턴

### 카드 디자인 수정
- **본문 스타일 2종**: `make_card`(minimal 흰배경) / `make_manhwa_card`(만화 — 하프톤 + 액션라인 + 말풍선 + 회전된 빨강 의성어). `main._card_style_for_date` 가 격일 회전.
- minimal 색상/배경: `BG_COLOR` / `TEXT_COLOR` / `SUBTLE_COLOR`
- manhwa 색상/의성어: `MANHWA_BG` / `MANHWA_INK` / `MANHWA_ACCENT` / `MANHWA_BUBBLE` / `ONOMATOPOEIA` 리스트
- 캔버스: `CARD_SIZE = (1080, 1920)` 9:16 Reels 표준
- 본문 카드 폰트 사이즈 범위: `_fit_title()`의 `size_max`(기본 140) / `size_min`(44). 1줄 우선, 안 들어가면 2줄 wrap (트렁케이트 안 함)
- manhwa 폰트 범위: `_fit_title` size_max=130 / size_min=52 (말풍선 안 텍스트라 살짝 작게)
- 표지(아웃트로) 폰트 사이즈: `make_cover_card()` 내부의 `f_big` / `f_mid` / `f_date`
- 출처 카드 폰트 사이즈: `make_sources_card()` 내부의 `f_label` / `f_item`
- 좌우 여백: `SIDE_MARGIN`
- 슬라이드 순서: 본문 N장 → 출처(`90_sources.jpg`) → 표지(`99_outro.jpg`). 변경은 `main.py`의 image_paths 순서 조정

### Reels 영상 수정
- 카드 노출 초: `src/make_video.py`의 `SECONDS_PER_CARD` (기본 2.5초)
- 카드 사이 페이드: `CROSSFADE_SEC` (기본 0.3초; 0 이면 컷)
- 해상도/fps: `TARGET_W`/`TARGET_H`/`FPS`
- BGM 볼륨: `BGM_VOLUME` (기본 0.35)
- 슬라이드 순서: 본문 N장 → 출처. (표지는 사용자 결정으로 제거 — `make_cover_card` 함수는 향후 재도입 대비 유지)
- 총 길이 ≈ (N+1) × SECONDS_PER_CARD − N × crossfade. N=8 + 출처(=9) → 약 20초

### BGM
- `assets/bgm/*.mp3` 에서 매 실행마다 랜덤 선택 (main.py)
- 새 트랙 추가: 같은 폴더에 mp3 드롭하면 됨. assets/bgm/README.md 의 합성 명령 참고
- 모두 자체 합성이라 저작권 0%. 외부 음원 라이선스 트랙 추가도 OK

### 폰트 변경
- 1순위 `Pretendard` (Bold/SemiBold/Medium/Regular 4 weight) — 워크플로우가 GitHub release zip 에서 자동 설치
- 폴백 `NotoSansCJK-Bold/Regular`. 폴백 시 weight 위계가 무너져 살짝 단조로워짐
- 함수별 weight 매핑:
  - `make_card` 제목: SemiBold (Bold 보다 영상에서 덜 딱딱)
  - `make_cover_card`: '오늘의'=Medium / '{label}','TOP N'=Bold / 날짜=Regular
  - `make_sources_card`: '출처'=SemiBold / 항목=Medium
- 폰트 추가는 `_find_pretendard()` + `_resolve_font(weight=...)` 호출부만 수정

### 토픽 변경
- `fetch_news.py`의 `TOPIC_URLS`에 다른 토픽 추가 또는
- `main.py`의 `fetch_google_news_korea(topic=...)` 호출 인자 변경

### 게시 시간 변경
`.github/workflows/daily.yml`의 cron — UTC 기준이므로 KST - 9시간.

## 주의사항 (작업 시 지킬 것)

- **안전 프롬프트 수정 시**: skip 목록 약화 금지. 추가만 허용
- **클릭베이트 어휘 추가 금지**: IG 정책 위반 위험. 인용/따옴표 강조도 자제
- **제목 길이**: 카드엔 본문이 없고 제목만 한 줄로 노출. summarize 프롬프트의 14-22자 가이드 준수 — 너무 길면 폰트 자동 축소 후에도 안 들어가면 끝이 '…'로 잘림
- **모델 ID**: `claude-haiku-4-5-20251001` 사용. 변경 시 비용/품질 영향 평가
- **Reels API 제약**: 길이 3-90초, 9:16 권장(1080x1920), 24시간 100건 한도, 비디오 트랜스코딩 30-300초
- **Cloudinary preset**: Resource type='Auto' 또는 'Video' 여야 mp4 업로드 가능 (Image 전용이면 400)
- **토큰 60일 만료**: 만료 전 갱신. 자동 갱신은 GitHub Actions에서 PAT 필요 (현재 미적용)

## 테스트 명령

```powershell
python src/fetch_news.py     # 뉴스 수집 (API 키 불필요)
python src/summarize.py      # 안전 분류 + 요약 5건 (ANTHROPIC_API_KEY 필요)
python src/make_card.py      # 9:16 본문 5장 + 출처 + 아웃트로 샘플 (한글 폰트만 있으면 됨)
python src/make_video.py     # 위 샘플 카드들 → reel.mp4 빌드 (ffmpeg 필요)
python fetch_insights.py     # 최근 게시 인사이트 (IG 토큰 필요)
python main.py               # 전체 파이프라인 (CHANNEL 환경변수로 채널 선택)

# 다른 채널 테스트:
$env:CHANNEL="daily_sports_kr"; python main.py
$env:CHANNEL="daily_economy_kr"; python main.py
```

## 시크릿 관리

`python sync_secrets.py` 한 번으로 `.env`의 모든 값을 GitHub Secrets에 동기화. gh CLI 필요.

```powershell
python sync_secrets.py                  # .env에 있는 모든 알려진 시크릿 동기화
python sync_secrets.py UNSPLASH_ACCESS_KEY  # 특정 키만
python sync_secrets.py --dry-run        # 무엇이 바뀔지만 미리보기
```

값은 화면에 마스킹 표시. stdin으로 gh에 전달해 커맨드라인 노출 없음.

## 배경 이미지 시스템 (현재 미사용)

카드 디자인이 미니멀(흰 배경)로 전환되며 외부 이미지가 더 이상 합성되지 않음. 다만 `src/image_provider.py` 와 summarize 프롬프트의 `visual_concept` 필드는 보존(나중에 다른 디자인 변형이 필요해질 때 즉시 활용 가능).

- 현재 `main.py` 는 `image_provider` 를 import 하지 않음 → 호출 0건 → Unsplash 쿼터 소모 없음
- `UNSPLASH_ACCESS_KEY` 시크릿도 사실상 불필요해졌으나 제거하지 않아도 무해

## 다중 채널 운영

현재 구성된 채널:
- **`daily_enter_kr`** — K-연예, Google News RSS, 매일 8건 헤드라인. 운영 중.
- **`daily_money_kr`** — 절세/재테크, Tistory 블로그 RSS (`editor60277.tistory.com` 기본), 매일 1편의 핵심 요약 bullets → Reels. 코드/워크플로우 준비, **IG 계정 미세팅**. `main_money.py` 단독 오케스트레이션. 게시 안 됐던 포스트만 픽업 (state_money.json 의 posted_guids 로 dedup).
- `daily_sports_kr`, `daily_economy_kr` — 코드/워크플로우만 준비, 계정 미세팅. (현재 미사용)

### 새 채널 활성화 — Meta 측 (수동, 약 30-60분)

1. **새 IG 비즈니스 계정 생성**: 인스타 앱에서 `daily_sports_kr` 등 새 계정 추가 → 비즈니스 전환
2. **새 FB 페이지 생성 + IG 연결**: facebook.com/pages/create → 만든 페이지의 Settings → Linked accounts → Instagram 연결
3. **기존 Meta 앱에 새 IG 계정 추가**: developers.facebook.com → news-instagram-bot 앱 → 앱 역할 → Instagram 테스터 → 새 IG 계정 사용자명 입력 → 초대
4. **새 IG 계정으로 초대 수락**: https://www.instagram.com/accounts/manage_access/ 직접 접속 → Tester Invites 탭 → 수락
5. **새 IG 계정의 단기 토큰 발급**: Meta 앱 → Instagram → API setup → Generate access tokens → 새 IG 계정 선택
6. **단기 토큰 → 장기**: `.env` INSTAGRAM_ACCESS_TOKEN 임시 교체 후 `python exchange_token.py` (또는 `--refresh`)

### 새 채널 활성화 — GitHub 시크릿

기존 시크릿 외에 채널별로 추가:

| Sports | Economy |
|---|---|
| `INSTAGRAM_USER_ID_SPORTS` | `INSTAGRAM_USER_ID_ECONOMY` |
| `INSTAGRAM_ACCESS_TOKEN_SPORTS` | `INSTAGRAM_ACCESS_TOKEN_ECONOMY` |
| `INSTAGRAM_APP_SECRET_SPORTS` (선택; 미설정 시 기본 _ 재사용) | `INSTAGRAM_APP_SECRET_ECONOMY` (동) |

CLI 한 줄로:
```
gh secret set INSTAGRAM_USER_ID_SPORTS --repo yunneom/daily_enter_kr --body "17841..."
gh secret set INSTAGRAM_ACCESS_TOKEN_SPORTS --repo yunneom/daily_enter_kr --body "IGAA..."
```

### 새 채널 활성화 — 워크플로우

이미 `.github/workflows/daily_sports.yml`, `daily_economy.yml` 생성됨. 시크릿만 세팅되면 자동 활성화. cron 시각:

| 채널 | cron (UTC) | KST |
|---|---|---|
| daily_enter_kr | `0 23 * * *` | 08:00 |
| daily_sports_kr | `0 0 * * *` | 09:00 |
| daily_economy_kr | `0 1 * * *` | 10:00 |

각 jitter 0-30분 적용 → 실제 게시 윈도우는 08:00-08:30, 09:00-09:30, 10:00-10:30. 채널 간 30분 간격 안전. 현재 sports/economy는 schedule 비활성.

### 새 채널 추가 (sports/economy 외)

`main.py`의 `CHANNELS` dict에 항목 + 새 워크플로우 파일 복제. ~10분 코드 작업.
