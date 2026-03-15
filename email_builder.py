"""
Build and send the UNLTD daily athlete stats email.
"""

import os
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

import pytz

logger = logging.getLogger(__name__)


def _format_next_game(next_game: dict | None) -> str:
    """Format next-game info like '3/15 (Saturday) @ Clippers'."""
    if not next_game or not next_game.get("date"):
        return "TBD"
    dt = next_game["date"]
    # Convert to US Eastern for display
    eastern = pytz.timezone("US/Eastern")
    if dt.tzinfo:
        dt = dt.astimezone(eastern)
    day_name = dt.strftime("%A")
    date_str = dt.strftime("%-m/%-d")
    at_vs = next_game.get("at_vs", "vs")
    opponent = next_game.get("opponent", "TBD")
    return f"{date_str} ({day_name}) {at_vs} {opponent}"


def _format_player_line(data: dict) -> str:
    """
    Format one player's stats into a single-line summary.

    Example output:
    Daniss Jenkins  Score: 131-129 (Loss) @ Jazz  MIN: 9  PTS: 6  FGS: 2-7
    3PT: 2-4  FTS: 0-0  REB: 0  AST: 2  TOS: 1  STL: 3  BLK: 0  PF: 2
    Next: 12/28 (Sunday) @ Clippers
    """
    at_vs = data.get("at_vs", "vs")
    opponent = data.get("opponent", "Unknown")
    score = data.get("score", "—")
    result = data.get("result", "—")
    next_str = _format_next_game(data.get("next_game"))

    return (
        f"{data['name']}  "
        f"Score: {score} ({result}) {at_vs} {opponent}  "
        f"MIN: {data['MIN']}  "
        f"PTS: {data['PTS']}  "
        f"FGS: {data['FGS']}  "
        f"3PT: {data['3PT']}  "
        f"FTS: {data['FTS']}  "
        f"REB: {data['REB']}  "
        f"AST: {data['AST']}  "
        f"TOS: {data['TOS']}  "
        f"STL: {data['STL']}  "
        f"BLK: {data['BLK']}  "
        f"PF: {data['PF']}  "
        f"Next: {next_str}"
    )


def build_email_body(
    nba_results: list[dict],
    gleague_results: list[dict],
    intl_results: list[dict],
) -> tuple[str, str]:
    """
    Build both plain-text and HTML email bodies.

    Returns (plain_text, html).
    """
    eastern = pytz.timezone("US/Eastern")
    now = datetime.now(eastern)
    date_header = now.strftime("%A, %B %-d, %Y")

    # ---- Plain text version ----
    lines = [f"UNLTD Athlete Stats Update – {date_header}", "=" * 60, ""]

    sections = [
        ("NBA", nba_results),
        ("G LEAGUE", gleague_results),
        ("INTERNATIONAL", intl_results),
    ]

    for title, results in sections:
        lines.append(f"--- {title} ---")
        lines.append("")
        if not results:
            lines.append("  No data available.")
            lines.append("")
            continue
        for data in results:
            if data is None:
                continue
            lines.append(_format_player_line(data))
            lines.append("")
        lines.append("")

    plain_text = "\n".join(lines)

    # ---- HTML version ----
    html_parts = [
        "<html><body style='font-family: Arial, sans-serif; color: #222; max-width: 800px; margin: auto;'>",
        f"<h2 style='color: #1a1a2e;'>UNLTD Athlete Stats Update</h2>",
        f"<p style='color: #666; margin-top: -10px;'>{date_header}</p>",
    ]

    for title, results in sections:
        html_parts.append(
            f"<h3 style='background: #1a1a2e; color: #fff; padding: 8px 14px; "
            f"border-radius: 4px; margin-top: 24px;'>{title}</h3>"
        )
        if not results:
            html_parts.append("<p style='color: #888;'>No data available.</p>")
            continue

        for data in results:
            if data is None:
                continue

            at_vs = data.get("at_vs", "vs")
            opponent = data.get("opponent", "Unknown")
            score = data.get("score", "—")
            result = data.get("result", "—")
            result_color = "#28a745" if result == "Win" else "#dc3545" if result == "Loss" else "#666"
            next_str = _format_next_game(data.get("next_game"))

            html_parts.append(
                f"<div style='background: #f8f9fa; border-left: 4px solid #1a1a2e; "
                f"padding: 12px 16px; margin: 10px 0; border-radius: 0 4px 4px 0;'>"
                f"<div style='font-size: 16px; font-weight: bold; margin-bottom: 6px;'>"
                f"{data['name']}"
                f"</div>"
                f"<div style='margin-bottom: 6px;'>"
                f"<span style='font-weight: bold;'>Score:</span> {score} "
                f"<span style='color: {result_color}; font-weight: bold;'>({result})</span> "
                f"{at_vs} {opponent}"
                f"</div>"
                f"<div style='font-family: monospace; font-size: 13px; line-height: 1.8;'>"
                f"<b>MIN:</b> {data['MIN']} &nbsp; "
                f"<b>PTS:</b> {data['PTS']} &nbsp; "
                f"<b>FGS:</b> {data['FGS']} &nbsp; "
                f"<b>3PT:</b> {data['3PT']} &nbsp; "
                f"<b>FTS:</b> {data['FTS']} &nbsp; "
                f"<b>REB:</b> {data['REB']} &nbsp; "
                f"<b>AST:</b> {data['AST']} &nbsp; "
                f"<b>TOS:</b> {data['TOS']} &nbsp; "
                f"<b>STL:</b> {data['STL']} &nbsp; "
                f"<b>BLK:</b> {data['BLK']} &nbsp; "
                f"<b>PF:</b> {data['PF']}"
                f"</div>"
                f"<div style='margin-top: 6px; color: #555;'>"
                f"<b>Next Game:</b> {next_str}"
                f"</div>"
                f"</div>"
            )

    html_parts.append(
        "<hr style='margin-top: 30px; border: none; border-top: 1px solid #ddd;'>"
        "<p style='color: #aaa; font-size: 11px;'>Automated by UNLTD Stats Bot</p>"
        "</body></html>"
    )
    html = "\n".join(html_parts)

    return plain_text, html


def send_email(plain_text: str, html: str) -> bool:
    """
    Send the stats email using SMTP credentials from environment variables.

    Required env vars:
      SMTP_SERVER, SMTP_PORT, SENDER_EMAIL, SENDER_PASSWORD, RECIPIENT_EMAILS
    """
    smtp_server = os.environ.get("SMTP_SERVER", "smtp.gmail.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    sender_email = os.environ.get("SENDER_EMAIL", "")
    sender_password = os.environ.get("SENDER_PASSWORD", "")
    recipients_raw = os.environ.get("RECIPIENT_EMAILS", "")

    if not sender_email or not sender_password or not recipients_raw:
        logger.error(
            "Missing email credentials. Set SENDER_EMAIL, SENDER_PASSWORD, "
            "and RECIPIENT_EMAILS environment variables."
        )
        return False

    recipients = [r.strip() for r in recipients_raw.split(",") if r.strip()]

    eastern = pytz.timezone("US/Eastern")
    now = datetime.now(eastern)
    subject = f"UNLTD Athlete Stats – {now.strftime('%m/%d/%Y')}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = ", ".join(recipients)

    msg.attach(MIMEText(plain_text, "plain"))
    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, recipients, msg.as_string())
        logger.info("Email sent to %s", recipients)
        return True
    except Exception:
        logger.exception("Failed to send email")
        return False
