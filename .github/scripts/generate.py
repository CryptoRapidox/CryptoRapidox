#!/usr/bin/env python3
"""Generate the profile's stats cards as SVG files (standard library only).

Usage:
  GITHUB_TOKEN=... python generate.py --out dist      # fetch from the GitHub API
  python generate.py --data data.json --out dist      # use saved GraphQL output
  python generate.py --print-query                    # print the GraphQL query
"""
import datetime as dt
import html
import json
import math
import os
import sys
import urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "CryptoRapidox")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    createdAt
    followers { totalCount }
    publicRepos: repositories(privacy: PUBLIC, ownerAffiliations: OWNER) { totalCount }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

SANS = "'Segoe UI',Ubuntu,'Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def fetch():
    path = arg("--data")
    if path:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    else:
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
            headers={
                "Authorization": "bearer " + os.environ["GITHUB_TOKEN"],
                "Content-Type": "application/json",
                "User-Agent": "profile-cards",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise SystemExit("GraphQL error: %s" % data.get("errors"))
    return data["data"]["user"]


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(n):
    return "{:,}".format(n)


def shade(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def card(width, height, body, extra_style=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#161b22"/><stop offset="1" stop-color="#0d1117"/></linearGradient>
    <linearGradient id="ac" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#58a6ff"/><stop offset="0.5" stop-color="#a371f7"/><stop offset="1" stop-color="#f778ba"/></linearGradient>
    <clipPath id="frame"><rect width="{width}" height="{height}" rx="16"/></clipPath>
  </defs>
  <style>
    .s{{font-family:{SANS}}}
    .m{{font-family:{MONO}}}
    .fade{{animation:fade .8s ease-out backwards}}
    @keyframes fade{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
    {extra_style}
    @media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
  </style>
  <g clip-path="url(#frame)">
    <rect width="{width}" height="{height}" fill="url(#bg)"/>
    <rect width="{width}" height="4" fill="url(#ac)"/>
  </g>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="16" fill="none" stroke="#30363d"/>
{body}
</svg>
"""


ICONS = {
    "grid": '<rect x="-7" y="-7" width="6" height="6" rx="1"/><rect x="1" y="-7" width="6" height="6" rx="1"/>'
            '<rect x="-7" y="1" width="6" height="6" rx="1"/><rect x="1" y="1" width="6" height="6" rx="1"/>',
    "commit": '<path d="M-10 0H-4M4 0H10"/><circle r="4"/>',
    "pr": '<circle cx="-5" cy="-6" r="2.4"/><circle cx="-5" cy="6" r="2.4"/><circle cx="5" cy="6" r="2.4"/>'
          '<path d="M-5 -3.6V3.6M5 3.6V-1Q5 -6 0.5 -6"/>',
    "issue": '<circle r="7.5"/><circle r="1.6"/>',
    "repo": '<rect x="-6.5" y="-8" width="13" height="16" rx="2"/><path d="M-2.5 -8V8"/>',
    "star": '<path d="M0 -8.5L2.6 -3L8.5 -2.4L4 1.6L5.3 7.6L0 4.6L-5.3 7.6L-4 1.6L-8.5 -2.4L-2.6 -3Z"/>',
    "user": '<circle cy="-3.5" r="3.8"/><path d="M-7 8Q0 -2 7 8"/>',
    "cal": '<rect x="-7.5" y="-6.5" width="15" height="14" rx="2"/><path d="M-7.5 -2H7.5M-3.5 -9V-5M3.5 -9V-5"/>',
}


def stat_item(x, y, icon, color, value, label, delay):
    return f"""  <g class="fade" style="animation-delay:{delay:.2f}s">
    <rect x="{x}" y="{y - 26}" width="38" height="38" rx="10" fill="{color}" fill-opacity="0.14"/>
    <g transform="translate({x + 19} {y - 7})" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>
    <text x="{x + 52}" y="{y - 4}" class="s" font-size="22" font-weight="700" fill="#e6edf3">{esc(value)}</text>
    <text x="{x + 52}" y="{y + 15}" class="s" font-size="13" fill="#8b949e">{esc(label)}</text>
  </g>"""


def flatten_days(cal):
    days = []
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days.append((dt.date.fromisoformat(d["date"]), d["contributionCount"]))
    days.sort()
    return days


def streaks(days):
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if i >= 0 and counts[i] == 0:  # today may not have activity yet
        i -= 1
    current = 0
    while i >= 0 and counts[i] > 0:
        current += 1
        i -= 1
    return current, longest


MARKUP = {"HTML", "CSS", "SCSS", "Less"}

LEVELS = ["#0e4429", "#006d32", "#26a641", "#39d353"]


def isometric(weeks, ox, oy, k=12.0, max_h=32.0):
    """Isometric contribution calendar. weeks: list of 7-item lists (Sun..Sat) of counts or None."""
    ux, uy = 0.866 * k, 0.5 * k
    peak = max([c for w in weeks for c in w if c] or [1])
    cells = []
    for wi, week in enumerate(weeks):
        for di, count in enumerate(week):
            if count is None:
                continue
            cells.append((di - wi, wi, di, count))
    cells.sort()
    out = []
    for _, wi, di, count in cells:
        ax, ay = ox + (wi + di) * ux, oy + (di - wi) * uy
        pts = [(ax, ay), (ax + ux, ay - uy), (ax + 2 * ux, ay), (ax + ux, ay + uy)]  # A B C D
        if count:
            ratio = count / peak
            color = LEVELS[min(3, int(ratio * 4 - 1e-9))]
            h = 4 + math.sqrt(ratio) * (max_h - 4)
            top, left, right = color, shade(color, 0.72), shade(color, 0.52)
        else:
            h = 2
            top, left, right = "#21262d", "#1a1f26", "#14181d"
        A, B, C, D = pts
        At, Bt, Ct, Dt = [(x, y - h) for x, y in pts]

        def poly(points, fill):
            return '<polygon points="%s" fill="%s"/>' % (" ".join("%.1f,%.1f" % p for p in points), fill)

        out.append(
            f'<g class="cube" style="animation-delay:{wi * 0.03:.2f}s">'
            + poly([At, Dt, D, A], left)
            + poly([Dt, Ct, C, D], right)
            + poly([At, Bt, Ct, Dt], top)
            + "</g>"
        )
    return "\n    ".join(out)


def overview(user, days):
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])
    current, longest = streaks(days)
    created = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00")).date()
    today = days[-1][0]
    years = max(1, int((today - created).days / 365.25))
    avg = cal["totalContributions"] / max(1, len(days))

    items = [
        ("grid", "#3fb950", fmt(cal["totalContributions"]), "Contributions (1y)"),
        ("commit", "#58a6ff", fmt(cc["totalCommitContributions"]), "Commits (1y)"),
        ("pr", "#a371f7", fmt(cc["totalPullRequestContributions"]), "Pull requests"),
        ("issue", "#f778ba", fmt(cc["totalIssueContributions"]), "Issues"),
        ("repo", "#d29922", fmt(user["publicRepos"]["totalCount"]), "Public repos"),
        ("star", "#e3b341", fmt(stars), "Stars earned"),
        ("user", "#39c5cf", fmt(user["followers"]["totalCount"]), "Followers"),
        ("cal", "#ff7b72", fmt(sum(1 for _, c in days if c)), "Active days (1y)"),
    ]
    body = [
        f'  <text x="40" y="60" class="s" font-size="26" font-weight="700" fill="#e6edf3">GitHub Overview</text>',
        f'  <text x="40" y="88" class="m" font-size="14" fill="#8b949e">@{esc(user["login"])} · joined {years} year{"" if years == 1 else "s"} ago · updated {today.isoformat()}</text>',
    ]
    for i, (icon, color, value, label) in enumerate(items):
        x = 40 + (i % 2) * 215
        y = 152 + (i // 2) * 60
        body.append(stat_item(x, y, icon, color, value, label, 0.1 + i * 0.08))

    body.append('  <line x1="482" y1="36" x2="482" y2="354" stroke="#30363d"/>')
    body.append('  <text x="510" y="60" class="s" font-size="18" font-weight="700" fill="#e6edf3">Contributions calendar</text>')
    body.append('  <text x="966" y="60" class="s" font-size="13" fill="#8b949e" text-anchor="end">last 26 weeks</text>')

    # build the last 26 calendar weeks (Sunday-first)
    by_date = dict(days)
    last = days[-1][0]
    start = last - dt.timedelta(days=(last.weekday() + 1) % 7) - dt.timedelta(weeks=25)
    weeks = []
    for w in range(26):
        col = []
        for d in range(7):
            day = start + dt.timedelta(weeks=w, days=d)
            col.append(by_date.get(day) if day <= last else None)
        weeks.append(col)
    body.append("  <g>\n    " + isometric(weeks, ox=563, oy=282) + "\n  </g>")

    for i, (value, label) in enumerate([
        ("%d" % current, "current streak"),
        ("%d" % longest, "longest streak (1y)"),
        ("%.2f" % avg, "contributions / day"),
    ]):
        x = 520 + i * 150
        body.append(f'  <text x="{x}" y="358" class="s" font-size="20" font-weight="700" fill="#e6edf3">{value}</text>')
        body.append(f'  <text x="{x}" y="376" class="s" font-size="12" fill="#8b949e">{label}</text>')

    style = (".cube{animation:rise .6s ease-out backwards}"
             "@keyframes rise{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:none}}")
    return card(1000, 400, "\n".join(body), style)


def languages(user):
    totals = {}
    colors = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in MARKUP:
                continue
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#8b949e"
    grand = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])
    top = ranked[:6]
    rest = sum(v for _, v in ranked[6:])
    if rest:
        top.append(("Other", rest))
        colors["Other"] = "#6e7681"

    body = [
        '  <text x="28" y="46" class="s" font-size="18" font-weight="700" fill="#e6edf3">Most used languages</text>',
        '  <text x="462" y="46" class="s" font-size="12" fill="#8b949e" text-anchor="end">public repos · excl. markup</text>',
        '  <clipPath id="bar"><rect x="28" y="66" width="434" height="12" rx="6"/></clipPath>',
        '  <rect x="28" y="66" width="434" height="12" rx="6" fill="#21262d"/>',
        '  <g clip-path="url(#bar)"><g class="grow">',
    ]
    x = 28.0
    for name, size in top:
        w = 434 * size / grand
        body.append(f'    <rect x="{x:.2f}" y="66" width="{w + 0.6:.2f}" height="12" fill="{esc(colors[name])}"/>')
        x += w
    body.append("  </g></g>")
    if not top:
        body.append('  <text x="28" y="120" class="s" font-size="14" fill="#8b949e">No language data yet</text>')
    for i, (name, size) in enumerate(top):
        cx = 28 + (i % 2) * 234
        cy = 116 + (i // 2) * 34
        pct = 100 * size / grand
        body.append(
            f'  <g class="fade" style="animation-delay:{0.2 + i * 0.07:.2f}s">'
            f'<circle cx="{cx + 6}" cy="{cy - 5}" r="6" fill="{esc(colors[name])}"/>'
            f'<text x="{cx + 20}" y="{cy}" class="s" font-size="15" fill="#c9d1d9">{esc(name)}</text>'
            f'<text x="{cx + 200}" y="{cy}" class="m" font-size="13" fill="#8b949e" text-anchor="end">{pct:.1f}%</text></g>'
        )
    style = (".grow{transform-origin:28px 0;animation:grow 1.2s ease-out backwards}"
             "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}")
    return card(490, 250, "\n".join(body), style)


def activity(user, days):
    total = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    recent = days[-364:]
    weeks = [recent[i:i + 7] for i in range(0, len(recent), 7)]
    values = [sum(c for _, c in w) for w in weeks]
    peak = max(values + [1])
    x0, x1, y0, y1 = 28.0, 462.0, 140.0, 214.0
    step = (x1 - x0) / max(1, len(values) - 1)
    pts = [(x0 + i * step, y1 - (v / peak) * (y1 - y0)) for i, v in enumerate(values)]
    line = "M" + " L".join("%.1f %.1f" % p for p in pts)
    area = line + " L%.1f %.1f L%.1f %.1f Z" % (x1, y1, x0, y1)

    body = [
        '  <defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3fb950" stop-opacity="0.35"/><stop offset="1" stop-color="#3fb950" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3fb950"/><stop offset="1" stop-color="#58a6ff"/></linearGradient></defs>',
        '  <text x="28" y="46" class="s" font-size="18" font-weight="700" fill="#e6edf3">Contribution activity</text>',
        '  <text x="462" y="46" class="s" font-size="12" fill="#8b949e" text-anchor="end">weekly · last 12 months</text>',
        f'  <text x="28" y="94" class="s" font-size="36" font-weight="800" fill="url(#ac)">{fmt(total)}</text>',
        '  <text x="28" y="116" class="s" font-size="13" fill="#8b949e">contributions in the last year</text>',
    ]
    for gy in (y0, (y0 + y1) / 2, y1):
        body.append(f'  <line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="#21262d" stroke-dasharray="3 4"/>')
    body.append(f'  <path d="{area}" fill="url(#area)" class="fade"/>')
    body.append(f'  <path d="{line}" fill="none" stroke="url(#ln)" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" pathLength="1000" class="draw"/>')
    pi = values.index(peak)
    px, py = pts[pi]
    anchor = "end" if px > x1 - 60 else ("start" if px < x0 + 60 else "middle")
    body.append(f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="#3fb950" stroke="#0d1117" stroke-width="2"/>')
    body.append(f'  <text x="{px:.1f}" y="{py - 10:.1f}" class="m" font-size="12" fill="#c9d1d9" text-anchor="{anchor}">peak {peak}/wk</text>')
    prev = None
    for i, w in enumerate(weeks):
        month = w[0][0].month
        if prev is not None and month != prev and i < len(weeks) - 1:
            body.append(f'  <text x="{pts[i][0]:.1f}" y="234" class="s" font-size="11" fill="#6e7681" text-anchor="middle">{MONTHS[month - 1]}</text>')
        prev = month
    style = (".draw{stroke-dasharray:1000;animation:draw 2.5s ease-out}"
             "@keyframes draw{from{stroke-dashoffset:1000}to{stroke-dashoffset:0}}")
    return card(490, 250, "\n".join(body), style)


def main():
    if "--print-query" in sys.argv:
        print(QUERY)
        return
    out = arg("--out", "dist")
    os.makedirs(out, exist_ok=True)
    user = fetch()
    days = flatten_days(user["contributionsCollection"]["contributionCalendar"])
    if not days:
        raise SystemExit("No contribution data")
    files = {
        "overview.svg": overview(user, days),
        "languages.svg": languages(user),
        "activity.svg": activity(user, days),
    }
    for name, svg in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
        print("wrote", name)


if __name__ == "__main__":
    main()
