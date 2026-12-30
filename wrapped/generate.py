"""Generate header.svg and stats.svg (GitHub All Time Wrapped). Use --demo for sample data."""
import json, os, sys, datetime as dt, urllib.request
from html import escape
from pathlib import Path

OUT = Path(__file__).parent
BG, LIME, PINK, BLUE, LILAC, ORANGE, INK, WHITE = "#0d0d0f", "#dcff50", "#f472ab", "#1a12e0", "#c4b5fd", "#f26530", "#111114", "#f8f6ef"
FONT = "'Bricolage Grotesque','Segoe UI',-apple-system,Helvetica,Arial,sans-serif"
MONO = "'Space Mono',SFMono-Regular,Consolas,monospace"

def gql(query, **variables):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + os.environ["GH_TOKEN"]})
    res = json.load(urllib.request.urlopen(req, timeout=60))
    if res.get("errors"):
        sys.exit(f"GitHub API error: {res['errors']}")
    return res["data"]

def fetch(login):
    user = gql("""query($l:String!){user(login:$l){login name bio
      contributionsCollection{contributionYears}}}""", l=login)["user"]
    days = {}
    for y in user["contributionsCollection"]["contributionYears"]:
        cal = gql("""query($l:String!,$f:DateTime!,$t:DateTime!){user(login:$l){
          contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
          l=login, f=f"{y}-01-01T00:00:00Z", t=f"{y}-12-31T23:59:59Z")
        for w in cal["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
    stars, repos, langs, cursor = 0, 0, {}, None
    while True:
        page = gql("""query($l:String!,$c:String){user(login:$l){repositories(first:100,after:$c,ownerAffiliations:OWNER,privacy:PUBLIC){
          totalCount pageInfo{hasNextPage endCursor}
          nodes{isFork stargazerCount languages(first:10){edges{size node{name}}}}}}}""", l=login, c=cursor)["user"]["repositories"]
        repos = page["totalCount"]
        for r in page["nodes"]:
            stars += r["stargazerCount"]
            if not r["isFork"]:
                for e in r["languages"]["edges"]:
                    langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]
    return dict(login=user["login"], name=user["name"] or user["login"], bio=user["bio"] or "",
                days=days, stars=stars, repos=repos, langs=langs)

def demo():
    start = dt.date(2024, 1, 1)
    days = {str(start + dt.timedelta(i)): (i * 7 % 11 if i % 9 < 4 else 0) for i in range(1090)}
    return dict(login="username", name="Nama Kamu", bio="Software Engineer. Jakarta, Indonesia.",
                days=days, stars=12, repos=43, langs={"TypeScript": 80, "Python": 12, "CSS": 8})

def stats(days):
    today = str(dt.datetime.now(dt.timezone.utc).date())
    months, week, longest, run, prev = [0] * 12, [0] * 7, 0, 0, None
    for key in sorted(k for k in days if k <= today):
        d, n = dt.date.fromisoformat(key), days[key]
        months[d.month - 1] += n
        week[d.weekday()] += n
        if prev and (d - prev).days != 1:
            run = 0
        if n:
            run += 1
        elif key != today:   # today still being empty does not break the streak
            run = 0
        longest, prev = max(longest, run), d
    return sum(months), months, week, longest, run

def text(x, y, s, size, fill=WHITE, weight=800, font=FONT, maxw=0, extra=""):
    s = str(s)
    fit = f' textLength="{maxw}" lengthAdjust="spacingAndGlyphs"' if maxw and len(s) * size * .6 > maxw else ""
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" fill="{fill}"{fit} {extra}>{escape(s)}</text>'

def label(x, y, s, fill=INK):
    return text(x, y, s, 14, fill, 700, MONO, extra='letter-spacing="2" opacity=".75"')

def rect(x, y, w, h, fill, r=24, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'

def story(active):
    return "".join(rect(32 + i * 148, 20, 140, 5, WHITE, 2, "" if i < active else 'opacity=".22"') for i in range(5))

def spark(x, y, r, fill):
    return f'<path transform="translate({x} {y})" d="M0 {-r}Q{r*.15} {-r*.15} {r} 0Q{r*.15} {r*.15} 0 {r}Q{-r*.15} {r*.15} {-r} 0Q{-r*.15} {-r*.15} 0 {-r}Z" fill="{fill}"/>'

def svg(h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{h}" viewBox="0 0 800 {h}">{rect(0,0,800,h,BG,20)}{body}</svg>'

def header(u):
    first = u["name"].split()[0]
    b = story(1) + label(40, 80, f"GITHUB WRAPPED · @{u['login'].upper()}", LIME)
    b += f'<circle cx="650" cy="175" r="112" fill="{LIME}"/>'
    b += rect(528, 250, 108, 108, BLUE, 22, 'transform="rotate(-12 582 304)"')
    b += f'<path d="M624 400V372Q640 262 768 250V378Q768 400 746 400Z" fill="{PINK}"/>' + spark(718, 254, 28, WHITE)
    b += text(36, 172, first + "’s", 86, maxw=460) + text(36, 260, "All Time", 86, LIME) + text(36, 348, "Wrapped", 86)
    bio = " ".join(u["bio"].split())
    bio = bio if len(bio) <= 52 else bio[:51].rstrip() + "…"
    b += text(40, 405, bio, 22, weight=700, maxw=560)
    return svg(440, b)

def cards(u):
    total, months, week, longest, current = stats(u["days"])
    b = story(2)
    b += rect(32, 48, 480, 280, LIME) + label(56, 92, "CONTRIBUTIONS") + text(52, 180, f"{total:,}", 92, INK, maxw=430)
    top = max(months) or 1
    for i, n in enumerate(months):
        x, h = 58 + i * 36, max(6, n / top * 82)
        b += rect(x, 290 - h, 27, h, INK, 4, "" if n == top and n else 'opacity=".28"')
        b += text(x + 13, 312, "JFMAMJJASOND"[i], 11, INK, 700, MONO, extra='text-anchor="middle" opacity=".55"')
    b += rect(528, 48, 240, 280, PINK) + label(552, 92, "LONGEST STREAK") + text(548, 200, longest, 100, INK, maxw=200)
    b += text(552, 245, "days in a row", 26, INK, 700) + label(552, 300, f"CURRENT: {current} DAYS")
    mi = months.index(max(months)); di = week.index(max(week))
    month = "January February March April May June July August September October November December".split()[mi]
    day = "Mon Tue Wed Thu Fri Sat Sun".split()[di]
    for x, color, title, value, note in [
        (32, LILAC, "BEST MONTH", month[:3], f"{months[mi]:,} CONTRIBUTIONS"),
        (280, ORANGE, "BEST DAY", day, f"{week[di]:,} ON {day.upper()}DAYS" if day in ("Mon","Fri","Sun") else f"{week[di]:,} CONTRIBUTIONS")]:
        b += rect(x, 344, 232, 200, color) + label(x + 24, 384, title) + text(x + 22, 474, value, 64, INK, maxw=190) + label(x + 24, 520, note)
    b += rect(528, 344, 240, 200, BLUE) + label(552, 384, "STARS", WHITE) + spark(734, 384, 22, LIME)
    b += text(548, 474, f"{u['stars']:,}", 72, maxw=190) + label(552, 520, f"{u['repos']} PUBLIC REPOS", WHITE)
    langs = sorted(u["langs"].items(), key=lambda kv: -kv[1])[:4]
    size = sum(v for _, v in langs) or 1
    b += label(34, 602, "TOP LANGUAGES", WHITE)
    b += text(766, 604, langs[0][0] if langs else "-", 40, extra='text-anchor="end"')
    b += '<clipPath id="bar"><rect x="32" y="624" width="736" height="26" rx="13"/></clipPath><g clip-path="url(#bar)">'
    x, legend, lx = 32, "", 34
    for (name, v), color in zip(langs, [LIME, PINK, LILAC, ORANGE]):
        w = v / size * 736
        b += rect(x, 624, w + .5, 26, color, 0); x += w
        legend += f'<circle cx="{lx+6}" cy="678" r="6" fill="{color}"/>' + text(lx + 18, 683, f"{name} {v/size:.0%}", 15, weight=600, maxw=155)
        lx += 186
    return svg(708, b + "</g>" + legend)

if __name__ == "__main__":
    user = demo() if "--demo" in sys.argv else fetch(os.environ["GH_USER"])
    (OUT / "header.svg").write_text(header(user), encoding="utf-8")
    (OUT / "stats.svg").write_text(cards(user), encoding="utf-8")
