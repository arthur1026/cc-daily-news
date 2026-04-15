# cc-daily-news

Daily news digest emailed to `arthurluchen@gmail.com`, driven by topics in [`topic.md`](topic.md).

## How it works

- `topic.md` — one topic per line (lines starting with `#` are comments).
- `send_news.py` — reads topics, pulls the top 5 stories per topic from Google News RSS, and emails an HTML + plain-text digest via Gmail SMTP.
- `.github/workflows/daily-news.yml` — runs the script every day at 13:00 UTC (also available as a manual `workflow_dispatch` trigger).

## Setup

1. Edit `topic.md` to list the topics you want.
2. Create a Gmail **App Password**: https://myaccount.google.com/apppasswords (requires 2FA enabled).
3. In this repo's **Settings → Secrets and variables → Actions**, add:
   - `GMAIL_USER` — the Gmail address you're sending from (can be your own).
   - `GMAIL_APP_PASSWORD` — the 16-character app password from step 2.
4. (Optional) Trigger a test run: **Actions → Daily News Digest → Run workflow**.

## Local testing

```bash
export GMAIL_USER=you@gmail.com
export GMAIL_APP_PASSWORD=xxxxxxxxxxxxxxxx
python3 send_news.py
```

## Customization

- Change the send time in `.github/workflows/daily-news.yml` (cron is UTC).
- Change `ITEMS_PER_TOPIC` or `RECIPIENT` in `send_news.py`.
