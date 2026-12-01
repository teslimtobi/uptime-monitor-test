# Uptime monitor (TEST)

Checks a list of websites every 15 minutes with GitHub Actions and posts an alert in Microsoft Teams if any site is down.

**Status: test.** It only watches public test addresses. No real Appnable site is monitored yet.

## How it works

1. `.github/workflows/uptime.yml` runs every 15 minutes (and on demand with **Run workflow**).
2. `monitor/check.py` reads `monitor/sites.json` and requests each address.
3. A site counts as **down** if it doesn't answer within 10 seconds, returns an error status (anything other than 2xx or 3xx), or takes longer than 10 seconds.
4. If any site is down, it posts one alert card to Teams and marks the run as failed (red).

## Test sites

| Name | Address | Expected |
| --- | --- | --- |
| Example test site | https://example.com | Up |
| httpbin OK (test) | https://httpbin.org/status/200 | Up |
| Simulated outage (test) | https://httpbin.org/status/503 | Down (deliberate, to test alerts) |

Remove the simulated outage once the alert has been confirmed.

## Setup

1. In Teams, open **Workflows** and create **"Post to a channel when a webhook request is received"** for the alert channel. Copy the webhook link.
2. In this repository: **Settings → Secrets and variables → Actions → New repository secret**. Name it `TEAMS_WEBHOOK_URL` and paste the link.
3. Go to **Actions → Uptime check → Run workflow** to test.

## Adding or removing a site

Edit `monitor/sites.json`. Each site needs a `name` and a `url`.

## Not yet included

Recovery ("back up") messages and reminder limits for long outages are planned for a later version.
