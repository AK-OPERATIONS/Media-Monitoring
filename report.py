"""Weekly media monitoring report using the Exa search API.

Searches news from the past 7 days for each query below and writes a
Markdown report to reports/YYYY-MM-DD.md. The path is also printed so the
GitHub Actions workflow can pick it up.
"""
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone

# ---- EDIT THESE: one entry per topic you want to monitor -------------------
QUERIES = [
    "AK-Operations",                       # your company / brand
    "private equity news",                 # industry
    "Ethiopia economy investment",         # market of interest
]
RESULTS_PER_QUERY = 10
LOOKBACK_DAYS = 7
# ----------------------------------------------------------------------------

API_URL = "https://api.exa.ai/search"
API_KEY = os.environ["EXA_API_KEY"]


def search(query: str, since: str) -> list[dict]:
    body = {
        "query": query,
        "type": "auto",
        "category": "news",
        "numResults": RESULTS_PER_QUERY,
        "startPublishedDate": since,
        "contents": {"summary": True},
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode(),
        headers={"x-api-key": API_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp).get("results", [])


def main() -> None:
    now = datetime.now(timezone.utc)
    since = (now - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%dT00:00:00.000Z")
    today = now.strftime("%Y-%m-%d")

    lines = [f"# Media Monitoring Report: week ending {today}", ""]
    for query in QUERIES:
        lines += [f"## {query}", ""]
        try:
            results = search(query, since)
        except Exception as e:  # keep going if one query fails
            lines += [f"_Search failed: {e}_", ""]
            continue
        if not results:
            lines += ["_No new coverage this week._", ""]
            continue
        for r in results:
            title = r.get("title") or r.get("url")
            date = (r.get("publishedDate") or "")[:10]
            lines.append(f"- **[{title}]({r['url']})** {date}")
            if r.get("summary"):
                lines.append(f"  {r['summary'].strip()}")
        lines.append("")

    os.makedirs("reports", exist_ok=True)
    path = f"reports/{today}.md"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(path)


if __name__ == "__main__":
    main()
