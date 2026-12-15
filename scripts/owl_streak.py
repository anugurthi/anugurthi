"""Draw the on-call owl card from GitHub contribution data (standard library only)."""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

QUERY = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
contributionsCollection(from:$from,to:$to){contributionCalendar{
weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(login, token, start, end):
    body = {"query": QUERY, "variables": {
        "login": login, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"}}
    request = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps(body).encode(),
        {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if "errors" in data:
        sys.exit(f"GitHub API error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {date.fromisoformat(d["date"]): d["contributionCount"]
            for w in weeks for d in w["contributionDays"]}


def streak(days, today):
    # A day that is not over yet does not break the streak.
    day = today if days.get(today) else today - timedelta(days=1)
    count = 0
    while days.get(day):
        count += 1
        day -= timedelta(days=1)
    return count


def render(current, last_year):
    """current=None draws the card shown before the first scheduled run."""
    if current is None:
        status = "The streak appears after the first workflow run."
        eyes = ('<g fill="#081B3A"><circle cx="112" cy="112" r="13"/>'
                '<circle cx="168" cy="112" r="13"/></g>')
    elif current == 0:
        status = "Zzz… the owl is off call. One commit wakes it."
        eyes = ('<path d="M92 112q18 16 36 0M152 112q18 16 36 0" stroke="#081B3A" '
                'stroke-width="6" fill="none" stroke-linecap="round"/>')
    else:
        status = ("On a roll. The owl is thrilled." if current >= 7
                  else "The owl is awake and watching the pipeline.")
        eyes = ('<g fill="#081B3A"><circle cx="112" cy="112" r="13"/><circle cx="168" cy="112" r="13"/></g>'
                '<g fill="#FFFFFF"><circle cx="117" cy="107" r="4"/><circle cx="173" cy="107" r="4"/></g>')
    font = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    if current is None:
        label = "Contribution streak: waiting for the first workflow run."
        number, total = "–", "Updated daily by GitHub Actions"
    else:
        label = f"Current contribution streak in days: {current}. {last_year} contributions in the last year."
        number, total = current, f"{last_year} contributions in the last year"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 270" width="1200" height="270" role="img" aria-label="{label}" font-family="{font}">
<rect width="1200" height="270" rx="20" fill="#081B3A"/>
<path d="M82 62L92 20L128 52ZM198 62L188 20L152 52Z" fill="#2F81D6"/>
<ellipse cx="140" cy="142" rx="84" ry="100" fill="#2F81D6"/>
<ellipse cx="140" cy="182" rx="50" ry="54" fill="#BFE0FF"/>
<path d="M62 130q-26 66 22 90q-8-48-4-86ZM218 130q26 66-22 90q8-48 4-86Z" fill="#1F63AD"/>
<circle cx="112" cy="112" r="30" fill="#FFFFFF"/><circle cx="168" cy="112" r="30" fill="#FFFFFF"/>
{eyes}
<path d="M128 138h24l-12 20Z" fill="#FFB84D"/>
<path d="M106 240l8-12 8 12M158 240l8-12 8 12" stroke="#FFB84D" stroke-width="6" fill="none" stroke-linecap="round"/>
<text x="290" y="72" font-size="28" font-weight="700" fill="#FFFFFF">On-call owl</text>
<text x="290" y="160" font-size="76" font-weight="700" fill="#6CB8FF">{number}<tspan font-size="30" fill="#FFFFFF"> day streak</tspan></text>
<text x="290" y="205" font-size="22" fill="#C7DDF5">{status}</text>
<text x="290" y="238" font-size="20" fill="#9FB8D9">{total}</text>
</svg>
'''


def main():
    login, token = os.environ["GITHUB_LOGIN"], os.environ["GITHUB_TOKEN"]
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=364)
    days = fetch(login, token, start, today)
    last_year = sum(days.values())
    # Look further back while the streak reaches the oldest day fetched.
    while streak(days, today) >= (today - start).days:
        end, start = start - timedelta(days=1), start - timedelta(days=365)
        days.update(fetch(login, token, start, end))
    out = sys.argv[1] if len(sys.argv) > 1 else "assets/owl-streak.svg"
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(streak(days, today), last_year))


if __name__ == "__main__":
    main()
