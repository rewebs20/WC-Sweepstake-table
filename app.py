import requests
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from collections import defaultdict

# =========================
# Page setup
# =========================
st.set_page_config(page_title="World Cup Sweepstake Table", layout="wide")
st_autorefresh(interval=60 * 1000, key="wc_refresh")

# =========================
# Custom styling
# =========================
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #f4f8fb 0%, #e9f2f9 100%);
    }

    .main-title-card {
        background: white;
        border-radius: 24px;
        padding: 24px 28px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.08);
        margin-bottom: 20px;
    }

    .section-card {
        background: white;
        border-radius: 22px;
        padding: 20px 24px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.08);
        margin-bottom: 22px;
    }

    .rules-card {
        background: #ffffff;
        border-radius: 22px;
        padding: 20px 24px;
        box-shadow: 0 6px 18px rgba(0,0,0,0.08);
        margin-top: 10px;
        margin-bottom: 20px;
    }

    .big-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #16324f;
        margin-bottom: 6px;
    }

    .subtitle {
        color: #4a657d;
        font-size: 1rem;
    }

    .football-corner {
        font-size: 3rem;
        text-align: right;
        line-height: 1;
    }

    .small-note {
        color: #5b7186;
        font-size: 0.95rem;
    }

    div[data-testid="stDataFrame"] {
        border-radius: 18px;
        overflow: hidden;
    }

    .rules-title {
        font-size: 1.4rem;
        font-weight: 700;
        color: #16324f;
        margin-bottom: 10px;
    }

    .section-title {
        font-size: 1.3rem;
        font-weight: 700;
        color: #16324f;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# =========================
# Header
# =========================
col1, col2 = st.columns([6, 1])

with col1:
    st.markdown("""
    <div class="main-title-card">
        <div class="big-title">FIFA World Cup 2026 Sweepstake Table</div>
        <div class="subtitle">Live standings for your sweepstake league. Refreshes automatically every 60 seconds.</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="main-title-card football-corner">⚽</div>
    """, unsafe_allow_html=True)

if st.button("Refresh now"):
    st.cache_data.clear()
    st.rerun()

# =========================
# API config
# =========================
BASE_URL = "https://worldcup26.ir"
OPTIONAL_TOKEN = ""

def api_headers():
    headers = {"Accept": "application/json"}
    if OPTIONAL_TOKEN.strip():
        headers["Authorization"] = f"Bearer {OPTIONAL_TOKEN.strip()}"
    return headers

# =========================
# Your league setup
# =========================
PLAYER_TEAMS = {
    "Reilly": ["Haiti", "Czechia", "Sweden", "Austria", "Belgium", "Netherlands"],
    "Abel": ["Bosnia", "Iraq", "Cote Divoire", "Turkiye", "Colombia", "Argentina"],
    "Sharen": ["Cape Verde", "Scotland", "South Korea", "Ecuador", "Japan", "Morocco"],
    "Jipisan": ["New Zealand", "Saudi Arabia", "Algeria", "Iran", "Senegal", "Brazil"],
    "Basil": ["Ghana", "Uzbekistan", "Australia", "Norway", "Croatia", "England"],
    "Bihadu": ["Curacao", "Tunisia", "Egypt", "USA", "Uruguay", "France"],
    "AC": ["Qatar", "Paraguay", "Canada", "Mexico", "Portugal"],
    "Henry": ["South Africa", "DRC", "Panama", "Switzerland", "Germany", "Spain"],
}

STARTING_BONUS = {
    "AC": 5
}

TEAM_POTS = {
    "France": 1, "Spain": 1, "Argentina": 1, "England": 1, "Portugal": 1, "Netherlands": 1, "Morocco": 1, "Brazil": 1,
    "Belgium": 2, "Germany": 2, "Senegal": 2, "Croatia": 2, "Colombia": 2, "Mexico": 2, "Japan": 2, "Uruguay": 2,
    "USA": 3, "Norway": 3, "Switzerland": 3, "Iran": 3, "Turkiye": 3, "Ecuador": 3, "Austria": 3,
    "South Korea": 4, "Australia": 4, "Algeria": 4, "Egypt": 4, "Canada": 4, "Sweden": 4, "Cote Divoire": 4, "Panama": 4,
    "Saudi Arabia": 5, "Czechia": 5, "Paraguay": 5, "Scotland": 5, "DRC": 5, "Uzbekistan": 5, "Iraq": 5, "Tunisia": 5,
    "Bosnia": 6, "Cape Verde": 6, "Curacao": 6, "Haiti": 6, "South Africa": 6, "Qatar": 6, "New Zealand": 6, "Ghana": 6,
}

BASE_STAGE_BONUS = {
    "round_of_32": 1,
    "round_of_16": 2,
    "quarter_final": 3,
    "semi_final": 4,
    "final": 5,
    "winner": 6,
}

TEAM_OWNER = {}
for person, teams in PLAYER_TEAMS.items():
    for team in teams:
        TEAM_OWNER[team] = person

# =========================
# Helpers
# =========================
def normalize_team_name(name):
    if not name:
        return name

    mapping = {
        "United States": "USA",
        "Ivory Coast": "Cote Divoire",
        "Côte d'Ivoire": "Cote Divoire",
        "Türkiye": "Turkiye",
        "Turkey": "Turkiye",
        "Czech Republic": "Czechia",
        "Czech Republic ": "Czechia",
        "Bosnia and Herzegovina": "Bosnia",
        "Bosnia-Herzegovina": "Bosnia",
        "Korea Republic": "South Korea",
        "South Korea": "South Korea",
        "DR Congo": "DRC",
        "Congo DR": "DRC",
        "Curacao": "Curacao",
        "Curaçao": "Curacao",
    }

    return mapping.get(str(name).strip(), str(name).strip())

@st.cache_data(ttl=55)
def fetch_games():
    url = f"{BASE_URL}/get/games"
    response = requests.get(url, headers=api_headers(), timeout=30)

    if response.status_code != 200:
        return [], {"status_code": response.status_code, "text": response.text}

    payload = response.json()
    games = payload.get("games", [])
    return games, payload

def extract_teams_from_game(game):
    home = normalize_team_name(game.get("home_team_name_en"))
    away = normalize_team_name(game.get("away_team_name_en"))

    if not home:
        home = normalize_team_name(game.get("home_team_label"))
    if not away:
        away = normalize_team_name(game.get("away_team_label"))

    return home, away

def extract_scores_from_game(game):
    home_score = game.get("home_score")
    away_score = game.get("away_score")

    try:
        return int(home_score), int(away_score)
    except:
        return None, None

def is_finished(game):
    finished = str(game.get("finished", "")).strip().lower()
    elapsed = str(game.get("time_elapsed", "")).strip().lower()

    if finished == "true":
        return True

    if elapsed in ["ft", "aet", "pen", "finished", "fulltime", "full time"]:
        return True

    return False

def advancing_team_from_game(game, home_team, away_team, home_score, away_score):
    if home_score is None or away_score is None:
        return None

    if home_score > away_score:
        return home_team
    if away_score > home_score:
        return away_team

    return None

def get_match_points_for_team(team, game):
    if not is_finished(game):
        return 0

    home_team, away_team = extract_teams_from_game(game)
    if team not in [home_team, away_team]:
        return 0

    home_score, away_score = extract_scores_from_game(game)
    if home_score is None or away_score is None:
        return 0

    if home_score > away_score:
        return 3 if team == home_team else 0
    elif away_score > home_score:
        return 3 if team == away_team else 0
    else:
        winner = advancing_team_from_game(game, home_team, away_team, home_score, away_score)
        if winner:
            return 3 if team == winner else 0
        return 1

def infer_stage_key(game):
    game_type = str(game.get("type", "")).lower()
    group = str(game.get("group", "")).lower()

    if game_type == "r32" or group == "r32":
        return "round_of_32"
    if game_type == "r16" or group == "r16":
        return "round_of_16"
    if game_type == "qf" or group == "qf":
        return "quarter_final"
    if game_type == "sf" or group == "sf":
        return "semi_final"
    if game_type == "final" or group == "final":
        return "final"

    return None

def progression_bonus_for_stage(team, stage_key):
    pot = TEAM_POTS.get(team)
    if pot is None:
        return 0
    return BASE_STAGE_BONUS[stage_key] + (pot - 1)

def calculate_progression_bonuses(games):
    reached = defaultdict(set)

    for game in games:
        home_team, away_team = extract_teams_from_game(game)
        stage_key = infer_stage_key(game)

        if stage_key == "round_of_32":
            if home_team in TEAM_OWNER:
                reached[home_team].add("round_of_32")
            if away_team in TEAM_OWNER:
                reached[away_team].add("round_of_32")

        if not is_finished(game):
            continue

        home_score, away_score = extract_scores_from_game(game)
        winner = advancing_team_from_game(game, home_team, away_team, home_score, away_score)

        if winner not in TEAM_OWNER:
            continue

        if stage_key == "round_of_32":
            reached[winner].add("round_of_16")
        elif stage_key == "round_of_16":
            reached[winner].add("quarter_final")
        elif stage_key == "quarter_final":
            reached[winner].add("semi_final")
        elif stage_key == "semi_final":
            reached[winner].add("final")
        elif stage_key == "final":
            reached[winner].add("winner")

    team_bonus = defaultdict(int)
    for team, stages in reached.items():
        for stage in stages:
            team_bonus[team] += progression_bonus_for_stage(team, stage)

    return team_bonus

def calculate_table(games):
    person_match_points = defaultdict(int)
    person_progression_points = defaultdict(int)
    team_match_points = defaultdict(int)

    for game in games:
        for team, owner in TEAM_OWNER.items():
            pts = get_match_points_for_team(team, game)
            if pts:
                person_match_points[owner] += pts
                team_match_points[team] += pts

    team_progression_bonus = calculate_progression_bonuses(games)

    for team, bonus in team_progression_bonus.items():
        owner = TEAM_OWNER[team]
        person_progression_points[owner] += bonus

    rows = []
    for person in PLAYER_TEAMS.keys():
        starting_bonus = STARTING_BONUS.get(person, 0)
        match_points = person_match_points.get(person, 0)
        progression_points = person_progression_points.get(person, 0)
        total = starting_bonus + match_points + progression_points

        rows.append({
            "Person": person,
            "Starting Bonus": starting_bonus,
            "Match Points": match_points,
            "Progression Bonus": progression_points,
            "Total": total
        })

    full_table_df = pd.DataFrame(rows)
    full_table_df = full_table_df.sort_values(
        by=["Total", "Match Points", "Progression Bonus"],
        ascending=[False, False, False]
    ).reset_index(drop=True)

    full_table_df.index = full_table_df.index + 1
    full_table_df.index.name = "Rank"

    main_table_df = full_table_df[["Person", "Total"]].copy()

    detail_rows = []
    for person, teams in PLAYER_TEAMS.items():
        for team in teams:
            detail_rows.append({
                "Person": person,
                "Team": team,
                "Pot": TEAM_POTS.get(team, ""),
                "Match Points": team_match_points.get(team, 0),
                "Progression Bonus": team_progression_bonus.get(team, 0),
                "Total Team Points": team_match_points.get(team, 0) + team_progression_bonus.get(team, 0)
            })

    detail_df = pd.DataFrame(detail_rows)
    detail_df = detail_df.sort_values(
        by=["Person", "Total Team Points", "Team"],
        ascending=[True, False, True]
    )

    return main_table_df, detail_df

# =========================
# Display
# =========================
try:
    games, raw_payload = fetch_games()
    main_table_df, detail_df = calculate_table(games)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">League Table</div>', unsafe_allow_html=True)
    st.dataframe(main_table_df, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("View team breakdown"):
        st.dataframe(detail_df, use_container_width=True)

    st.markdown("""
    <div class="rules-card">
        <div class="rules-title">How the scoring works</div>
        <div class="small-note">
            • Each person earns <b>3 points for a win</b>, <b>1 point for a draw</b>, and <b>0 for a loss</b> for every team they own.<br><br>
            • Knockout wins after extra time or penalties still count as a <b>win worth 3 points</b>.<br><br>
            • Teams also earn <b>progression bonus points</b> depending on their pot.<br><br>
            • For <b>Pot 1</b> teams, progression bonuses are:<br>
               Round of 32 = 1, Round of 16 = 2, Quarter-final = 3, Semi-final = 4, Final = 5, Winner = 6.<br><br>
            • Lower pots get extra bonus on top of that.  
            So a <b>Pot 2</b> team gets 1 extra point per progression stage,  
            a <b>Pot 3</b> team gets 2 extra points, and so on up to <b>Pot 6</b>.<br><br>
            • <b>AC starts with 5 bonus points</b> because AC has 5 teams instead of 6.
        </div>
    </div>
    """, unsafe_allow_html=True)

except Exception as e:
    st.error(f"Error loading data: {e}")
