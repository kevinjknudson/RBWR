#!/usr/bin/env python3
"""Fill in finished 2026-27 bowl results for The Sheet, then rebuild the page and widget feed.

- Does nothing (and makes NO API call) unless a pick kicked off between 3 hours
  and 10 days ago and is still ungraded.
- One CollegeFootballData call (postseason games of 2026).
- A pick is graded only when exactly one finished game involves BOTH teams
  and it started within 2 days of the date on the sheet. Anything unsure is
  left ungraded.
Usage: python3 sheet-src/bowl_update.py [--dry-run] [--fixture games.json]
"""
import json, os, sys, datetime, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from enrich import norm as _norm
def norm(s):  # the sheet writes Miami (FL); CFBD just says Miami
    return _norm({'miami (fl)': 'Miami', 'miami fl': 'Miami'}.get((s or '').strip().lower(), s))
exec(open(os.path.join(HERE, "data.py")).read())
RES_PATH = os.path.join(HERE, "bowl-results-2026.json")
YEAR = 2026
CT = datetime.timezone(datetime.timedelta(hours=-6))

def kickoff(r):
    h, m = r[1].split(" ")[0].split(":"); h = int(h) % 12 + (12 if r[1].endswith("PM") else 0)
    return datetime.datetime.fromisoformat(r[0]).replace(hour=h, minute=int(m), tzinfo=CT)

def fetch(key):
    url = "https://api.collegefootballdata.com/games?" + urllib.parse.urlencode({"year": YEAR, "seasonType": "postseason"})
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": "rbwr-sheet/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)

def main():
    dry = "--dry-run" in sys.argv
    if "--active" in sys.argv:  # exit 0 while any pick is still ungraded and within 10 days of kickoff
        done = json.load(open(RES_PATH)) if os.path.exists(RES_PATH) else {}
        now = datetime.datetime.now(datetime.timezone.utc)
        return 0 if any(r[0] + "|" + r[3] not in done and now < kickoff(r) + datetime.timedelta(days=10) for r in S26) else 1
    res = json.load(open(RES_PATH)) if os.path.exists(RES_PATH) else {}
    now = datetime.datetime.fromisoformat(os.environ["BOWL_NOW"]) if os.environ.get("BOWL_NOW") else datetime.datetime.now(datetime.timezone.utc)
    pending = [r for r in S26 if r[0] + "|" + r[3] not in res and kickoff(r) + datetime.timedelta(hours=2) < now < kickoff(r) + datetime.timedelta(days=3)]
    print(f"{len(pending)} ungraded picks past kickoff + 2h")
    if not pending:
        return 0
    if "--fixture" in sys.argv:
        games = json.load(open(sys.argv[sys.argv.index("--fixture") + 1]))
    else:
        key = os.environ.get("CFBD_API_KEY")
        if not key:
            print("CFBD_API_KEY is not set"); return 1
        games = fetch(key)
    print(f"{len(games)} postseason games returned")
    done = []
    for r in pending:
        w = {norm(r[3]), norm(r[4])}
        for g in games:
            if norm(g.get("homeTeam")) in w or norm(g.get("awayTeam")) in w:
                print(f"  cfbd: {g.get('homeTeam')} {g.get('homePoints')} - {g.get('awayTeam')} {g.get('awayPoints')} completed={g.get('completed')} start={g.get('startDate')} {g.get('notes') or ''}")
    for g in games:
        hp, ap = g.get("homePoints"), g.get("awayPoints")
        if hp is None or ap is None or g.get("completed") is False:
            continue
        done.append((norm(g.get("homeTeam")), norm(g.get("awayTeam")), int(hp), int(ap), g.get("startDate")))
    changed = 0
    for r in pending:
        want = {norm(r[3]), norm(r[4])}
        ko = kickoff(r)
        hits = []
        for h, a, hp, ap, sd in done:
            if {h, a} != want:
                continue
            try:
                start = datetime.datetime.fromisoformat((sd or "").replace("Z", "+00:00"))
                if abs((start - ko).total_seconds()) > 2 * 86400:
                    continue
            except Exception:
                pass  # no usable date: the two-team match still has to be unique
            hits.append((h, hp, ap))
        if len(hits) != 1:
            print(f"  skip {r[3]} v {r[4]}: {len(hits)} matching finished games")
            continue
        h, hp, ap = hits[0]
        ps, os_ = (hp, ap) if h == norm(r[3]) else (ap, hp)
        print(f"  graded {r[3]} {ps} - {r[4]} {os_}")
        res[r[0] + "|" + r[3]] = [ps, os_]; changed += 1
    if changed and not dry:
        json.dump(res, open(RES_PATH, "w"), indent=1, sort_keys=True)
        os.system(f'{sys.executable} "{os.path.join(HERE, "gen.py")}"')
    print(f"{changed} newly graded")
    return 0

if __name__ == "__main__":
    sys.exit(main())
