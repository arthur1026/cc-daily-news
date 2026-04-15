#!/usr/bin/env python3
"""Fetch daily news for topics in topic.md and email a digest."""
import os
import re
import smtplib
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape
from xml.etree import ElementTree as ET

RECIPIENT = "arthurluchen@gmail.com"
TOPIC_FILE = "topic.md"
ITEMS_PER_TOPIC = 5
GNEWS_URL = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"


def read_topics(path: str) -> list[str]:
    topics: list[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^[-*]\s+(.+)$", line)
            if m:
                topics.append(m.group(1).strip())
    return topics


def fetch_news(topic: str) -> list[dict]:
    url = GNEWS_URL.format(q=urllib.parse.quote(topic))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    items = []
    for item in list(root.iterfind(".//item"))[:ITEMS_PER_TOPIC]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        source_el = item.find("source")
        source = source_el.text.strip() if source_el is not None and source_el.text else ""
        items.append({"title": title, "link": link, "pub": pub, "source": source})
    return items


def build_email(topics_news: dict[str, list[dict]]) -> tuple[str, str]:
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    subject = f"Daily News Digest - {date_str}"

    text_parts = [f"Daily News Digest - {date_str}\n"]
    html_parts = [
        "<html><body style='font-family:Arial,sans-serif;max-width:720px;margin:auto;'>",
        f"<h1 style='color:#222'>Daily News Digest</h1><p style='color:#666'>{date_str}</p>",
    ]

    for topic, items in topics_news.items():
        text_parts.append(f"\n=== {topic} ===")
        html_parts.append(
            f"<h2 style='border-bottom:1px solid #ddd;padding-bottom:4px'>{escape(topic)}</h2>"
        )
        if not items:
            text_parts.append("(no results)")
            html_parts.append("<p><i>No results.</i></p>")
            continue
        html_parts.append("<ul>")
        for it in items:
            meta_bits = [b for b in (it["source"], it["pub"]) if b]
            meta = " - ".join(meta_bits)
            text_parts.append(f"- {it['title']}")
            if meta:
                text_parts.append(f"  {meta}")
            text_parts.append(f"  {it['link']}")
            html_parts.append(
                f"<li><a href='{escape(it['link'])}'>{escape(it['title'])}</a>"
                + (f"<br><small style='color:#888'>{escape(meta)}</small>" if meta else "")
                + "</li>"
            )
        html_parts.append("</ul>")

    html_parts.append("</body></html>")
    return subject, ("\n".join(text_parts), "\n".join(html_parts))


def send_email(subject: str, bodies: tuple[str, str]) -> None:
    user = os.environ["GMAIL_USER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    text_body, html_body = bodies

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = RECIPIENT
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(user, password)
        server.sendmail(user, [RECIPIENT], msg.as_string())


def main() -> int:
    topics = read_topics(TOPIC_FILE)
    if not topics:
        print("No topics found in topic.md", file=sys.stderr)
        return 1
    print(f"Fetching news for {len(topics)} topic(s)...")
    results: dict[str, list[dict]] = {}
    for t in topics:
        try:
            results[t] = fetch_news(t)
            print(f"  {t}: {len(results[t])} items")
        except Exception as e:
            print(f"  {t}: error - {e}", file=sys.stderr)
            results[t] = []
    subject, bodies = build_email(results)
    send_email(subject, bodies)
    print(f"Sent digest to {RECIPIENT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
