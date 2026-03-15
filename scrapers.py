"""
Scrapers for fetching player stats from ESPN (NBA / G League) and Sofascore (International).
"""

import time
import logging
from datetime import datetime, timezone

import requests
from dateutil import parser as dtparser

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (compatible; UNLTDStatsBot/1.0)",
    "Accept": "application/json",
})

ESPN_GAMELOG_URL = (
    "https://site.web.api.espn.com/apis/common/v3/sports/basketball/{league}/athletes/{player_id}/gamelog"
)
ESPN_TEAM_SCHEDULE_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/{league}/teams/{team_id}/schedule"
)
ESPN_SUMMARY_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/{league}/summary?event={event_id}"
)

SOFASCORE_PLAYER_EVENTS_URL = (
    "https://api.sofascore.com/api/v1/player/{player_id}/events/last/0"
)
SOFASCORE_EVENT_STATS_URL = (
    "https://api.sofascore.com/api/v1/event/{event_id}/player/{player_id}/statistics"
)
SOFASCORE_TEAM_NEXT_URL = (
    "https://api.sofascore.com/api/v1/team/{team_id}/events/next/0"
)


def _get_json(url: str, retries: int = 2) -> dict | None:
    """Fetch JSON from *url* with simple retry logic."""
    for attempt in range(retries + 1):
        try:
            resp = SESSION.get(url, timeout=15)
            if resp.status_code == 200:
                return resp.json()
            logger.warning("HTTP %s for %s", resp.status_code, url)
        except requests.RequestException as exc:
            logger.warning("Request error for %s: %s", url, exc)
        if attempt < retries:
            time.sleep(1)
    return None


# ===================================================================
# NBA scraper  (ESPN gamelog API + team schedule)
# ===================================================================

def _espn_most_recent_game(gamelog: dict) -> tuple[dict | None, dict | None]:
    """Return (event_meta, stats_list) for the most recent game in an ESPN gamelog."""
    events_meta = gamelog.get("events", {})
    labels = gamelog.get("labels", [])

    # Walk season types in order; the first category of the first season type
    # contains the most recent month's games.
    for season_type in gamelog.get("seasonTypes", []):
        for category in season_type.get("categories", []):
            event_list = category.get("events", [])
            if not event_list:
                continue
            # Events within a category are chronological; last = most recent
            most_recent = event_list[-1]
            event_id = most_recent.get("eventId")
            stats = most_recent.get("stats", [])
            meta = events_meta.get(event_id, {})
            return meta, dict(zip(labels, stats)) if labels else None
    return None, None


def _espn_next_game(league: str, team_id: int) -> dict | None:
    """Return metadata for the team's next scheduled game."""
    url = ESPN_TEAM_SCHEDULE_URL.format(league=league, team_id=team_id)
    data = _get_json(url)
    if not data:
        return None

    now = datetime.now(timezone.utc)
    for event in data.get("events", []):
        comp = event["competitions"][0]
        status = comp.get("status", {}).get("type", {}).get("name", "")
        if status == "STATUS_SCHEDULED":
            game_date = dtparser.isoparse(event["date"])
            if game_date > now:
                # Determine opponent & home/away
                home = away = None
                for c in comp["competitors"]:
                    if c.get("homeAway") == "home":
                        home = c
                    else:
                        away = c
                if not home or not away:
                    home, away = comp["competitors"][0], comp["competitors"][1]
                if str(team_id) == str(home["id"]):
                    opponent = away["team"]["displayName"]
                    at_vs = "vs"
                else:
                    opponent = home["team"]["displayName"]
                    at_vs = "@"
                return {
                    "date": game_date,
                    "opponent": opponent,
                    "at_vs": at_vs,
                }
    return None


def fetch_nba_player(player_cfg: dict) -> dict | None:
    """
    Fetch the most recent game stats + next game for an NBA player.

    Returns a dict ready for email formatting, or None on failure.
    """
    url = ESPN_GAMELOG_URL.format(league="nba", player_id=player_cfg["espn_id"])
    gamelog = _get_json(url)
    if not gamelog:
        logger.error("Could not fetch gamelog for %s", player_cfg["name"])
        return None

    meta, stats = _espn_most_recent_game(gamelog)
    if not meta or not stats:
        logger.warning("No recent game found for %s", player_cfg["name"])
        return None

    # Determine score string and result
    at_vs = meta.get("atVs", "vs")
    opponent = meta.get("opponent", {}).get("displayName", "Unknown")
    opponent_abbr = meta.get("opponent", {}).get("abbreviation", opponent)
    score = meta.get("score", "")
    result = meta.get("gameResult", "")  # "W" or "L"
    game_date = meta.get("gameDate", "")

    next_game = _espn_next_game("nba", player_cfg["espn_team_id"])

    return {
        "name": player_cfg["name"],
        "league": "NBA",
        "team": player_cfg["team_name"],
        "game_date": game_date,
        "score": score,
        "result": "Win" if result == "W" else "Loss" if result == "L" else result,
        "at_vs": at_vs,
        "opponent": opponent_abbr,
        "MIN": stats.get("MIN", "—"),
        "PTS": stats.get("PTS", "—"),
        "FGS": stats.get("FG", "—"),
        "3PT": stats.get("3PT", "—"),
        "FTS": stats.get("FT", "—"),
        "REB": stats.get("REB", "—"),
        "AST": stats.get("AST", "—"),
        "TOS": stats.get("TO", "—"),
        "STL": stats.get("STL", "—"),
        "BLK": stats.get("BLK", "—"),
        "PF": stats.get("PF", "—"),
        "next_game": next_game,
    }


# ===================================================================
# G League scraper  (ESPN team schedule → boxscore summary)
# ===================================================================

def _find_recent_completed_games(league: str, team_id: int, limit: int = 5) -> list[dict]:
    """Return the most recent completed events (newest first) from the team schedule."""
    url = ESPN_TEAM_SCHEDULE_URL.format(league=league, team_id=team_id)
    data = _get_json(url)
    if not data:
        return []

    completed = []
    for event in data.get("events", []):
        comp = event["competitions"][0]
        status = comp.get("status", {}).get("type", {}).get("name", "")
        if status == "STATUS_FINAL":
            completed.append(event)
    # Return most recent first
    return completed[-limit:][::-1]


def _player_stats_from_boxscore(event_id: str, player_espn_id: int, team_id: int, league: str) -> dict | None:
    """Extract a specific player's stats from an ESPN boxscore summary."""
    url = ESPN_SUMMARY_URL.format(league=league, event_id=event_id)
    data = _get_json(url)
    if not data:
        return None

    boxscore = data.get("boxscore", {})
    for team_block in boxscore.get("players", []):
        for stat_group in team_block.get("statistics", []):
            labels = stat_group.get("labels", [])
            for athlete_entry in stat_group.get("athletes", []):
                athlete = athlete_entry.get("athlete", {})
                if str(athlete.get("id")) == str(player_espn_id):
                    raw = athlete_entry.get("stats", [])
                    return dict(zip(labels, raw))
    return None


def fetch_gleague_player(player_cfg: dict) -> dict | None:
    """
    Fetch the most recent game stats + next game for a G League player.
    """
    league = "nba-development"
    team_id = player_cfg["espn_team_id"]

    recent_games = _find_recent_completed_games(league, team_id)
    if not recent_games:
        logger.warning("No recent game for %s", player_cfg["name"])
        return None

    # Try recent games until we find one where the player appeared
    event = None
    stats = None
    for candidate in recent_games:
        candidate_stats = _player_stats_from_boxscore(
            candidate["id"], player_cfg["espn_id"], team_id, league
        )
        if candidate_stats:
            event = candidate
            stats = candidate_stats
            break

    if not event or not stats:
        logger.warning("Player %s not found in recent boxscores", player_cfg["name"])
        return None

    event_id = event["id"]
    comp = event["competitions"][0]

    # Determine opponent, home/away, and score
    # Competitors use homeAway field; score can be a dict or string
    home = away = None
    for c in comp["competitors"]:
        if c.get("homeAway") == "home":
            home = c
        else:
            away = c
    if not home or not away:
        home, away = comp["competitors"][0], comp["competitors"][1]

    home_id = home["id"]

    def _extract_score(competitor):
        raw = competitor.get("score", "0")
        if isinstance(raw, dict):
            return raw.get("displayValue", str(int(raw.get("value", 0))))
        return str(raw)

    home_score = _extract_score(home)
    away_score = _extract_score(away)

    if str(team_id) == str(home_id):
        opponent = away["team"]["displayName"]
        opponent_abbr = away["team"].get("abbreviation", opponent)
        at_vs = "vs"
        score = f"{home_score}-{away_score}"
        result = "Win" if int(home_score) > int(away_score) else "Loss"
    else:
        opponent = home["team"]["displayName"]
        opponent_abbr = home["team"].get("abbreviation", opponent)
        at_vs = "@"
        score = f"{away_score}-{home_score}"
        result = "Win" if int(away_score) > int(home_score) else "Loss"

    # stats already fetched above in the game-search loop

    next_game = _espn_next_game(league, team_id)

    return {
        "name": player_cfg["name"],
        "league": "G League",
        "team": player_cfg["team_name"],
        "game_date": event.get("date", ""),
        "score": score,
        "result": result,
        "at_vs": at_vs,
        "opponent": opponent_abbr,
        "MIN": stats.get("MIN", "—"),
        "PTS": stats.get("PTS", "—"),
        "FGS": stats.get("FG", "—"),
        "3PT": stats.get("3PT", "—"),
        "FTS": stats.get("FT", "—"),
        "REB": stats.get("REB", "—"),
        "AST": stats.get("AST", "—"),
        "TOS": stats.get("TO", "—"),
        "STL": stats.get("STL", "—"),
        "BLK": stats.get("BLK", "—"),
        "PF": stats.get("PF", "—"),
        "next_game": next_game,
    }


# ===================================================================
# International scraper  (Sofascore API)
# ===================================================================

def fetch_international_player(player_cfg: dict) -> dict | None:
    """
    Fetch the most recent game stats + next game for an international player
    using the Sofascore API.
    """
    player_id = player_cfg["sofascore_id"]
    team_id = player_cfg["sofascore_team_id"]

    # 1. Get recent events for the player
    events_url = SOFASCORE_PLAYER_EVENTS_URL.format(player_id=player_id)
    events_data = _get_json(events_url)
    if not events_data:
        logger.error("Could not fetch events for %s", player_cfg["name"])
        return None

    events = events_data.get("events", [])
    # Find the most recent finished game
    most_recent = None
    for ev in reversed(events):
        status = ev.get("status", {}).get("type", "")
        if status == "finished":
            most_recent = ev
            break

    if not most_recent:
        logger.warning("No recent finished game for %s", player_cfg["name"])
        return None

    event_id = most_recent["id"]
    home_team = most_recent.get("homeTeam", {})
    away_team = most_recent.get("awayTeam", {})
    home_score = most_recent.get("homeScore", {}).get("current", 0)
    away_score = most_recent.get("awayScore", {}).get("current", 0)
    start_ts = most_recent.get("startTimestamp", 0)
    game_date = datetime.fromtimestamp(start_ts, tz=timezone.utc).isoformat() if start_ts else ""

    # Determine opponent and home/away
    if str(home_team.get("id")) == str(team_id):
        opponent = away_team.get("name", "Unknown")
        at_vs = "vs"
        score = f"{home_score}-{away_score}"
        result = "Win" if home_score > away_score else "Loss"
    else:
        opponent = home_team.get("name", "Unknown")
        at_vs = "@"
        score = f"{away_score}-{home_score}"
        result = "Win" if away_score > home_score else "Loss"

    # 2. Get player statistics for that event
    stats_url = SOFASCORE_EVENT_STATS_URL.format(event_id=event_id, player_id=player_id)
    stats_data = _get_json(stats_url)
    if not stats_data:
        logger.warning("Could not fetch stats for %s event %s", player_cfg["name"], event_id)
        return None

    s = stats_data.get("statistics", {})

    minutes = s.get("secondsPlayed", 0) // 60
    fgm = s.get("fieldGoalsMade", 0)
    fga = s.get("fieldGoalAttempts", 0)
    tpm = s.get("threePointsMade", 0)
    tpa = s.get("threePointAttempts", 0)
    ftm = s.get("freeThrowsMade", 0)
    fta = s.get("freeThrowAttempts", 0)

    # 3. Get next game from team schedule
    next_url = SOFASCORE_TEAM_NEXT_URL.format(team_id=team_id)
    next_data = _get_json(next_url)
    next_game = None
    if next_data:
        next_events = next_data.get("events", [])
        if next_events:
            ne = next_events[0]
            ne_ts = ne.get("startTimestamp", 0)
            ne_home = ne.get("homeTeam", {})
            ne_away = ne.get("awayTeam", {})
            if str(ne_home.get("id")) == str(team_id):
                ne_opponent = ne_away.get("name", "Unknown")
                ne_at_vs = "vs"
            else:
                ne_opponent = ne_home.get("name", "Unknown")
                ne_at_vs = "@"
            next_game = {
                "date": datetime.fromtimestamp(ne_ts, tz=timezone.utc) if ne_ts else None,
                "opponent": ne_opponent,
                "at_vs": ne_at_vs,
            }

    return {
        "name": player_cfg["name"],
        "league": "International",
        "team": player_cfg["team_name"],
        "game_date": game_date,
        "score": score,
        "result": result,
        "at_vs": at_vs,
        "opponent": opponent,
        "MIN": str(minutes),
        "PTS": str(s.get("points", 0)),
        "FGS": f"{fgm}-{fga}",
        "3PT": f"{tpm}-{tpa}",
        "FTS": f"{ftm}-{fta}",
        "REB": str(s.get("rebounds", 0)),
        "AST": str(s.get("assists", 0)),
        "TOS": str(s.get("turnovers", 0)),
        "STL": str(s.get("steals", 0)),
        "BLK": str(s.get("blocks", 0)),
        "PF": str(s.get("personalFouls", 0)),
        "next_game": next_game,
    }
