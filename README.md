# cc-daily-news

Daily email digest of news headlines for topics you care about.

## How it works

1. List your topics in [`topic.md`](./topic.md), one per line (bullets OK).
2. A GitHub Actions workflow runs daily at **13:00 UTC** (~9am ET / 6am PT).
3. For each topic, it fetches the Google News RSS feed and builds an HTML digest.
4. The digest is emailed to `arthurluchen@gmail.com` via Gmail SMTP.

## One-time setup: Gmail App Password

The workflow needs a Gmail App Password to authenticate with SMTP.

1. Enable 2-Step Verification on the Gmail account you want to send from:
   <https://myaccount.google.com/security>
2. Create an App Password: <https://myaccount.google.com/apppasswords>
   (select "Mail" / "Other", name it `cc-daily-news`).
3. In this GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `GMAIL_USER` — the sending Gmail address (e.g. `you@gmail.com`)
   - `GMAIL_APP_PASSWORD` — the 16-character app password from step 2

> Note: the sender and recipient can be the same address (sending to yourself).

## Running manually

In the **Actions** tab, pick **Daily News Digest** → **Run workflow** to test immediately.

## Changing topics

Edit [`topic.md`](./topic.md) and push. The next run picks up the new list.

## Files

- `topic.md` — your topic list
- `scripts/send_daily_news.py` — fetch + email script (stdlib only, no deps)
- `.github/workflows/daily-news.yml` — daily cron + manual trigger
