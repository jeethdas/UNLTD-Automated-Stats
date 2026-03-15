# UNLTD Automated Athlete Stats

Automated daily email system that sends UNLTD athlete stats to the co-founders (Nick & Derek). Covers all UNLTD clients across the NBA, G League, and International leagues.

## What It Does

Every day at **10:00 AM Eastern**, this system:

1. Fetches the **most recent game stats** for each athlete (MIN, PTS, FGS, 3PT, FTS, REB, AST, TOS, STL, BLK, PF)
2. Includes the **game result** (score + Win/Loss)
3. Shows the **next scheduled game** (date + opponent)
4. Sends a formatted email to all configured recipients

### Example Output

```
Daniss Jenkins  Score: 131-129 (Loss) @ Jazz  MIN: 9  PTS: 6  FGS: 2-7
3PT: 2-4  FTS: 0-0  REB: 0  AST: 2  TOS: 1  STL: 3  BLK: 0  PF: 2
Next: 12/28 (Sunday) @ Clippers
```

## Data Sources

| League        | Source        | Method          |
|---------------|---------------|-----------------|
| NBA           | ESPN API      | Player gamelog  |
| G League      | ESPN API      | Team boxscores  |
| International | Sofascore API | Player events   |

## Current Roster

**NBA:** Naji Marshall (DAL), Julian Champagnie (SA), Tyrese Martin (PHI), Daniss Jenkins (DET)

**G League:** James Bouknight (MXC), Daniel Batcho (SLC), Jamal Mashburn Jr (LIN), Malaki Branham (CLC), D'Moi Hodge (TEX), Johnny O'Neil (BIR)

**International:** Bryant Crawford (Bursaspor), RaiQuan Gray (AEK Athens), Jamorko Pickett (Fighting Eagles Nagoya), Prentiss Hubb (Derthona Basket), Justin Lewis (Limoges CSP)

To add or remove players, edit `config.py`.

## Setup

### 1. Prerequisites

- Python 3.11+
- A Gmail account with an [App Password](https://support.google.com/accounts/answer/185833)

### 2. Gmail App Password Setup

1. Go to your Google Account → Security → 2-Step Verification (enable if not already)
2. Under 2-Step Verification, scroll to **App passwords**
3. Create a new app password (select "Mail" and your device)
4. Copy the 16-character password — this is your `SENDER_PASSWORD`

### 3. Local Testing

```bash
pip install -r requirements.txt

# Dry run (prints email to console, no email sent)
python main.py --dry-run

# Send for real (requires env vars)
export SENDER_EMAIL="your-email@gmail.com"
export SENDER_PASSWORD="your-app-password"
export RECIPIENT_EMAILS="nick@example.com,derek@example.com"
python main.py
```

### 4. Automated Daily Emails (GitHub Actions)

The repo includes a GitHub Actions workflow (`.github/workflows/daily_stats.yml`) that runs automatically every day at 10 AM Eastern.

**To activate it:**

1. Push this repo to GitHub
2. Go to **Settings → Secrets and variables → Actions**
3. Add these **Repository Secrets**:

| Secret Name        | Value                                       |
|--------------------|---------------------------------------------|
| `SMTP_SERVER`      | `smtp.gmail.com`                            |
| `SMTP_PORT`        | `587`                                       |
| `SENDER_EMAIL`     | Your Gmail address                          |
| `SENDER_PASSWORD`  | Your Gmail App Password                     |
| `RECIPIENT_EMAILS` | Comma-separated emails (e.g. `nick@x.com,derek@x.com`) |

4. The workflow will run daily on schedule, or you can trigger it manually from the **Actions** tab → **Daily Athlete Stats Email** → **Run workflow**

## File Structure

```
├── config.py          # Player rosters and IDs (edit to add/remove players)
├── scrapers.py        # Data fetching from ESPN and Sofascore APIs
├── email_builder.py   # Email formatting (plain text + HTML) and sending
├── main.py            # Entry point — orchestrates fetch → format → send
├── requirements.txt   # Python dependencies
├── .env.example       # Template for local environment variables
└── .github/workflows/
    └── daily_stats.yml  # GitHub Actions schedule (daily at 10 AM ET)
```

## Maintenance

This system is designed to require **minimal maintenance**:

- **No web scraping** — uses official APIs (ESPN + Sofascore) that don't require browser automation
- **No database** — stateless; fetches fresh data each run
- **No server** — runs via GitHub Actions (free tier)
- **Player changes** — just edit `config.py` with the new player's ESPN or Sofascore ID

### Finding Player IDs

**ESPN (NBA/G League):** Search `https://site.web.api.espn.com/apis/common/v3/search?query=PLAYER+NAME&type=player` — the `id` field is what you need.

**Sofascore (International):** Search `https://api.sofascore.com/api/v1/search/players?q=PLAYER+NAME` — look for the basketball result and use the `entity.id` and `entity.team.id`.
