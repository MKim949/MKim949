"""GitHub 기여로 자라는 분재. 표준 라이브러리만 사용한다.

크기 = 누적 기여 수 (STAGES),  생기 = 최근 14일 중 기여한 날 수 (VITALITY)
bonsai/frames 의 렌더 이미지 중 맞는 것을 골라 bonsai/day.svg, bonsai/night.svg 카드로 만든다.

  실제 데이터:  GITHUB_TOKEN=... python scripts/bonsai.py MKim949
  미리보기:     python scripts/bonsai.py --demo 120 0,1,3,0,2,5,0,0,1,0,4,2,0,1
"""
import base64, datetime, json, os, sys, urllib.request

# ---- 여기 숫자만 바꾸면 성장 속도가 바뀐다 (기여 수, 이름) -----------------
STAGES = [(0, "Seed"), (1, "Sprout"), (10, "Seedling"), (40, "Sapling"), (100, "Young bonsai"),
          (180, "Shaped bonsai"), (300, "Mature bonsai"), (600, "Old bonsai"), (1000, "In full bloom")]
VITALITY = [(0, "Wilted"), (1, "Thirsty"), (3, "Healthy"), (7, "Lush")]
# ---------------------------------------------------------------------------
W, H = 880, 440
DAY = dict(bg="#e9ece4", glow="#f8f8f1", line="#c9cfc4", ink="#20292d", sub="#66716d", off="#ccd2c8", edge="#d3d8cd",
           grid=["#9bd8a5", "#4dba68", "#2f9850", "#1f6b39"])
NIGHT = dict(bg="#20292d", glow="#2f3c42", line="#3c484d", ink="#eef2f0", sub="#94a09f", off="#3a464a", edge="#36434a",
             grid=["#1f6b3f", "#2b9553", "#46c56f", "#8ef0a4"])
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"


def fetch(user, token):
    def gql(q):
        r = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q}).encode(),
                                   {"Authorization": f"bearer {token}", "User-Agent": "contribution-bonsai"})
        d = json.load(urllib.request.urlopen(r, timeout=30))
        if d.get("errors") or not d["data"]["user"]:
            sys.exit(f"GitHub API error: {d.get('errors')}")
        return d["data"]["user"]
    who = json.dumps(user)
    u = gql(f"{{user(login:{who}){{contributionsCollection{{contributionYears contributionCalendar"
            f"{{weeks{{contributionDays{{date contributionCount}}}}}}}}}}}}")["contributionsCollection"]
    days = sorted((d["date"], d["contributionCount"]) for w in u["contributionCalendar"]["weeks"]
                  for d in w["contributionDays"])[-14:]
    parts = " ".join(f'y{y}:contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z")'
                     "{contributionCalendar{totalContributions}}" for y in u["contributionYears"])
    years = gql(f"{{user(login:{who}){{{parts}}}}}") if parts else {}
    return sum(v["contributionCalendar"]["totalContributions"] for v in years.values()), days


def level(table, n):
    return max(i for i, (need, _) in enumerate(table) if n >= need)


def card(total, days, night=False):
    p, s = NIGHT if night else DAY, level(STAGES, total)
    active = sum(n > 0 for _, n in days)
    v, last = level(VITALITY, active), s + 1 == len(STAGES)
    mode = "night" if night else "day"
    path = os.path.join("bonsai", "frames", f"{s}_{0 if s == 0 else v}_{mode}.webp")
    with open(path, "rb") as f:
        img = base64.b64encode(f.read()).decode()
    left = 0 if last else STAGES[s + 1][0] - total
    ratio = 1 if last else (total - STAGES[s][0]) / (STAGES[s + 1][0] - STAGES[s][0])
    mood = "Dormant" if s == 0 else VITALITY[v][1]
    X, R = 500, 832                                              # 오른쪽 정보 영역
    t = lambda x, y, c, a="": f'<text x="{x}" y="{y}" {a}>{c}</text>'
    end = 'text-anchor="end"'
    label = f"{STAGES[s][1]}, {total} contributions, {active} active days in the last 14, {mood.lower()}"
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">'
         f'<title>{label}</title><style>text{{font-family:{FONT};fill:{p["ink"]};font-size:19px}}.b{{font-weight:600}}.s{{fill:{p["sub"]}}}.d{{font-size:15px}}</style>'
         f'<defs><radialGradient id="g" cx=".27" cy=".5" r=".55"><stop offset="0" stop-color="{p["glow"]}"/><stop offset="1" stop-color="{p["bg"]}"/></radialGradient>'
         f'<clipPath id="c"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>'
         f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="20" fill="url(#g)" stroke="{p["edge"]}"/>'
         f'<image clip-path="url(#c)" x="24" y="-28" width="440" height="440" href="data:image/webp;base64,{img}"/>',
         t(X, 86, STAGES[s][1], 'class="b" style="font-size:27px"'),
         t(R, 116, "contribution" if total == 1 else "contributions", f'class="s" {end}'), t(R, 86, f"{total:,}", f'class="b" style="font-size:27px" {end}'),
         f'<path d="M{X} 144H{R}" stroke="{p["line"]}"/>',
         t(X, 182, "Fully grown" if last else "Next stage", 'class="b"'),
         t(R, 182, "" if last else STAGES[s + 1][1], f'class="b" {end}'),
         f'<rect x="{X}" y="198" width="{R-X}" height="6" rx="3" fill="{p["off"]}"/>'
         f'<rect x="{X}" y="198" width="{max(6, (R-X)*ratio) if ratio else 0:.1f}" height="6" rx="3" fill="{p["grid"][2 if night else 1]}"/>',
         t(X, 230, "Every branch is yours" if last else f"{left} to go", 'class="s d"'),
         f'<path d="M{X} 256H{R}" stroke="{p["line"]}"/>',
         t(X, 294, mood, 'class="b"'), t(R, 294, f"{active} of 14 days", f'class="s" {end}')]
    gap = (R - X - 18) / (len(days) - 1)
    for i, (_, n) in enumerate(days):
        c = p["off"] if n == 0 else p["grid"][0 if n < 3 else 1 if n < 6 else 2 if n < 10 else 3]
        o.append(f'<rect x="{X + i*gap:.1f}" y="316" width="18" height="18" rx="4" fill="{c}"/>')
    name = lambda d: (lambda q: f"{q:%b} {q.day}")(datetime.date.fromisoformat(d))
    o += [t(X, 362, name(days[0][0]), 'class="s d"'), t(R, 362, name(days[-1][0]), f'class="s d" {end}'), "</svg>\n"]
    return "".join(o)


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "--demo":
        total, n = int(sys.argv[2]), [int(k) for k in sys.argv[3].split(",")]
        today = datetime.date.today()
        days = [(str(today - datetime.timedelta(len(n) - 1 - i)), k) for i, k in enumerate(n)]
    elif len(sys.argv) == 2 and os.environ.get("GITHUB_TOKEN"):
        total, days = fetch(sys.argv[1], os.environ["GITHUB_TOKEN"])
    else:
        sys.exit(__doc__)
    for mode in ("day", "night"):
        with open(f"bonsai/{mode}.svg", "w", encoding="utf-8") as f:
            f.write(card(total, days, mode == "night"))
    print(f"total={total} last14={[k for _, k in days]}")
