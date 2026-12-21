"""Render profile.svg: name header + contributions, commits, visitors and streak. Stdlib only."""
import json, os, re, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOGIN = "KamalAraf"
ROOT = Path(__file__).resolve().parent.parent
# The README's hidden pixel counts visits; query_only reads the count without adding one.
VISITORS_URL = "https://visitor-badge.laobi.icu/badge?page_id=KamalAraf.KamalAraf&query_only=true"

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
        user = gql(token, {"login": LOGIN, "from": start.isoformat(), "to": end.isoformat()})
        cc = user["contributionsCollection"]
        commits += cc["totalCommitContributions"]
        total += cc["contributionCalendar"]["totalContributions"]
        for week in cc["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        start = end
    current, longest = streaks([days[k] for k in sorted(days)])
    badge = urllib.request.urlopen(urllib.request.Request(VISITORS_URL, headers={"User-Agent": "profile-stats"}), timeout=30).read().decode()
    visitors = int(re.findall(r">(\d+)</text>", badge)[-1])
    return {"commits": commits, "visitors": visitors, "total": total, "current": current, "longest": longest}


def render(s):
    fonts = (ROOT / "assets" / "fonts.css").read_text()
    n = lambda v: f"{v:,}"
    day = lambda v: "day" if v == 1 else "days"
    cols = [("Contributions", n(s["total"])), ("Commits", n(s["commits"])), ("Visitors", n(s["visitors"]))]
    # 4-column grid between x=56 and x=804; the streak column sits in a light red tile.
    stats = "".join(
        f'<text x="{56 + i * 187}" y="174" class="label">{label.upper()}</text>'
        f'<text x="{56 + i * 187}" y="222" class="num">{value}</text>'
        for i, (label, value) in enumerate(cols)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="272" viewBox="0 0 860 272">
<title>Kafff_ (Kamal Araf)</title>
<style>{fonts}
.label{{font:500 11px 'Sans',sans-serif;letter-spacing:1.8px;fill:#8A837A}}
.num{{font:420 40px 'SansNum',sans-serif;fill:#1C1A17;letter-spacing:-0.5px;font-variant-numeric:lining-nums tabular-nums}}
.unit{{font:500 13px 'Sans',sans-serif;letter-spacing:0.4px}}
</style>
<rect x="0.5" y="0.5" width="859" height="271" rx="18" fill="#F7F3EC" stroke="#E6DED2"/>
<text x="56" y="94" style="font:60px 'Serif',serif;fill:#1C1A17">Kafff_<tspan dx="16" style="font-size:32px;fill:#8A837A">(Kamal Araf)</tspan></text>
<line x1="56" y1="128" x2="804" y2="128" stroke="#E6DED2"/>
{stats}
<rect x="597" y="148" width="207" height="96" rx="14" fill="#F8E5E1"/>
<text x="617" y="174" class="label" style="fill:#B0574B">STREAK · BEST {s["longest"]}</text>
<text x="617" y="222" class="num" style="fill:#7E2F25">{s["current"]}<tspan dx="8" class="unit" style="fill:#B0574B">{day(s["current"]).upper()}</tspan></text>
</svg>
"""


if __name__ == "__main__":
    (ROOT / "profile.svg").write_text(render(fetch(os.environ["GH_TOKEN"])), encoding="utf-8")
    print("profile.svg updated")
