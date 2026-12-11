import datetime as dt, json, os, sys, time, urllib.request, urllib.error

FD = "https://www.football-data.co.uk"
LEAGUES = ["E0", "E1", "E2", "E3", "EC", "SC0", "SC1", "SC2", "SC3", "D1", "D2", "I1", "I2",
           "SP1", "SP2", "F1", "F2", "N1", "B1", "P1", "T1", "G1"]
EXTRA = ["ARG", "AUT", "BRA", "CHN", "DNK", "FIN", "IRL", "JPN", "MEX", "NOR", "POL", "ROU", "SWE", "SWZ", "USA"]
AF_LEAGUES = {39: "Premier League", 140: "LaLiga", 135: "Serie A", 78: "Bundesliga", 61: "Ligue 1"}

def get(url, headers=None, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 TITA-STATS", **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (k + 1))
        except Exception:
            time.sleep(3 * (k + 1))
    return None

def season(d):
    y = d.year if d.month >= 7 else d.year - 1
    return f"{y % 100:02d}{(y + 1) % 100:02d}", y

def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f: f.write(data)

def main():
    today = dt.date.today()
    sc, y = season(today); sp, _ = season(today - dt.timedelta(days=365))
    log, ok = [], 0
    for code in LEAGUES:
        for s in (sp, sc):
            b = get(f"{FD}/mmz4281/{s}/{code}.csv")
            if b and len(b) > 200: save(f"data/football-data/{s}/{code}.csv", b); ok += 1
            else: log.append(f"sin datos {code} {s}")
    for code in EXTRA:
        b = get(f"{FD}/new/{code}.csv")
        if b and len(b) > 200: save(f"data/football-data/new/{code}.csv", b); ok += 1
    for f in ("fixtures.csv", "new_league_fixtures.csv"):
        b = get(f"{FD}/{f}")
        if b: save(f"data/football-data/{f}", b); ok += 1
    b = get(f"http://api.clubelo.com/{today.isoformat()}")
    if b and len(b) > 1000: save("data/clubelo/latest.csv", b); ok += 1
    else: log.append("sin datos ClubElo")
    b = get("https://fantasy.premierleague.com/api/bootstrap-static/")
    if b:
        j = json.loads(b)
        keep = ["id", "web_name", "team", "element_type", "status", "chance_of_playing_next_round", "news", "news_added",
                "minutes", "expected_goals", "expected_assists", "now_cost", "selected_by_percent"]
        players = [{k: p.get(k) for k in keep} for p in j.get("elements", [])]
        teams = [{k: t.get(k) for k in ("id", "name", "short_name", "strength")} for t in j.get("teams", [])]
        save("data/fpl/players.json", json.dumps(dict(teams=teams, players=players), ensure_ascii=False).encode()); ok += 1
    else: log.append("sin datos FPL")
    for f in ("clubs.csv.gz", "players.csv.gz", "competitions.csv.gz"):
        b = get(f"https://pub-e682421888d945d684bcae8890b0ec20.r2.dev/data/{f}")
        if b: save(f"data/transfermarkt/{f}", b); ok += 1
        else: log.append(f"sin datos Transfermarkt {f}")
    key = os.environ.get("API_FOOTBALL_KEY", "").strip()
    if key:
        for lid, name in AF_LEAGUES.items():
            b = get(f"https://v3.football.api-sports.io/injuries?league={lid}&season={y}", {"x-apisports-key": key})
            if b:
                j = json.loads(b)
                if j.get("errors"): log.append(f"API-Football {name}: {j['errors']}")
                else: save(f"data/api-football/injuries_{lid}.json", b); ok += 1
            time.sleep(7)
    save("data/status.json", json.dumps(dict(updated=dt.datetime.utcnow().isoformat(timespec="minutes") + "Z",
                                             season=sc, files=ok, notes=log), ensure_ascii=False, indent=1).encode())
    print(f"OK {ok} archivos", *log, sep="\n")
    if ok == 0: sys.exit(1)

if __name__ == "__main__":
    main()
