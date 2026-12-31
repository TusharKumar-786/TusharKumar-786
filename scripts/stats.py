import json, os, urllib.request
from collections import Counter
from html import escape

USER = os.environ.get("GH_USER", "TusharKumar-786")
QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
  totalCount nodes{stargazerCount primaryLanguage{name color}}}
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date contributionCount}}}}}}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]["user"]

def text(x, y, s, size=14, color="#c9d1d9", anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>'

def save(name, w, h, title, parts):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Segoe UI,Arial,sans-serif">'
           f'<rect width="{w}" height="{h}" rx="10" fill="#0d1117" stroke="#30363d"/>'
           + text(20, 30, title, 17, "#58a6ff") + "".join(parts) + "</svg>")
    with open(f"assets/{name}.svg", "w", encoding="utf-8") as f:
        f.write(svg)

def render(u):
    os.makedirs("assets", exist_ok=True)
    repos = u["repositories"]
    cal = u["contributionsCollection"]["contributionCalendar"]

    rows = [("Public repositories", repos["totalCount"]),
            ("Contributions (last year)", cal["totalContributions"]),
            ("Stars earned", sum(n["stargazerCount"] for n in repos["nodes"])),
            ("Followers", u["followers"]["totalCount"])]
    parts = []
    for i, (label, value) in enumerate(rows):
        y = 65 + i * 30
        parts += [text(20, y, label), text(380, y, value, anchor="end")]
    save("stats", 400, 200, "GitHub Stats", parts)

    langs = [n["primaryLanguage"] for n in repos["nodes"] if n["primaryLanguage"]]
    colors = {l["name"]: l["color"] or "#888888" for l in langs}
    top = Counter(l["name"] for l in langs).most_common(5)
    parts = []
    for i, (name, count) in enumerate(top):
        y = 62 + i * 28
        parts += [text(20, y, name, 13),
                  f'<rect x="130" y="{y-10}" width="{200*count/top[0][1]:.0f}" height="10" rx="5" fill="{colors[name]}"/>',
                  text(380, y, count, 13, anchor="end")]
    save("languages", 400, 200, "Languages by Repository", parts)

    days = [d for w in cal["weeks"] for d in w["contributionDays"]][-60:]
    peak = max([d["contributionCount"] for d in days] + [1])
    parts = []
    for i, d in enumerate(days):
        h = max(2, 110 * d["contributionCount"] / peak)
        parts.append(f'<rect x="{22+i*13}" y="{165-h:.1f}" width="9" height="{h:.1f}" rx="2" fill="#39d353"/>')
    if days:
        parts += [text(22, 185, days[0]["date"], 11), text(798, 185, days[-1]["date"], 11, anchor="end")]
    save("activity", 820, 200, "Contributions in the last 60 days", parts)

if __name__ == "__main__":
    render(fetch())
