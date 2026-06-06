import socket       # 소켓 통신을 위한 모듈
import threading    # 다중 클라이언트 동시 처리를 위한 스레드 모듈
import random       # 데미지 랜덤 계산을 위한 모듈
import time         # 딜레이 처리를 위한 모듈

# ================================================================
# 직업별 기본 스탯
# 각 직업의 초기 HP, MP, 공격력, 방어력, 속도를 정의
# 속도가 높을수록 턴 순서가 빠르게 설정 (마법사 8 > 궁수 6 > 전사 4)
# ================================================================
BASE_STATS = {
    "전사":  {"hp": 550, "max_hp": 550, "mp": 100, "max_mp": 100, "attack": 100, "defense": 30, "speed": 4},
    "마법사": {"hp": 400, "max_hp": 400, "mp": 150, "max_mp": 150, "attack": 80,  "defense": 10, "speed": 8},
    "궁수":  {"hp": 450, "max_hp": 450, "mp": 120, "max_mp": 120, "attack": 90,  "defense": 20, "speed": 6},
}

# ================================================================
# 직업 소개 정보
# 캐릭터 상세정보 화면([4] 캐릭터 상세정보)에서 출력되는 내용
# ================================================================
JOB_INFO = {
    "전사":  {"desc": "서브 딜러와 탱커의 역할을 할 수 있는 직업",    "stats": "HP: 550  MP: 100  ATK: 100  DEF: 30  속도: 4"},
    "마법사": {"desc": "생존과 유틸을 책임지고, 딜링까지 해주는 직업", "stats": "HP: 400  MP: 150  ATK: 80   DEF: 10  속도: 8"},
    "궁수":  {"desc": "강력한 공격을 할 수 있는 퓨어딜러",            "stats": "HP: 450  MP: 120  ATK: 90   DEF: 20  속도: 6"},
}

# 직업별 스킬 트리 설명 (캐릭터 상세정보 화면에서 출력)
JOB_SKILL_INFO = {
    "전사": (
        "[기본 스킬]\n"
        "- 강타:    묵직한 한방 (MP 0, 타격 시 MP 20 회복)\n"
        "- 단련:    다음 턴 자신이 받는 피해 50% 감소\n\n"
        "[3단계 해금 - 택1]\n"
        "- 길로틴:  강력한 단일 공격\n"
        "- 도발:    보스 타겟 고정\n\n"
        "[7단계 해금 - 택1]\n"
        "- 회전베기: 3연속 타격\n"
        "- 방어태세: 파티 전체 피해 감소"
    ),
    "마법사": (
        "[기본 스킬]\n"
        "- 엔젤레이: 마법 화살 1회 타격 (MP 0, 타격 시 MP 20 회복)\n"
        "- 힐:      HP 가장 낮은 팀원 최대HP 30% 회복\n\n"
        "[3단계 해금 - 택1]\n"
        "- 천벌:   연속 사용시 더 강해지는 공격\n"
        "- 광시곡: 파티 전체 회복\n\n"
        "[7단계 해금 - 택1]\n"
        "- 용성군: 강력한 3연속 타격\n"
        "- 성역:   다음 공격 무효화, 큰 리스크"
    ),
    "궁수": (
        "[기본 스킬]\n"
        "- 더블샷: 화살 2번 타격 (MP 0, 타격 시 MP 20 회복)\n"
        "- 마킹:   적 타격 후 마킹 부여, 다음 공격 피해량 1.5배\n\n"
        "[3단계 해금 - 택1]\n"
        "- 스트레이프: 화살 4번 연속 타격\n"
        "- 연사:       다음 내 턴 2회 행동 가능\n\n"
        "[7단계 해금 - 택1]\n"
        "- 스나이프: 초강력 단일기\n"
        "- 각성:     다음 공격 피해량 증가, 자신의 체력 감소 디버프"
    ),
}

# ================================================================
# 직업별 스킬 정보
# "attack" = 공격 스킬 / "buff" = 버프 스킬
# mp_cost: MP 소모량 (0이면 MP 소모 없음)
# desc: 일반 설명 / solo_desc: 1인 플레이 시 표시되는 설명
# hits: 타격 횟수 / dmg_mult: 공격력 배율
# ================================================================
SKILLS = {
    "전사": {
        "강타":    {"type": "attack", "mp_cost": 0,  "desc": "묵직한 한방, 사용 시 MP 20 회복",          "hits": 1, "dmg_mult": 1.5},
        "단련":    {"type": "buff",   "mp_cost": 20, "desc": "다음 턴 자신이 받는 피해 50% 감소"},
        "길로틴":  {"type": "attack", "mp_cost": 35, "desc": "혼신의 힘을 모아 대검으로 내려벤다",        "hits": 1, "dmg_mult": 2.5},
        "도발":    {"type": "buff",   "mp_cost": 25, "desc": "보스가 3회 공격 동안 자신만 타겟",
                   "solo_desc": "보스 3회 공격 동안 타겟 고정 + 피해 40% 감소 (솔플 보정)"},
        "회전베기": {"type": "attack", "mp_cost": 45, "desc": "회전하며 3번 타격한다",                   "hits": 3, "dmg_mult": 1.2},
        "방어태세": {"type": "buff",   "mp_cost": 40, "desc": "파티 전체 다음 턴 피해 30% 감소",
                   "solo_desc": "피해 40% 감소 + 다음 공격 1.5배 (솔플 보정)"},
    },
    "궁수": {
        "더블샷":    {"type": "attack", "mp_cost": 0,  "desc": "화살을 빠르게 2번 타격, 사용 시 MP 20 회복", "hits": 2, "dmg_mult": 0.8},
        "마킹":      {"type": "attack", "mp_cost": 15, "desc": "적 타격 후 마킹 부여, 다음 공격 피해량 1.5배 증가", "hits": 1, "dmg_mult": 1.0},
        "스트레이프": {"type": "attack", "mp_cost": 35, "desc": "화살을 빠르게 4번 타격한다",               "hits": 4, "dmg_mult": 0.7},
        "연사":      {"type": "buff",   "mp_cost": 50, "desc": "다음 내 턴 2회 행동 가능"},
        "스나이프":  {"type": "attack", "mp_cost": 60, "desc": "약점을 노려 초강력 단일기",                "hits": 1, "dmg_mult": 4.0},
        "각성":      {"type": "buff",   "mp_cost": 35, "desc": "자신 HP 30% 감소 + 다음 공격 피해량 2.5배"},
    },
    "마법사": {
        "엔젤레이": {"type": "attack", "mp_cost": 0,  "desc": "마법 화살 1회 타격, 사용 시 MP 20 회복",    "hits": 1, "dmg_mult": 1.8},
        "힐":      {"type": "buff",   "mp_cost": 30, "desc": "HP 가장 낮은 팀원 최대HP 30% 회복"},
        "천벌":    {"type": "attack", "mp_cost": 40, "desc": "강력한 낙뢰 (연속 사용 시 데미지 증가)",     "hits": 1, "dmg_mult": 2.5},
        "광시곡":  {"type": "buff",   "mp_cost": 50, "desc": "파티 전체 최대HP 50% 회복",
                   "solo_desc": "전체 HP 50% 회복 + 다음 보스 공격 2회 30% 감소 (솔플 보정)"},
        "용성군":  {"type": "attack", "mp_cost": 60, "desc": "운석 3번 타격, 사용 후 자신 HP 30% 감소",   "hits": 3, "dmg_mult": 1.8},
        "성역":    {"type": "buff",   "mp_cost": 0,  "desc": "다음 보스 공격 무효화, 팀 전체 MP 0",
                   "solo_desc": "다음 보스 공격 무효화, 최대 MP 50% 소모 (솔플 보정)"},
    },
}

# ================================================================
# 직업별 기본 스킬 및 단계별 해금 스킬 설정
# DEFAULT_SKILLS: 게임 시작 시 보유하는 기본 스킬 2개
# UNLOCK_SKILLS: 3단계/7단계 보스 처치 시 선택 가능한 스킬
# ================================================================
DEFAULT_SKILLS = {
    "전사":  ["강타", "단련"],
    "궁수":  ["더블샷", "마킹"],
    "마법사": ["엔젤레이", "힐"],
}

UNLOCK_SKILLS = {
    "전사":  {"3": ["길로틴", "도발"],    "7": ["회전베기", "방어태세"]},
    "궁수":  {"3": ["스트레이프", "연사"], "7": ["스나이프", "각성"]},
    "마법사": {"3": ["천벌", "광시곡"],    "7": ["용성군", "성역"]},
}

# ================================================================
# 게임 전체에서 공유하는 데이터
# ================================================================
players = {}        # 접속 중인 플레이어 정보 
lock = threading.Lock()  # 여러 스레드가 palyers 동시에 건드리지 못하게 막는 잠금장치
stage = 1           # 현재 보스 레이드 단계 (1~10단계)
boss = {}           # 현재 보스 상태 (체력,공격력,속도 등)
game_over = False   # 파티 전멸 여부
stage_clear = False # 현재 단계 클리어 여부
turn_event = {}     # 각 플레이어의 턴 완료 신호
reward_event = {}   # 전리품/스킬 선택 완료 신호
boss_turn_count = 0 # 보스 행동 횟수 (필살기 패턴 계산용_3번마다 필살기 예고)
party_shield = 0.0  # 파티 전체 피해 감소율 
boss_shield = False # 성역 효과로 보스 다음 공격 무효화 여부
party_retry = 1     # 파티 공유 재도전 횟수


# ================================================================
# 보스 초기화 함수
# 단계별 보스 HP, 공격력, 속도를 계산하여 설정
# HP: (300 + 단계 × 200) × 인원수 → 인원이 많을수록 보스가 강해짐
# 공격력: (60 + 단계 × 15) × 인원수 보정 → 솔플/멀티 밸런스 유지
# ================================================================
def init_boss():
    global boss, boss_turn_count
    boss_turn_count = 0

    # 단계별 보스 속도 설정 (5단계, 8단계에서 빨라져 난이도 상승)
    if stage >= 8:
        boss_speed = 7  # 8단계~: 마법사보다 빠름
    elif stage >= 5:
        boss_speed = 5  # 5~7단계: 전사보다 빠름
    else:
        boss_speed = 3  # 1~4단계: 전사보다 느림

    player_count = max(len(players), 1)

    # 인원수에 따른 공격력 보정 (1인: 1.0배 / 2인: 1.25배 / 3인: 1.5배)
    base_dmg = 60 + stage * 15
    multi_modifier = 1.0 + (player_count - 1) * 0.25

    boss = {
        "name": "드래곤",
        "hp": (300 + stage * 200) * player_count,
        "max_hp": (300 + stage * 200) * player_count,
        "skill_dmg": int(base_dmg * multi_modifier),
        "speed": boss_speed,
        "charging": False,  # 필살기 준비 중 여부
    }


# ================================================================
# 전체 브로드캐스트 함수
# 접속 중인 모든 플레이어에게 동일한 메시지를 전송
# TCP 소켓의 send()를 통해 실시간으로 전달됨
# ================================================================
def broadcast(message):
    for conn in list(players):
        try:
            conn.send(f"\n{message}\n".encode())
        except:
            pass  # 전송 실패 시 (접속 끊김) 무시하고 계속 진행


# ================================================================
# 보스 HP 바 생성 함수
# 현재 HP 비율을 시각적 막대로 표현 (총 20칸)
# ================================================================
def hp_bar():
    ratio = max(boss["hp"], 0) / boss["max_hp"]
    filled = int(ratio * 20)
    bar = "█" * filled + "░" * (20 - filled)
    return f"[{bar}] {max(boss['hp'], 0)}/{boss['max_hp']}"


# ================================================================
# 플레이어 스탯 표시 함수
# 해당 플레이어의 현재 HP, MP, 공격력, 방어력을 한 줄로 출력
# ================================================================
def stat_bar(conn):
    p = players[conn]
    return (f"❤  HP: {p['hp']}/{p['max_hp']}  "
            f"💧 MP: {p['mp']}/{p['max_mp']}  "
            f"⚔  ATK: {p['attack']}  🛡 DEF: {p['defense']}")


# ================================================================
# 스킬 메뉴 생성 함수
# 플레이어가 보유한 스킬 목록을 세로형으로 출력
# 1인 플레이 시 solo_desc(솔플 전용 설명)를 표시하여 차별화
# ================================================================
def skill_menu(conn):
    player = players[conn]
    job = player["job"]
    solo = len(players) == 1  # 솔플 여부 확인
    menu = ""
    for i, skill_name in enumerate(player["skills"], 1):
        skill = SKILLS[job][skill_name]
        # 솔플이고 솔플 전용 설명이 있으면 solo_desc 표시
        if solo and "solo_desc" in skill:
            desc = skill["solo_desc"]
        else:
            desc = skill["desc"]
        menu += f"[{i}] {skill_name:<6} (MP {skill['mp_cost']:>2}) : {desc}\n"
    return menu


# ================================================================
# 직업 상세정보 출력 함수
# [4] 캐릭터 상세정보 선택 시 해당 직업의 스탯과 스킬 트리를 출력
# ================================================================
def show_job_info(conn, job):
    info = JOB_INFO[job]
    msg = (
        f"\n{'='*38}\n"
        f"⚔  [{job}] - {info['desc']}\n\n"
        f"스탯: {info['stats']}\n\n"
        f"{JOB_SKILL_INFO[job]}\n"
        f"{'='*38}\n"
        f"메인 화면으로 돌아가려면 엔터를 누르세요...\n"
    )
    conn.send(msg.encode())


# ================================================================
# 전리품 생성 함수
# 5가지 보상 풀에서 3개를 랜덤 추출
# HP/MP/공격력은 랜덤 수치, 속도/재도전은 고정 +1
# ================================================================
def make_rewards():
    pool = [
        {"name": "HP",    "value": random.randint(10, 50)},
        {"name": "MP",    "value": random.randint(10, 30)},
        {"name": "공격력", "value": random.randint(10, 30)},
        {"name": "속도",   "value": 1},
        {"name": "재도전", "value": 1},
    ]
    return random.sample(pool, 3)  # 5개 중 3개 랜덤 선택


# ================================================================
# 전리품 적용 함수
# [1]~[3]: 랜덤 보상 적용 / [4] 휴식: HP/MP 완전 회복
# 재도전 보상: 개인 획득 아닌, 파티 전체가 공유
# ================================================================
def apply_reward(conn, rewards, choice):
    global party_retry
    player = players[conn]

    # [4] 휴식 선택 시 HP/MP 완전 회복
    if choice == 3:
        player["hp"] = player["max_hp"]
        player["mp"] = player["max_mp"]
        conn.send(f"\n💤 휴식! HP/MP 100% 회복!\n".encode())
        return

    reward = rewards[choice]
    name = reward["name"]
    value = reward["value"]

    if name == "HP":
        player["max_hp"] += value
        player["hp"] = min(player["hp"] + value, player["max_hp"])
        conn.send(f"\n❤  최대 HP +{value} 획득!\n".encode())
    elif name == "MP":
        player["max_mp"] += value
        player["mp"] = min(player["mp"] + value, player["max_mp"])
        conn.send(f"\n💧 최대 MP +{value} 획득!\n".encode())
    elif name == "공격력":
        player["attack"] += value
        conn.send(f"\n⚔  공격력 +{value} 획득!\n".encode())
    elif name == "속도":
        player["speed"] += value
        conn.send(f"\n💨 속도 +{value} 획득!\n".encode())
    elif name == "재도전":
        # 재도전은 개인이 아닌 파티 공유 풀에 누적
        party_retry += value
        conn.send(f"\n🔄 파티 재도전 횟수 +{value} 획득! (현재: {party_retry}회)\n".encode())


# ================================================================
# 전리품 선택 페이즈
# 단계 클리어 후 각 플레이어에게 개별 전리품 3개를 제시
# 전투 불능 상태의 플레이어는 강제로 [4] 휴식 적용
# 모든 플레이어가 선택 완료할 때까지 다음 단계 진입 대기
# ================================================================
def reward_phase():
    broadcast("🎁 전리품 선택 시간!")

    for conn in list(players):
        reward_event[conn] = threading.Event()
        players[conn]["reward_choice"] = 3  # 기본값: 휴식

        # 전투 불능 플레이어는 선택지 없이 자동으로 휴식 적용
        if players[conn]["hp"] <= 0:
            conn.send(f"\n💀 전투 불능 상태입니다. 자동으로 [4] 휴식이 적용됩니다.\n".encode())
            reward_event[conn].set()
        else:
            # 각 플레이어에게 개별 랜덤 전리품 생성
            rewards = make_rewards()
            players[conn]["rewards"] = rewards

            reward_msg = (
                f"\n🎁 전리품을 선택하세요!\n"
                f"[현재 HP: {players[conn]['hp']}/{players[conn]['max_hp']}]\n"
            )
            for i, r in enumerate(rewards, 1):
                reward_msg += f"  [{i}] {r['name']} +{r['value']}\n"
            reward_msg += "  [4] 💤 휴식 (HP/MP 100% 회복)\n"
            reward_msg += "선택 (1~4): "

            players[conn]["input_mode"] = "reward"
            conn.send(reward_msg.encode())

    # 모든 플레이어의 선택 완료를 기다림
    for conn in list(players):
        if conn in reward_event:
            reward_event[conn].wait(timeout=None)

    # 각자 선택한 전리품 적용
    for conn in list(players):
        choice = players[conn].get("reward_choice", 3)
        rewards = players[conn].get("rewards", make_rewards())
        apply_reward(conn, rewards, choice)
        players[conn]["input_mode"] = "battle"

    broadcast("✅ 전리품 선택 완료! 다음 단계로 진입합니다...")
    time.sleep(1)


# ================================================================
# 스킬 해금 페이즈
# 3단계/7단계 클리어 시 각 직업별 2가지 스킬 중 1개 선택
# 선택한 스킬은 player["skills"] 리스트에 추가됨
# ================================================================
def skill_unlock_phase():
    stage_key = "3" if stage == 3 else "7"
    broadcast(f"\n🌟 {stage}단계 클리어! 새로운 스킬을 선택하세요!")

    for conn in list(players):
        player = players[conn]
        job = player["job"]
        options = UNLOCK_SKILLS[job][stage_key]
        skill1 = SKILLS[job][options[0]]
        skill2 = SKILLS[job][options[1]]

        conn.send(
            f"\n🌟 스킬 선택!\n"
            f"[1] {options[0]:<6} : {skill1['desc']}\n"
            f"[2] {options[1]:<6} : {skill2['desc']}\n"
            f"선택 (1 or 2): ".encode()
        )
        players[conn]["input_mode"] = "skill_unlock"
        players[conn]["skill_options"] = options
        reward_event[conn] = threading.Event()
        players[conn]["reward_choice"] = 0

    for conn in list(players):
        if conn in reward_event:
            reward_event[conn].wait(timeout=None)

    for conn in list(players):
        choice = players[conn].get("reward_choice", 0)
        job = players[conn]["job"]
        options = UNLOCK_SKILLS[job][stage_key]
        chosen = options[choice]
        players[conn]["skills"].append(chosen)
        players[conn]["input_mode"] = "battle"
        conn.send(f"\n✨ [{chosen}] 스킬 획득!\n".encode())

    broadcast("✅ 스킬 선택 완료!")
    time.sleep(1)


# ================================================================
# 스킬 효과 처리 함수
# 공격 스킬: 데미지 계산 후 보스 HP 감소
# 버프 스킬: 플레이어/파티 상태 변경
# solo 변수로 1인/다인 플레이를 구분하여 스킬 효과를 다르게 적용
# ================================================================
def apply_skill(conn, skill_name):
    global party_shield, boss_shield
    player = players[conn]
    job = player["job"]
    skill = SKILLS[job][skill_name]
    name = player["name"]
    solo = len(players) == 1  # 솔플 여부 (True: 1인, False: 다인)

    # MP 부족 시 스킬 사용 불가
    if player["mp"] < skill["mp_cost"]:
        conn.send(
            f"\n💧 MP 부족! ({player['mp']}/{player['max_mp']}) "
            f"필요 MP: {skill['mp_cost']}\n".encode()
        )
        return False

    # MP 소모 처리
    if skill["mp_cost"] > 0:
        player["mp"] -= skill["mp_cost"]

    # ---- 공격 스킬 처리 ----
    if skill["type"] == "attack":
        hits = skill.get("hits", 1)
        dmg_mult = skill.get("dmg_mult", 1.0)

        # 포커스/마킹/각성 등의 버프로 인한 다음 공격 배율 적용 후 초기화
        next_mult = player.get("next_dmg_mult", 1.0)
        if next_mult != 1.0:
            dmg_mult *= next_mult
            player["next_dmg_mult"] = 1.0  # 공격 시 버프 소진

        # 천벌: 연속 사용할수록 데미지 증가 (스택당 0.5배 추가)
        if skill_name == "천벌":
            player["thunder_stack"] = player.get("thunder_stack", 0) + 1
            extra = 0.5 * (player["thunder_stack"] - 1)
            dmg_mult = skill["dmg_mult"] + extra
            broadcast(f"⚡ 천벌 {player['thunder_stack']}번째! 데미지 증가!")
        else:
            player["thunder_stack"] = 0  # 다른 스킬 사용 시 천벌 스택 초기화

        # 스나이프: 보스가 필살기 준비 중일 때 추가 데미지 (기믹 파훼 보너스)
        bonus_msg = ""
        if skill_name == "스나이프" and boss["charging"]:
            dmg_mult *= 1.5
            bonus_msg = " (필살기 차징 중 추가 데미지!)"

        # 공격력 랜덤 범위(±20%) × 배율로 실제 데미지 계산
        total_dmg = 0
        for _ in range(hits):
            base = random.randint(int(player["attack"] * 0.8), int(player["attack"] * 1.2))
            dmg = int(base * dmg_mult)
            boss["hp"] -= dmg
            total_dmg += dmg

        if hits == 1:
            broadcast(f"✨ {name}의 [{skill_name}]! 보스에게 {total_dmg} 데미지!{bonus_msg}")
        else:
            broadcast(f"✨ {name}의 [{skill_name}]! {hits}번 타격! 총 {total_dmg} 데미지!{bonus_msg}")

        # 기본 공격 스킬(MP 0) 사용 시 MP 20 회복 (마나 순환 시스템)
        if skill_name in ["강타", "더블샷", "엔젤레이"]:
            player["mp"] = min(player["mp"] + 20, player["max_mp"])
            conn.send(f"\n💧 MP +20 회복!\n".encode())

        # 용성군: 강력한 공격 대신 자신 HP 30% 감소 (리스크-리턴 스킬)
        if skill_name == "용성군":
            hp_loss = int(player["hp"] * 0.3)
            player["hp"] = max(player["hp"] - hp_loss, 1)  # 최소 1HP 생존
            broadcast(f"⚠  {name} HP 30% 감소! (현재: {player['hp']}/{player['max_hp']})")

        if skill["mp_cost"] > 0:
            broadcast(f"   💧 MP -{skill['mp_cost']} 소모")
        broadcast(f"👾 보스 HP: {hp_bar()}")

    # ---- 버프 스킬 처리 ----
    elif skill["type"] == "buff":

        if skill_name == "단련":
            # 자신의 shield 값을 0.5로 설정 → 다음 피해 50% 감소
            player["shield"] = 0.5
            broadcast(f"🛡 {name}의 [단련]! 다음 턴 받는 피해 50% 감소!")

        elif skill_name == "도발":
            # 기존 도발 해제 후 자신에게 새로 적용
            for c in players:
                players[c]["taunt_count"] = 0
            if solo:
                # 솔플: 피해 감소 40% 보정
                player["taunt_count"] = 3
                player["shield"] = min(player.get("shield", 0) + 0.4, 0.8)
                broadcast(f"😤 {name}의 [도발]! 보스 3회 공격 동안 타겟 고정! 피해 40% 감소! (솔플 보정)")
            else:
                # 멀티: 피해 감소 20% + 어그로 고정으로 파티 보호
                player["taunt_count"] = 3
                player["shield"] = min(player.get("shield", 0) + 0.2, 0.8)
                broadcast(f"😤 {name}의 [도발]! 보스 3회 공격 동안 {name}만 타겟! 피해 20% 감소!")

        elif skill_name == "방어태세":
            if solo:
                # 솔플: 피해 감소 40% + 다음 공격 1.5배 보정
                party_shield = 0.4
                player["next_dmg_mult"] = player.get("next_dmg_mult", 1.0) * 1.5
                broadcast(f"🛡 {name}의 [방어태세]! 피해 40% 감소 + 다음 공격 1.5배! (솔플 보정)")
            else:
                # 멀티: 파티 전체 피해 30% 감소
                party_shield = 0.3
                broadcast(f"🛡 {name}의 [방어태세]! 파티 전체 다음 턴 피해 30% 감소!")

        elif skill_name == "마킹":
            # 다음 공격 피해량 1.5배 버프 부여
            player["next_dmg_mult"] = 1.5
            broadcast(f"🎯 {name}의 [마킹]! 다음 공격 피해량 1.5배!")

        elif skill_name == "연사":
            # 다음 턴에 2회 행동 가능 플래그 설정
            player["extra_turn"] = True
            broadcast(f"⚡ {name}의 [연사]! 다음 턴 2회 행동 가능!")

        elif skill_name == "각성":
            # 자신 HP 30% 희생 → 다음 공격 2.5배 (최소 1HP 생존 보장)
            hp_loss = int(player["hp"] * 0.3)
            player["hp"] = max(player["hp"] - hp_loss, 1)
            player["next_dmg_mult"] = 2.5
            broadcast(
                f"🔥 {name}의 [각성]! HP 30% 감소 + 다음 공격 2.5배!\n"
                f"   현재 HP: {player['hp']}/{player['max_hp']}"
            )

        elif skill_name == "힐":
            # HP가 가장 낮은 팀원을 자동 선택하여 최대HP의 30% 회복
            target = min(players, key=lambda c: players[c]["hp"])
            heal = int(players[target]["max_hp"] * 0.3)
            players[target]["hp"] = min(players[target]["hp"] + heal, players[target]["max_hp"])
            broadcast(f"💚 {name}의 [힐]! {players[target]['name']} HP +{heal} 회복! (최대HP 30%)")

        elif skill_name == "광시곡":
            if solo:
                # 솔플: HP 회복 + 다음 보스 공격 2회 30% 감소 버프
                player["guangsi_count"] = 2
                for c in list(players):
                    heal = int(players[c]["max_hp"] * 0.5)
                    players[c]["hp"] = min(players[c]["hp"] + heal, players[c]["max_hp"])
                broadcast(f"💚 {name}의 [광시곡]! 전체 HP 50% 회복 + 다음 보스 공격 2회 30% 감소! (솔플 보정)")
            else:
                # 멀티: 파티 전체 최대HP의 50% 회복
                for c in list(players):
                    heal = int(players[c]["max_hp"] * 0.5)
                    players[c]["hp"] = min(players[c]["hp"] + heal, players[c]["max_hp"])
                broadcast(f"💚 {name}의 [광시곡]! 파티 전체 HP 50% 회복!")

        elif skill_name == "성역":
            # 보스의 다음 공격을 무효화 (boss_shield = True)
            boss_shield = True
            if solo:
                # 솔플: 최대 MP의 절반 소모로 수정(현재 MP에서 차감)
                player["mp"] = max(player["mp"] - player["max_mp"] // 2, 0)
                broadcast(f"✨ {name}의 [성역]! 다음 보스 공격 무효화! 최대 MP 50% 소모! (솔플 보정)")
            else:
                # 멀티: 팀 전체 MP 0 (강력한 패널티)
                for c in list(players):
                    players[c]["mp"] = 0
                broadcast(f"✨ {name}의 [성역]! 다음 보스 공격 무효화! 팀 전체 MP 0!")

        if skill["mp_cost"] > 0:
            broadcast(f"   💧 MP -{skill['mp_cost']} 소모")

    return True


# ================================================================
# 보스 행동 함수
# 매 턴 보스가 행동하는 로직
# 3턴 주기로 필살기 예고 → 다음 턴 전체 공격 패턴
# 도발 중인 플레이어가 있으면 해당 플레이어만 타겟
# 방어력(defense), 쉴드(shield), 파티방패(party_shield) 적용 후 최종 데미지 계산
# ================================================================
def boss_action():
    global boss_turn_count, party_shield, boss_shield
    boss_turn_count += 1

    # 성역 효과: 보스 공격 완전 무효화
    if boss_shield:
        boss_shield = False
        broadcast("🛡 성역의 효과로 보스의 공격이 무효화됩니다!")
        return

    # 필살기 발동: 전체 플레이어에게 대미지
    if boss["charging"]:
        boss["charging"] = False
        boss_turn_count = 0  # 필살기 발동 후 카운터 리셋
        dmg = int(boss["skill_dmg"] * 1.5)
        broadcast(f"💥 보스의 필살기 발동! 전체에게 {dmg} 데미지!")
        for conn in list(players):
            if conn in players:
                # 광시곡 솔플 버프 적용
                guangsi = players[conn].get("guangsi_count", 0)
                guangsi_reduction = 0.3 if guangsi > 0 else 0.0
                if guangsi > 0:
                    players[conn]["guangsi_count"] -= 1

                # 최종 데미지 = 기본데미지 × (1-파티방패) × (1-개인쉴드) × (1-광시곡) - 방어력
                final_dmg = int(dmg * (1 - party_shield) * (1 - players[conn].get("shield", 0)) * (1 - guangsi_reduction))
                final_dmg = max(final_dmg - players[conn].get("defense", 0), 1)
                players[conn]["hp"] = max(players[conn]["hp"] - final_dmg, 0)
                players[conn]["shield"] = 0  # 쉴드 소진
                broadcast(f"   {players[conn]['name']} -{final_dmg} 데미지! {stat_bar(conn)}")
                if players[conn]["hp"] <= 0:
                    broadcast(f"💀 {players[conn]['name']} 전투 불능!")
        party_shield = 0.0
        return

    # 3턴마다 필살기 예고 (다음 턴에 전체 공격)
    if boss_turn_count % 3 == 0:
        boss["charging"] = True
        broadcast("⚠  보스가 필살기를 준비 중입니다! 다음 턴에 전체 공격!")
        return

    # 일반 공격: 도발 중인 플레이어 우선 타겟, 없으면 랜덤 타겟
    taunted = [c for c in players if players[c].get("taunt_count", 0) > 0 and players[c]["hp"] > 0]
    if taunted:
        target_conn = taunted[0]
        players[target_conn]["taunt_count"] -= 1  # 도발 카운터 차감
    else:
        alive = [c for c in players if players[c]["hp"] > 0]
        if not alive:
            return
        target_conn = random.choice(alive)  # 생존 플레이어 중 랜덤 선택

    target = players[target_conn]

    # 광시곡 솔플 버프 적용
    guangsi = target.get("guangsi_count", 0)
    guangsi_reduction = 0.3 if guangsi > 0 else 0.0
    if guangsi > 0:
        target["guangsi_count"] -= 1

    # 일반 공격 데미지: skill_dmg의 50~80% 범위에서 랜덤
    raw_dmg = random.randint(int(boss["skill_dmg"] * 0.5), int(boss["skill_dmg"] * 0.8))
    final_dmg = int(raw_dmg * (1 - party_shield) * (1 - target.get("shield", 0)) * (1 - guangsi_reduction))
    final_dmg = max(final_dmg - target.get("defense", 0), 1)

    target["hp"] = max(target["hp"] - final_dmg, 0)
    target["shield"] = 0

    broadcast(
        f"💢 보스의 공격! {target['name']}에게 {final_dmg} 데미지!\n"
        f"   {stat_bar(target_conn)}"
    )
    if target["hp"] <= 0:
        broadcast(f"💀 {target['name']} 전투 불능!")

    party_shield = 0.0


# ================================================================
# 플레이어 스탯 초기화 함수
# 게임 오버 또는 포기 시 해당 플레이어의 모든 스탯을 기본값으로 리셋
# ================================================================
def reset_player(conn):
    job = players[conn]["job"]
    players[conn].update(BASE_STATS[job].copy())
    players[conn]["skills"] = list(DEFAULT_SKILLS[job])
    players[conn]["reward_choice"] = 0
    players[conn]["input_mode"] = "battle"
    players[conn]["shield"] = 0
    players[conn]["taunt_count"] = 0
    players[conn]["extra_turn"] = False
    players[conn]["next_dmg_mult"] = 1.0
    players[conn]["thunder_stack"] = 0
    players[conn]["guangsi_count"] = 0


# ================================================================
# 재도전 페이즈
# 파티 전멸 시 재도전 여부를 묻고 처리
# 재도전: HP/MP 회복 후 현재 단계 재시작 (스탯/스킬 유지)
# 포기 or 횟수 소진: 1단계부터 초기화 후 재시작
# ================================================================
def retry_phase():
    global stage, party_retry

    # 재도전 횟수 소진 시 강제 게임 오버
    if party_retry <= 0:
        broadcast("💀 재도전 횟수가 없습니다! 게임 오버...")
        time.sleep(1)
        stage = 1
        party_retry = 1
        for conn in list(players):
            reset_player(conn)
        broadcast("🔄 처음부터 다시 시작합니다!")
        time.sleep(1)
        return False

    broadcast(
        f"💀 파티 전멸!\n\n"
        f"다시 도전하시겠습니까? (파티 재도전 횟수: {party_retry}회)\n"
        f"[1] 재도전  [2] 포기"
    )

    # 각 플레이어에게 선택 입력 요청
    for conn in list(players):
        reward_event[conn] = threading.Event()
        players[conn]["reward_choice"] = -1
        players[conn]["input_mode"] = "retry"
        conn.send("선택 (1 or 2): ".encode())

    # 모든 플레이어 선택 완료 대기
    for conn in list(players):
        if conn in reward_event:
            reward_event[conn].wait(timeout=None)

    # 한 명이라도 포기 선택 시 게임 오버
    forfeit = any(players[c].get("reward_choice", -1) == 1 for c in players)

    if forfeit:
        broadcast("🏳️  포기를 선택했습니다. 게임 오버...")
        time.sleep(1)
        stage = 1
        party_retry = 1
        for conn in list(players):
            reset_player(conn)
        broadcast("🔄 처음부터 다시 시작합니다!")
        time.sleep(1)
        return False

    # 재도전: 파티 재도전 횟수 차감 + HP/MP 완전 회복
    party_retry -= 1
    broadcast(f"🔄 재도전! 파이팅! (남은 재도전: {party_retry}회)")
    for conn in list(players):
        players[conn]["hp"] = players[conn]["max_hp"]
        players[conn]["mp"] = players[conn]["max_mp"]
        players[conn]["input_mode"] = "battle"

    time.sleep(1)
    return True


# ================================================================
# 턴 순서 계산 함수
# 플레이어와 보스의 speed 값을 기준으로 내림차순 정렬
# 속도가 같을 경우 접속 순서로 결정(첫 라운드는 접속 순서가 영향을 줄 수 있음)
# ================================================================
def get_turn_order():
    order = []
    for conn, p in list(players.items()):
        order.append(("player", conn, p["speed"]))
    order.append(("boss", None, boss["speed"]))
    order.sort(key=lambda x: x[2], reverse=True)  # 속도 높은 순 정렬
    return order


# ================================================================
# 게임 메인 루프
# 단계별 전투 진행, 클리어/패배 판정, 다음 단계 전환을 담당
# 별도 스레드에서 실행되어 클라이언트 접속과 독립적으로 동작
# ================================================================
def game_loop():
    global game_over, stage_clear, stage

    while True:
        stage_clear = False
        game_over = False
        init_boss()

        # 첫 플레이어 접속 대기
        while len(players) == 0:
            time.sleep(0.1)

        time.sleep(0.5)
        broadcast(f"\n{'='*30}")
        broadcast(f"⚔  {stage}단계 보스 등장!")
        broadcast(f"👾 드래곤  HP: {boss['max_hp']}  속도: {boss['speed']}")
        broadcast(f"{'='*30}")
        broadcast("전투 시작!")

        # 전투 루프: 클리어 또는 게임오버 시까지 반복
        while not game_over and not stage_clear:
            turn_order = get_turn_order()

            for turn_type, conn, speed in turn_order:
                if game_over or stage_clear:
                    break

                if turn_type == "boss":
                    time.sleep(0.5)
                    boss_action()

                    # 생존 플레이어가 없으면 파티 전멸
                    alive = [c for c in players if players[c]["hp"] > 0]
                    if not alive:
                        game_over = True
                        break

                else:  # 플레이어 턴
                    if conn not in players:
                        continue
                    player = players[conn]

                    # 전투 불능 플레이어는 턴 스킵
                    if player["hp"] <= 0:
                        broadcast(f"⏭  {player['name']} 전투 불능으로 턴 스킵")
                        continue

                    # 연사 스킬 효과: 해당 턴에 2회 행동 가능
                    actions = 2 if player.get("extra_turn", False) else 1
                    player["extra_turn"] = False

                    for action_num in range(actions):
                        if game_over or stage_clear:
                            break
                        if action_num > 0:
                            broadcast(f"⚡ {player['name']}의 추가 행동!")

                        job = player["job"]
                        # 현재 플레이어에게 턴 알림 및 스킬 메뉴 전송
                        conn.send(
                            f"\n🎯 {'당신의 턴!' if action_num == 0 else '추가 행동!'}\n"
                            f"{skill_menu(conn)}"
                            f"{stat_bar(conn)}\n선택: ".encode()
                        )
                        broadcast(f"⏳ {player['name']}({job})의 턴...")

                        # 나머지 플레이어들에게 대기 메시지 전송
                        for other in players:
                            if other != conn:
                                other.send("\n⏳ 상대방의 턴입니다. 잠시 기다려주세요...\n".encode())

                        # 플레이어 행동 완료 신호 대기 (무한 대기)
                        turn_event[conn].clear()
                        turn_event[conn].wait(timeout=None)

                        # 보스 처치 확인
                        if boss["hp"] <= 0 and not stage_clear:
                            stage_clear = True
                            broadcast(f"\n🎉 {stage}단계 보스 처치! 파티 승리! 🎉")
                            break

        # 클리어 시: 스킬 해금(3/7단계) → 전리품 선택 → 다음 단계 진입
        if stage_clear:
            time.sleep(1)
            if stage in [3, 7]:
                skill_unlock_phase()
            reward_phase()
            stage += 1
            if stage > 10:
                broadcast("\n🏆 축하합니다! 모든 단계를 클리어했습니다! 🏆")
                break
            broadcast(f"\n🚀 {stage}단계로 진입합니다!")
            time.sleep(1)

        # 패배 시: 재도전 페이즈 진행
        elif game_over:
            can_retry = retry_phase()
            if not can_retry:
                continue  # 초기화 후 1단계부터 재시작


# ================================================================
# 클라이언트 입력 처리 함수
# 각 클라이언트 연결마다 별도 스레드에서 실행
# input_mode에 따라 입력을 다르게 처리:
#   battle: 스킬 선택 → turn_event 발동
#   reward: 전리품 선택 → reward_event 발동
#   skill_unlock: 스킬 해금 선택 → reward_event 발동
#   retry: 재도전 여부 선택 → reward_event 발동
# ================================================================
def handle_client(conn, addr):
    global game_over
    try:
        # 이름 입력 받기
        conn.send("이름을 입력하세요: ".encode())
        name = conn.recv(1024).decode().strip()

        # 직업 선택 루프 ([4] 캐릭터 상세정보 선택 시 반복)
        job = None
        while job is None:
            conn.send(
                f"\n직업을 선택하세요\n"
                f"[1] 전사 (속도 4)  [2] 마법사 (속도 8)  [3] 궁수 (속도 6)\n"
                f"[4] 캐릭터 상세정보\n\n"
                f"📋 보스 속도 정보\n"
                f"  1~4단계:  보스 속도 3\n"
                f"  5~7단계:  보스 속도 5\n"
                f"  8~10단계: 보스 속도 7\n\n"
                f"선택: ".encode()
            )
            choice = conn.recv(1024).decode().strip()

            if choice == "4":
                # 캐릭터 상세정보: 원하는 직업 선택 후 엔터로 복귀
                conn.send(
                    f"\n🔍 직업 상세정보를 볼 캐릭터를 선택하세요.\n"
                    f"[1] 전사  [2] 마법사  [3] 궁수  [0] 돌아가기\n"
                    f"선택: ".encode()
                )
                sub = conn.recv(1024).decode().strip()
                job_map_info = {"1": "전사", "2": "마법사", "3": "궁수"}
                if sub in job_map_info:
                    show_job_info(conn, job_map_info[sub])
                    # 엔터 입력 대기 후 직업 선택 화면으로 복귀
                    while True:
                        data = conn.recv(1024).decode().strip()
                        if data == "" or data == "0":
                            break
            elif choice in ["1", "2", "3"]:
                job_map = {"1": "전사", "2": "마법사", "3": "궁수"}
                job = job_map[choice]
            else:
                conn.send("\n❌ 1~4 중에서 입력하세요.\n".encode())

        # 플레이어 정보 등록 (lock으로 동시 접근 방지)
        with lock:
            players[conn] = {
                "name": name,
                "job": job,
                "skills": list(DEFAULT_SKILLS[job]),
                "reward_choice": 0,
                "input_mode": "battle",
                "shield": 0,          # 개인 피해 감소율
                "taunt_count": 0,     # 도발 남은 횟수
                "extra_turn": False,  # 연사 효과 여부
                "next_dmg_mult": 1.0, # 다음 공격 배율 (마킹/각성 등)
                "thunder_stack": 0,   # 천벌 연속 사용 횟수
                "guangsi_count": 0,   # 광시곡 솔플 버프 카운터
                **BASE_STATS[job].copy()
            }
            turn_event[conn] = threading.Event()  # 턴 완료 이벤트 초기화

        broadcast(f"⚔  {name} ({job}) 참전!")
        print(f"[접속] {name} ({job}) / {addr}")

        # 클라이언트 입력 처리 루프
        while True:
            try:
                action = conn.recv(1024).decode().strip()
                mode = players[conn].get("input_mode", "battle")

                # 전리품 선택 모드
                if mode == "reward":
                    if action in ["1", "2", "3", "4"]:
                        players[conn]["reward_choice"] = int(action) - 1
                        if conn in reward_event:
                            reward_event[conn].set()

                # 스킬 해금 선택 모드
                elif mode == "skill_unlock":
                    if action in ["1", "2"]:
                        players[conn]["reward_choice"] = int(action) - 1
                        if conn in reward_event:
                            reward_event[conn].set()

                # 재도전 선택 모드
                elif mode == "retry":
                    if action in ["1", "2"]:
                        players[conn]["reward_choice"] = int(action) - 1
                        if conn in reward_event:
                            reward_event[conn].set()

                # 전투 모드: 스킬 번호 입력 → 스킬 실행 → 턴 완료 신호
                elif mode == "battle":
                    if conn in players and players[conn]["hp"] > 0:
                        skill_list = players[conn]["skills"]
                        if action.isdigit() and 1 <= int(action) <= len(skill_list):
                            skill_name = skill_list[int(action) - 1]
                            result = apply_skill(conn, skill_name)
                            if result and conn in turn_event:
                                turn_event[conn].set()  # 행동 완료 신호 발송
                        else:
                            conn.send(f"\n❌ 1~{len(skill_list)} 중에서 입력하세요.\n".encode())

            except:
                break  # 연결 끊김 등 예외 발생 시 루프 종료

    except Exception as e:
        print(f"[오류] {e}")
    finally:
        # 플레이어 접속 종료 처리
        with lock:
            if conn in players:
                name = players[conn]["name"]
                del players[conn]
                broadcast(f"💀 {name} 접속 종료")
            # 대기 중인 이벤트 해제 (서버 영구 정지 버그 방지)
            if conn in turn_event:
                turn_event[conn].set()
                del turn_event[conn]
            if conn in reward_event:
                reward_event[conn].set()
                del reward_event[conn]
        conn.close()


# ================================================================
# 서버 시작
# TCP 소켓 생성 → 포트 바인딩 → 클라이언트 연결 대기
# 첫 클라이언트 접속 시 game_loop 스레드 시작
# ================================================================
init_boss()
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # TCP 소켓 생성
server.bind(("", 9999))   # 모든 네트워크 인터페이스의 9999번 포트에 바인딩
server.listen(5)           # 최대 5개 연결 대기열 설정
print(f"서버 시작! {stage}단계 보스 대기 중... (포트 9999)")

game_started = False

while True:
    conn, addr = server.accept()  # 클라이언트 연결 수락 (블로킹)
    print(f"[연결] {addr}")
    # 각 클라이언트마다 독립적인 스레드 생성 (동시 다중 접속 처리)
    threading.Thread(target=handle_client, args=(conn, addr)).start()

    # 첫 클라이언트 접속 시 게임 루프 시작 (별도 스레드)
    if not game_started:
        game_started = True
        threading.Thread(target=game_loop, daemon=True).start()