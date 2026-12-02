"""Uptime check: tests each site in sites.json and alerts Teams if any is down.

Down means: no answer within TIMEOUT seconds, an error status (not 2xx/3xx),
or a response slower than SLOW_LIMIT seconds.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

TIMEOUT = 10        # seconds to wait for an answer
SLOW_LIMIT = 10     # seconds; slower than this counts as down
SITES_FILE = Path(__file__).parent / "sites.json"
LAGOS = timezone(timedelta(hours=1))


def check(site):
    """Return (ok, detail) for one site."""
    request = urllib.request.Request(site["url"], headers={"User-Agent": "appnable-uptime-monitor"})
    start = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    except Exception as error:  # timeout, DNS failure, connection refused, etc.
        return False, f"No answer ({type(error).__name__}: {error})"
    seconds = time.monotonic() - start
    if not 200 <= status < 400:
        return False, f"Status {status} ({seconds:.1f} s)"
    if seconds > SLOW_LIMIT:
        return False, f"Too slow: {seconds:.1f} s (limit {SLOW_LIMIT} s)"
    return True, f"Status {status} ({seconds:.1f} s)"


def alert_teams(failures):
    """Post one Adaptive Card listing every site that is down."""
    webhook = os.environ.get("TEAMS_WEBHOOK_URL")
    if not webhook:
        print("TEAMS_WEBHOOK_URL is not set, so no Teams alert was sent.")
        return
    checked = datetime.now(LAGOS).strftime("%d %b %Y, %H:%M (Lagos time)")
    run_url = ""
    if os.environ.get("GITHUB_RUN_ID"):
        run_url = f"{os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    body = [{"type": "TextBlock", "size": "Large", "weight": "Bolder", "text": "\u26a0\ufe0f Uptime alert (TEST)"}]
    for site, detail in failures:
        body.append({"type": "TextBlock", "wrap": True, "text": f"**{site['name']}** is down\n\n{site['url']}\n\n{detail}"})
    body.append({"type": "TextBlock", "isSubtle": True, "wrap": True, "text": f"Checked: {checked}"})
    card = {
        "type": "message",
        "attachments": [{
            "contentType": "application/vnd.microsoft.card.adaptive",
            "content": {
                "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                "type": "AdaptiveCard",
                "version": "1.4",
                "body": body,
                "actions": [{"type": "Action.OpenUrl", "title": "View run details", "url": run_url}] if run_url else [],
            },
        }],
    }
    request = urllib.request.Request(webhook, data=json.dumps(card).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        print(f"Teams alert sent (status {response.status}).")


def write_summary(results):
    """Show a results table on the GitHub run's Summary page."""
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_file:
        return
    lines = ["## Uptime check results", "", "| Site | Address | Result | Details |", "| --- | --- | --- | --- |"]
    for site, ok, detail in results:
        lines.append(f"| {site['name']} | {site['url']} | {'UP' if ok else 'DOWN'} | {detail} |")
    with open(summary_file, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    sites = json.loads(SITES_FILE.read_text())
    failures = []
    results = []
    for site in sites:
        ok, detail = check(site)
        print(f"{'UP  ' if ok else 'DOWN'} {site['name']}: {detail}")
        results.append((site, ok, detail))
        if not ok:
            failures.append((site, detail))
    write_summary(results)
    if failures:
        alert_teams(failures)
        sys.exit(1)  # marks the GitHub run as failed, so it's easy to spot
    print("All sites are up.")


if __name__ == "__main__":
    main()
