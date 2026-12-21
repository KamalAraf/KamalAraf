"""Write stats.json (contributions, commits, streaks) for the live card in api/card.js. Stdlib only."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOGIN = "KamalAraf"
ROOT = Path(__file__).resolve().parent.parent

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  createdAt
  contributionsCollection(from:$from,to:$to){totalCommitContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def gql(token, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"},
    )
    body = json.load(urllib.request.urlopen(req, timeout=30))
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]["user"]


def streaks(counts):
    """counts: daily contributions, oldest first, last item = today. Today at 0 doesn't break the streak yet."""
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    days = counts[:-1] if counts and not counts[-1] else counts
    current = 0
    for c in reversed(days):
        if not c:
            break
        current += 1
    return current, longest


assert streaks([1, 1, 0, 1, 1, 1]) == (3, 3)
assert streaks([1, 1, 1, 0, 1, 0]) == (1, 3)
assert streaks([0, 1, 0, 0]) == (0, 1)
assert streaks([]) == (0, 0)


def fetch(token):
    now = datetime.now(timezone.utc)
    start = datetime.fromisoformat(gql(token, {"login": LOGIN, "from": now.isoformat(), "to": now.isoformat()})["createdAt"].replace("Z", "+00:00"))
    commits = total = 0
    days = {}
    while start < now:  # the API returns at most one year per call
        end = min(start + timedelta(days=365), now)
        cc = gql(token, {"login": LOGIN, "from": start.isoformat(), "to": end.isoformat()})["contributionsCollection"]
        commits += cc["totalCommitContributions"]
        total += cc["contributionCalendar"]["totalContributions"]
        for week in cc["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        start = end
    current, longest = streaks([days[k] for k in sorted(days)])
    return {"total": total, "commits": commits, "current": current, "longest": longest}


if __name__ == "__main__":
    (ROOT / "stats.json").write_text(json.dumps(fetch(os.environ["GH_TOKEN"]), indent=2) + "\n", encoding="utf-8")
    print("stats.json updated")
