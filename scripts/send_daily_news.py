"""Fetch Google News for each topic in topic.md and email a digest via Gmail SMTP.

Environment variables (required):
  GMAIL_USER           -- sender Gmail address
  GMAIL_APP_PASSWORD   -- Gmail App Password (https://myaccount.google.com/apppasswords)
  RECIPIENT_EMAIL      -- where to send the digest

Optional:
  TOPIC_FILE           -- path to topics file (default: topic.md)
  MAX_ITEMS_PER_TOPIC  -- max headlines per topic (default: 5)
"""

from __future__ import annotations

import os
import re
import smtplib
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape, unescape
from xml.etree import ElementTree as ET


GOOGLE_NEWS_RSS = "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"


def read_topics(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    topics: list[str] = []
    bullet_re = re.compile(r"^\s*([-*+]|\d+\.)\s+(.*\S)\s*$")
    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = bullet_re.match(raw)
        if m:
            topics.append(m.group(2))
    return topics


def fetch_news(topic: str, max_items: int) -> list[dict]:
    url = GOOGLE_NEWS_RSS.format(query=urllib.parse.quote(topic))
    req = urllib.request.Request(url, headers={"User-Agent": "cc-daily-news/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    items = []
    for item in root.findall("./channel/item")[:max_items]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        source = item.find("source")
        source_text = (source.text or "").strip() if source is not None else ""
        pub_date = (item.findtext("pubDate") or "").strip()
        items.append({
            "title": unescape(title),
            "link": link,
            "source": source_text,
            "pub_date": pub_date,
        })
    return items


def render_html(topic_items: list[tuple[str, list[dict]]], date_str: str) -> str:
    parts = [
        "<html><body style='font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;"
        "max-width:680px;margin:0 auto;padding:16px;color:#111;'>",
        f"<h1 style='font-size:22px;margin:0 0 4px 0;'>Daily News Digest</h1>",
        f"<p style='color:#666;margin:0 0 24px 0;'>{escape(date_str)}</p>",
    ]
    for topic, items in topic_items:
        parts.append(
            f"<h2 style='font-size:17px;border-bottom:1px solid #eee;"
            f"padding-bottom:4px;margin-top:24px;'>{escape(topic)}</h2>"
        )
        if not items:
            parts.append("<p style='color:#999;'>No results.</p>")
            continue
        parts.append("<ul style='padding-left:18px;line-height:1.5;'>")
        for it in items:
            src = f" <span style='color:#888;font-size:12px;'>— {escape(it['source'])}</span>" if it["source"] else ""
            parts.append(
                f"<li><a href='{escape(it['link'])}' "
                f"style='color:#0b5fff;text-decoration:none;'>{escape(it['title'])}</a>{src}</li>"
            )
        parts.append("</ul>")
    parts.append(
        "<hr style='border:none;border-top:1px solid #eee;margin-top:32px;'>"
        "<p style='color:#999;font-size:12px;'>Sent by cc-daily-news. "
        "Edit <code>topic.md</code> to change topics.</p>"
        "</body></html>"
    )
    return "".join(parts)


def render_text(topic_items: list[tuple[str, list[dict]]], date_str: str) -> str:
    lines = [f"Daily News Digest — {date_str}", ""]
    for topic, items in topic_items:
        lines.append(f"## {topic}")
        if not items:
            lines.append("  (no results)")
        for it in items:
            src = f" — {it['source']}" if it["source"] else ""
            lines.append(f"  - {it['title']}{src}")
            lines.append(f"    {it['link']}")
        lines.append("")
    return "\n".join(lines)


def send_email(subject: str, html_body: str, text_body: str,
               sender: str, password: str, recipient: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.send_message(msg)


def main() -> int:
    sender = os.environ.get("GMAIL_USER")
    password = os.environ.get("GMAIL_APP_PASSWORD")
    recipient = os.environ.get("RECIPIENT_EMAIL")
    topic_file = os.environ.get("TOPIC_FILE", "topic.md")
    max_items = int(os.environ.get("MAX_ITEMS_PER_TOPIC", "5"))

    missing = [n for n, v in [
        ("GMAIL_USER", sender),
        ("GMAIL_APP_PASSWORD", password),
        ("RECIPIENT_EMAIL", recipient),
    ] if not v]
    if missing:
        print(f"ERROR: missing required env vars: {', '.join(missing)}", file=sys.stderr)
        return 1

    if not os.path.exists(topic_file):
        print(f"ERROR: topic file not found: {topic_file}", file=sys.stderr)
        return 1

    topics = read_topics(topic_file)
    if not topics:
        print(f"ERROR: no topics found in {topic_file}", file=sys.stderr)
        return 1

    print(f"Fetching news for {len(topics)} topic(s): {topics}")
    topic_items: list[tuple[str, list[dict]]] = []
    for topic in topics:
        try:
            items = fetch_news(topic, max_items)
        except Exception as e:  # noqa: BLE001
            print(f"WARN: failed to fetch '{topic}': {e}", file=sys.stderr)
            items = []
        topic_items.append((topic, items))

    date_str = datetime.now(timezone.utc).strftime("%A, %B %d, %Y (UTC)")
    subject = f"Daily News Digest — {datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    html_body = render_html(topic_items, date_str)
    text_body = render_text(topic_items, date_str)

    send_email(subject, html_body, text_body, sender, password, recipient)
    print(f"Sent digest to {recipient}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
