#!/usr/bin/env python3
"""Regenerates the SVG cards and the repository list in README.md."""
import datetime as dt, html, json, os, re, sys, urllib.request

USER = "Shk-amin17"
TEAM = ("HSR-009", "SPIDER")
G, DIM, TXT = "#39ff14", "#1f6f2a", "#d7ffd9"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

def svg(w, h, body, label, style=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" role="img" aria-label="{label}">'
            f'<style>text{{font-family:{FONT}}}{style}</style>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="10" fill="#000" stroke="{DIM}" stroke-width="2"/>{body}</svg>')

def text(x, y, s, size=18, fill=TXT, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{html.escape(str(s))}</text>'

def header():
    lines = [(62, "$ whoami", 20, G), (112, "Sheikh Amin", 40, TXT),
             (152, "Ethical Hacker | Cybersecurity Enthusiast", 20, G),
             (188, "Intermediate. Actively building projects.", 18, TXT)]
    body, style = "", ""
    for i, (y, s, size, c) in enumerate(lines):
        body += text(32, y, s, size, c)
        # a black cover slides away to "type" each line
        body += f'<rect class="c c{i}" x="30" y="{y-size}" width="560" height="{size+10}" fill="#000"/>'
        style += f".c{i}{{animation-delay:{i*1.1}s}}"
    style += (".c{transform:translateX(560px);animation:t 1s steps(30) both}"
              "@keyframes t{from{transform:translateX(0)}to{transform:translateX(560px)}}"
              f".b{{animation:b 1s steps(1) infinite}}@keyframes b{{50%{{opacity:0}}}}"
              "@media (prefers-reduced-motion:reduce){.c,.b{animation:none}}")
    body += f'<rect class="b" x="32" y="206" width="12" height="20" fill="{G}"/>'
    # repaint the border over the sliding covers
    body += f'<rect x="1" y="1" width="598" height="248" rx="10" fill="none" stroke="{DIM}" stroke-width="2"/>'
    return svg(600, 250, body, "Sheikh Amin, Ethical Hacker and Cybersecurity Enthusiast", style)

def api(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if isinstance(out, dict) and out.get("errors"):
        raise RuntimeError(out["errors"])
    return out

QUERY = """query($u:String!,$o:String!,$n:String!){
 user(login:$u){
  repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){
   nodes{name url description languages(first:8){edges{size node{name}}}}}
  contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}
 repository(owner:$o,name:$n){languages(first:8){edges{size node{name}}}}}"""

def streaks(counts):
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    tail = counts[:-1] if counts and not counts[-1] else counts  # today may not have started
    cur = 0
    for c in reversed(tail):
        if not c: break
        cur += 1
    return cur, best

def stats(values, langs):
    body = text(28, 40, "activity, last 12 months", 18, G)
    for i, (label, v) in enumerate(zip(["contributions", "current streak", "longest streak", "own public repos"], values)):
        x, y = 28 + (i % 2) * 290, 90 + (i // 2) * 70
        body += text(x, y, v, 30) + text(x, y + 22, label, 15, G)
    body += text(28, 240, "languages in these repos and SPIDER", 16, G)
    total = sum(langs.values())
    if not total:
        body += text(28, 272, "waiting for first workflow run" if values[0] == "-" else "no language data yet", 15)
    for i, (name, size) in enumerate(sorted(langs.items(), key=lambda kv: -kv[1])[:4]):
        y, pct = 268 + i * 28, 100 * size / total
        body += text(28, y + 5, name[:18], 15)
        body += f'<rect x="210" y="{y-6}" width="300" height="10" fill="#0b2a10"/><rect x="210" y="{y-6}" width="{3*pct:.1f}" height="10" fill="{G}"/>'
        body += text(522, y + 5, f"{pct:.0f}%", 15)
    return svg(600, 380, body, "GitHub contributions, streaks and languages")

def repo_list(repos):
    rows = []
    for r in [r for r in repos if r["name"].lower() != USER.lower()][:6]:
        desc = html.escape(r["description"] or "No description yet")
        stack = ", ".join(e["node"]["name"] for e in r["languages"]["edges"][:3]) or "not detected"
        rows.append(f"- **[{r['name']}]({r['url']})**: {desc}<br><sub>Stack: {stack}</sub>")
    return "\n".join(rows) or "New public repositories will appear here automatically."

def main():
    os.makedirs("assets", exist_ok=True)
    open("assets/header.svg", "w").write(header())
    if "--placeholder" in sys.argv:
        open("assets/stats.svg", "w").write(stats(["-"] * 4, {}))
        return
    d = api("https://api.github.com/graphql", {"query": QUERY, "variables": {"u": USER, "o": TEAM[0], "n": TEAM[1]}})["data"]
    repos = d["user"]["repositories"]["nodes"]
    cal = d["user"]["contributionsCollection"]["contributionCalendar"]
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    counts = [x["contributionCount"] for w in cal["weeks"] for x in w["contributionDays"] if x["date"] <= today]
    langs = {}
    for r in repos + [d["repository"] or {"languages": {"edges": []}}]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cur, best = streaks(counts)
    open("assets/stats.svg", "w").write(stats([cal["totalContributions"], f"{cur} d", f"{best} d", len(repos)], langs))
    md = open("README.md", encoding="utf-8").read()
    block = f"<!--REPOS:START-->\n{repo_list(repos)}\n<!--REPOS:END-->"
    md = re.sub(r"<!--REPOS:START-->.*?<!--REPOS:END-->", lambda _: block, md, flags=re.S)
    open("README.md", "w", encoding="utf-8").write(md)

if __name__ == "__main__":
    main()
