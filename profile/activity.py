"""Tarjeta "GitHub activity" con datos reales del perfil.

La acción diaria (.github/workflows/activity.yml) la ejecuta así:
    python profile/activity.py assets/activity.svg
Con la variable GITHUB_TOKEN consulta la API GraphQL de GitHub. Para probar sin
red:  python activity.py salida.svg --data snapshot.json
Si la API falla, no toca la tarjeta que ya existe.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glass import AMBER, INDIGO, MUTED, TEAL, TEXT, VIOLET, aura, aura_defs, glass, pill, svg, text, width  # noqa: E402

LOGIN = os.environ.get("PROFILE_LOGIN", "ALAYA1803")
# Lenguajes de marcado o de configuración que no cuentan como "código"
SKIP_LANGS = {"HTML", "CSS", "SCSS", "Shell", "Dockerfile", "PowerShell", "Batchfile", "Makefile", "Procfile", "PLpgSQL", "TSQL"}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes { languages(first: 15, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}
"""


def fetch():
    token = os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-activity-card"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if res.get("errors"):
        raise RuntimeError(res["errors"])
    u = res["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, {"size": 0, "color": e["node"]["color"]})
            langs[n]["size"] += e["size"]
    return {"total": cal["totalContributions"], "days": days, "languages": langs, "repos": u["repositories"]["totalCount"]}


def nice_date(iso):
    d = dt.date.fromisoformat(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def render(data, today=None):
    days = sorted(data["days"], key=lambda d: d["date"])
    today = today or dt.date.fromisoformat(days[-1]["date"])
    W, H = 1000, 458
    blobs = [(120, 40, 320, INDIGO, .5), (900, 420, 320, AMBER, .42), (560, 260, 260, VIOLET, .25), (980, 40, 200, TEAL, .3)]
    defs = aura_defs(blobs)
    body = [aura(W, H, blobs)]

    # encabezado
    total = f"{data['total']:,}"
    body.append(f'<g class="rise">{text("GITHUB ACTIVITY", 44, 58, 13, "Hanken-700", AMBER, 2.2)}</g>')
    tw = width(total, 34, "Bricolage-800", -0.6)
    body.append(f'<g class="rise" style="animation-delay:.08s">{text(total, 42, 102, 34, "Bricolage-800", "url(#amberText)", -0.6)}'
                f'{text(" contributions in the last year", 42 + tw, 102, 34, "Bricolage-700", TEXT, -0.6)}</g>')
    upd = f"Updated {nice_date(today.isoformat())}, {today.year}"
    p, pw = pill(0, 0, upd, 12, "Hanken-600", MUTED, 12, 28, bg_op=.08)
    body.append(f'<g transform="translate({956 - pw:.1f} 40)">{p}</g>')

    # mapa de contribuciones
    c, g = glass(28, 126, 944, 192, 22, "heat", strength=.7)
    defs += c
    body.append(g)
    first = dt.date.fromisoformat(days[0]["date"])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # semanas de domingo a sábado, como GitHub
    cell, gap = 13, 3.5
    step = cell + gap
    weeks = ((dt.date.fromisoformat(days[-1]["date"]) - start).days // 7) + 1
    x0 = 28 + (944 - (weeks * step - gap)) / 2
    y0 = 172
    cells, seen_month = [], None
    best = max(days, key=lambda d: d["contributionCount"])
    for d in days:
        date = dt.date.fromisoformat(d["date"])
        wk = (date - start).days // 7
        wd = (date.weekday() + 1) % 7
        x, y = x0 + wk * step, y0 + wd * step
        lv = LEVEL.get(d.get("contributionLevel"), 0)
        if date.day <= 7 and wd == 0 and date.month != seen_month and wk < weeks - 2:
            seen_month = date.month
            body.append(text(MONTHS[date.month - 1], x, y0 - 12, 11, "Hanken-600", MUTED))
        if lv == 0:
            fill = 'fill="#fff" fill-opacity=".07"'
        else:
            fill = f'fill="{AMBER}" fill-opacity="{[0, .3, .52, .76, 1][lv]}"'
        cls = f'class="rise" style="animation-delay:{.2 + wk*.018:.3f}s"'
        cells.append(f'<rect {cls} x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3.5" {fill}/>')
        if d is best and d["contributionCount"] > 0:
            cells.append(f'<rect class="pulse" x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="3.5" fill="none" stroke="{AMBER}" stroke-width="1.5"/>')
    body.append("".join(cells))
    lx = x0 + weeks * step - gap
    body.append(text("More", lx, 303, 11, "Hanken-600", MUTED, 0, "end"))
    lw = width("More", 11, "Hanken-600")
    for i, op in enumerate([1, .76, .52, .3, .07]):
        fill = AMBER if i < 4 else "#fff"
        body.append(f'<rect x="{lx - lw - 8 - (i+1)*14:.1f}" y="293" width="11" height="11" rx="3" fill="{fill}" fill-opacity="{op}"/>')
    body.append(text("Less", lx - lw - 14 - 5*14, 303, 11, "Hanken-600", MUTED, 0, "end"))

    # datos destacados
    active = sum(1 for d in days if d["contributionCount"] > 0)
    months = {}
    for d in days:
        months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["contributionCount"]
    bm = max(months, key=months.get)
    stats = [
        (str(active), "active days"),
        (str(best["contributionCount"]), f"best day · {nice_date(best['date'])}"),
        (MONTHS[int(bm[5:]) - 1], f"busiest month · {months[bm]}"),
    ]
    for i, (num, lab) in enumerate(stats):
        x = 28 + i * 184
        c, g = glass(x, 336, 172, 94, 20, f"as{i}", shine=False, strength=.6)
        defs += c
        body.append(f'<g class="rise" style="animation-delay:{.5 + i*.08:.2f}s">{g}{text(num, x + 20, 382, 32, "Bricolage-800", "url(#amberText)", -0.6)}'
                    f'{text(lab, x + 20, 410, 13, "Hanken-500", MUTED)}</g>')

    # lenguajes
    c, g = glass(580, 336, 392, 94, 20, "lang", shine=False, strength=.6)
    defs += c
    body.append(f'<g class="rise" style="animation-delay:.74s">{g}')
    langs = sorted(((k, v) for k, v in data["languages"].items() if k not in SKIP_LANGS), key=lambda kv: -kv[1]["size"])
    tot = sum(v["size"] for _, v in langs) or 1
    top = langs[:6]
    body.append(text("Top languages", 600, 362, 13, "Hanken-700", TEXT))
    bx, bw = 708, 244
    defs += f'<clipPath id="bar"><rect x="{bx}" y="352" width="{bw}" height="10" rx="5"/></clipPath>'
    seg, cx = [], bx
    for k, v in top:
        w = bw * v["size"] / tot
        seg.append(f'<rect x="{cx:.1f}" y="352" width="{w + .6:.1f}" height="10" fill="{v["color"] or "#8b8fb0"}"/>')
        cx += w
    seg.append(f'<rect x="{cx:.1f}" y="352" width="{bx + bw - cx + 1:.1f}" height="10" fill="#fff" fill-opacity=".18"/>')
    body.append(f'<g clip-path="url(#bar)">{"".join(seg)}</g>')
    for i, (k, v) in enumerate(top):
        col, row = i % 3, i // 3
        x, y = 600 + col * 124, 390 + row * 22
        body.append(f'<circle cx="{x + 4}" cy="{y - 4}" r="4" fill="{v["color"] or "#8b8fb0"}"/>')
        body.append(text(f"{k} {100 * v['size'] / tot:.0f}%", x + 14, y, 12.5, "Hanken-600", TEXT))
    body.append("</g>")
    title = f"GitHub activity: {total} contributions in the last year, {active} active days. Top languages: " + ", ".join(k for k, _ in top)
    return svg(W, H, "".join(body), defs, "", title)


def main():
    out = sys.argv[1]
    if "--data" in sys.argv:
        data = json.load(open(sys.argv[sys.argv.index("--data") + 1]))
    else:
        try:
            data = fetch()
        except Exception as e:  # sin datos nuevos, se queda la tarjeta anterior
            print("No se pudo leer la API de GitHub:", e)
            return
    open(out, "w", encoding="utf-8").write(render(data, dt.date.today() if "--data" not in sys.argv else None))
    print("ok", out)


if __name__ == "__main__":
    main()
