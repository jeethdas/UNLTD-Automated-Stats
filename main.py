#!/usr/bin/env python3
"""
UNLTD Automated Stats – main entry point.

Fetches the most recent game stats for every UNLTD athlete across NBA,
G League, and International leagues, then emails a formatted summary
to the UNLTD co-founders.

Usage:
    python main.py              # Fetch stats and send email
    python main.py --dry-run    # Fetch stats and print to console (no email)
"""

import argparse
import logging
import sys

from config import NBA_PLAYERS, G_LEAGUE_PLAYERS, INTERNATIONAL_PLAYERS
from scrapers import fetch_nba_player, fetch_gleague_player, fetch_international_player
from email_builder import build_email_body, send_email

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="UNLTD Automated Athlete Stats Email")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the email to stdout instead of sending it.",
    )
    args = parser.parse_args()

    # ---- Fetch NBA stats ----
    logger.info("Fetching NBA player stats …")
    nba_results = []
    for player in NBA_PLAYERS:
        logger.info("  → %s", player["name"])
        result = fetch_nba_player(player)
        nba_results.append(result)

    # ---- Fetch G League stats ----
    logger.info("Fetching G League player stats …")
    gleague_results = []
    for player in G_LEAGUE_PLAYERS:
        logger.info("  → %s", player["name"])
        result = fetch_gleague_player(player)
        gleague_results.append(result)

    # ---- Fetch International stats ----
    logger.info("Fetching International player stats …")
    intl_results = []
    for player in INTERNATIONAL_PLAYERS:
        logger.info("  → %s", player["name"])
        result = fetch_international_player(player)
        intl_results.append(result)

    # ---- Build email ----
    plain_text, html = build_email_body(nba_results, gleague_results, intl_results)

    if args.dry_run:
        print("\n" + "=" * 70)
        print("DRY RUN – Email content below (plain text version):")
        print("=" * 70 + "\n")
        print(plain_text)
        print("=" * 70)
        print("Done. No email was sent.")
        return

    # ---- Send email ----
    success = send_email(plain_text, html)
    if success:
        logger.info("Stats email sent successfully.")
    else:
        logger.error("Failed to send stats email.")
        sys.exit(1)


if __name__ == "__main__":
    main()
