"""
Configuration for UNLTD Automated Stats Email System.

All player rosters, ESPN IDs, Sofascore IDs, and team mappings are defined here.
To add/remove players, simply edit the lists below.
"""

# ------------------------------------------------------------------
# Email configuration (set via environment variables for security)
# ------------------------------------------------------------------
# SMTP_SERVER      – e.g. "smtp.gmail.com"
# SMTP_PORT        – e.g. 587
# SENDER_EMAIL     – the Gmail (or other) address that sends the email
# SENDER_PASSWORD  – Gmail App Password (NOT your regular password)
# RECIPIENT_EMAILS – comma-separated list, e.g. "nick@example.com,derek@example.com"

# ------------------------------------------------------------------
# NBA Players – use ESPN gamelog API
# ------------------------------------------------------------------
# Each entry: {name, espn_id, team_name, espn_team_id, team_abbr}
NBA_PLAYERS = [
    {
        "name": "Naji Marshall",
        "espn_id": 4278594,
        "team_name": "Mavericks",
        "espn_team_id": 6,
        "team_abbr": "DAL",
    },
    {
        "name": "Julian Champagnie",
        "espn_id": 4592479,
        "team_name": "Spurs",
        "espn_team_id": 24,
        "team_abbr": "SA",
    },
    {
        "name": "Tyrese Martin",
        "espn_id": 4397179,
        "team_name": "76ers",
        "espn_team_id": 20,
        "team_abbr": "PHI",
    },
    {
        "name": "Daniss Jenkins",
        "espn_id": 5107199,
        "team_name": "Pistons",
        "espn_team_id": 8,
        "team_abbr": "DET",
    },
]

# ------------------------------------------------------------------
# G League Players – use ESPN boxscore (summary) API
# ------------------------------------------------------------------
# Each entry: {name, espn_id, team_name, espn_team_id, team_abbr}
G_LEAGUE_PLAYERS = [
    {
        "name": "James Bouknight",
        "espn_id": 4431712,
        "team_name": "Mexico City Capitanes",
        "espn_team_id": 124612,
        "team_abbr": "MXC",
    },
    {
        "name": "Daniel Batcho",
        "espn_id": 4683631,
        "team_name": "Salt Lake City Stars",
        "espn_team_id": 19,
        "team_abbr": "SLC",
    },
    {
        "name": "Jamal Mashburn Jr",
        "espn_id": 4432408,
        "team_name": "Long Island Nets",
        "espn_team_id": 12,
        "team_abbr": "LIN",
    },
    {
        "name": "Malaki Branham",
        "espn_id": 4565201,
        "team_name": "Cleveland Charge",
        "espn_team_id": 3,
        "team_abbr": "CLC",
    },
    {
        "name": "D'Moi Hodge",
        "espn_id": 4702702,
        "team_name": "Texas Legends",
        "espn_team_id": 24,
        "team_abbr": "TEX",
    },
    {
        "name": "Johnny O'Neil",
        "espn_id": 4702481,
        "team_name": "Birmingham Squadron",
        "espn_team_id": 6,
        "team_abbr": "BIR",
    },
]

# ------------------------------------------------------------------
# International Players – use Sofascore API
# ------------------------------------------------------------------
# Each entry: {name, sofascore_id, team_name, sofascore_team_id}
INTERNATIONAL_PLAYERS = [
    {
        "name": "Bryant Crawford",
        "sofascore_id": 1201477,
        "team_name": "Bursaspor Basketbol",
        "sofascore_team_id": 253781,
    },
    {
        "name": "RaiQuan Gray",
        "sofascore_id": 1133999,
        "team_name": "AEK Athens",
        "sofascore_team_id": 3502,
    },
    {
        "name": "Jamorko Pickett",
        "sofascore_id": 1133826,
        "team_name": "Fighting Eagles Nagoya",
        "sofascore_team_id": 233095,
    },
    {
        "name": "Prentiss Hubb",
        "sofascore_id": 1179458,
        "team_name": "Derthona Basket",
        "sofascore_team_id": 174558,
    },
    {
        "name": "Justin Lewis",
        "sofascore_id": 1179060,
        "team_name": "Limoges CSP",
        "sofascore_team_id": 44238,
    },
]
