#!/usr/bin/env python3
"""
Generate a one-click Meta Ad Library check page (index.html) and companies.csv
from a single deduplicated brand list.

The Meta Ad Library (https://www.facebook.com/ads/library/) is the public,
free, no-login source of truth for whether ANY advertiser is currently running
ads on Facebook / Instagram / Messenger / Audience Network. If a brand has
"active" ads there, they are — by definition — currently paying to run Meta ads.

This script just builds deep links that open the Ad Library pre-filtered to:
  - active ads only        (active_status=active  -> "are they spending NOW")
  - every ad category      (ad_type=all)
  - every country          (country=ALL           -> catches spend anywhere)
  - matched by brand name  (q=<brand>)

Run:  python3 generate.py
Out:  index.html, companies.csv  (in this folder)
"""

from urllib.parse import quote
from datetime import date, datetime, timezone
import csv
import html

# (display name, primary search term, alternate term or None, verify_identity)
# verify_identity=True  -> the term is a common word, so keyword results will be
# noisy; confirm the advertiser is actually the brand you mean.
COMPANIES = [
    ("ElevenLabs",            "ElevenLabs",        None,                  False),
    ("Perplexity",            "Perplexity",        None,                  False),
    ("Character.AI",          "Character.AI",      "Character AI",        False),
    ("Photoroom",             "Photoroom",         None,                  False),
    ("Mirage (fka Captions)", "Captions",          "Mirage",              True),
    ("OpusClip",              "OpusClip",          "Opus Clip",           False),
    ("Gamma",                 "Gamma",             "Gamma app",           True),
    ("Runway",                "Runway",            "RunwayML",            True),
    ("HeyGen",                "HeyGen",            None,                  False),
    ("Cleo",                  "Cleo",              "Meet Cleo",           True),
    ("Speak",                 "Speak",             "Speak language",      True),
    ("Leonardo.Ai (Canva)",   "Leonardo.Ai",      "Leonardo AI",         False),
    ("Cal AI",                "Cal AI",            "Alinea",              True),
    ("ELSA (ELSA Speak)",     "ELSA Speak",        "ELSA",                False),
    ("Luzia",                 "Luzia",             None,                  False),
    ("RIZZ",                  "Rizz",              "Rizz app",            True),
    ("Weekend (fka Volley)",  "Volley",            "Weekend",             True),
    ("Prisma Labs (Lensa)",   "Lensa",             "Prisma Labs",         False),
    ("Pika",                  "Pika",              "Pika Labs",           True),
    ("Synthesia",             "Synthesia",         None,                  False),
    ("Lovable",               "Lovable",           None,                  True),
    ("Noom",                  "Noom",              None,                  False),
    ("Calm",                  "Calm",              "Calm app",            True),
    ("WHOOP",                 "WHOOP",             None,                  False),
    ("Oura",                  "Oura",              "Oura Ring",           False),
    ("Hims & Hers",           "Hims & Hers",       "Hims",                False),
    ("Flo Health",            "Flo Health",        "Flo period tracker",  True),
    ("BetterMe",              "BetterMe",          None,                  False),
    ("Simple (fasting)",      "Simple fasting",    "Simple Life",         True),
    ("Eight Sleep",           "Eight Sleep",       None,                  False),
    ("Hallow",                "Hallow",            "Hallow prayer",       True),
    ("Rise Science",          "RISE Sleep",        "Rise Science",        True),
    ("Strava",                "Strava",            None,                  False),
    ("Natural Cycles",        "Natural Cycles",    None,                  False),
    ("Fitbod",                "Fitbod",            None,                  False),
    ("Ro",                    "Ro",                "Roman health",        True),
    ("FitOn",                 "FitOn",             None,                  False),
    ("Sleep Cycle",           "Sleep Cycle",       None,                  False),
    ("Bumble",                "Bumble",            None,                  False),
    ("Hinge",                 "Hinge",             None,                  False),
    ("Grindr",                "Grindr",            None,                  False),
    ("Feeld",                 "Feeld",             None,                  False),
    ("Duolingo",              "Duolingo",          None,                  False),
    ("Babbel",                "Babbel",            None,                  False),
    ("Headway",               "Headway",           "Headway app",         True),
    ("Blinkist",              "Blinkist",          None,                  False),
    ("Preply",                "Preply",            None,                  False),
    ("Imprint",               "Imprint",           "Imprint learning",    True),
    ("MasterClass",           "MasterClass",       None,                  False),
    ("Rocket Money",          "Rocket Money",      None,                  False),
    ("Acorns",                "Acorns",            None,                  False),
    ("Chime",                 "Chime",             "Chime banking",       True),
    ("Stash",                 "Stash",             "Stash invest",        True),
    ("Public.com",            "Public.com",        "Public investing",    True),
    ("The Fabulous",          "Fabulous",          "The Fabulous",        True),
    ("Picsart",               "Picsart",           None,                  False),
    ("Linktree",              "Linktree",          None,                  False),
    ("AllTrails",             "AllTrails",         None,                  False),
    ("Ladder",                "Ladder",            "Ladder workout",      True),
    ("Co-Star",               "Co-Star",           "Costar astrology",    True),
    ("Hopper",                "Hopper",            "Hopper travel",       True),
    ("Rover",                 "Rover",             "Rover pet",           True),
    ("Voodoo",                "Voodoo",            "Voodoo games",        True),
    ("Moises",                "Moises",            "Moises app",          False),
    ("SoundCloud",            "SoundCloud",        None,                  False),
    ("Flighty",               "Flighty",           None,                  False),
    ("Peanut",                "Peanut",            "Peanut app",          True),
    ("Stan",                  "Stan.store",        "Stan creator",        True),
    ("Komoot",                "Komoot",            None,                  False),
    ("VSCO",                  "VSCO",              None,                  False),
    ("Splice",                "Splice",            "Splice music",        True),
    ("Tinybeans",             "Tinybeans",         None,                  False),
]


def lib_url(term, country="ALL", status="active"):
    """Build a Meta Ad Library deep link for a search term."""
    q = quote(term)
    return (
        f"https://www.facebook.com/ads/library/?active_status={status}"
        f"&ad_type=all&country={country}&q={q}"
        f"&search_type=keyword_unordered&media_type=all"
    )


def write_csv(path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            ["company", "search_term", "alt_term", "verify_identity",
             "all_countries_active_url", "us_active_url"]
        )
        for name, term, alt, verify in COMPANIES:
            w.writerow(
                [name, term, alt or "", "yes" if verify else "no",
                 lib_url(term, "ALL"), lib_url(term, "US")]
            )


def write_html(path):
    rows = []
    for i, (name, term, alt, verify) in enumerate(COMPANIES, 1):
        flag = (
            '<span class="flag" title="Common word — keyword results will be '
            'noisy; confirm the advertiser is the brand you mean.">confirm advertiser</span>'
            if verify else ""
        )
        alt_link = (
            f'<a class="alt" href="{html.escape(lib_url(alt))}" target="_blank" '
            f'rel="noopener">alt: {html.escape(alt)}</a>'
            if alt else ""
        )
        rows.append(f"""      <tr>
        <td class="num">{i}</td>
        <td class="name">{html.escape(name)}{flag}</td>
        <td class="links">
          <a class="btn primary" href="{html.escape(lib_url(term, "ALL"))}" target="_blank" rel="noopener">All countries</a>
          <a class="btn" href="{html.escape(lib_url(term, "US"))}" target="_blank" rel="noopener">US only</a>
          {alt_link}
        </td>
      </tr>""")

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    table = "\n".join(rows)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meta Ad Spend Check — {len(COMPANIES)} companies</title>
<style>
  :root {{ --bg:#0b0d12; --card:#151922; --line:#242a36; --txt:#e6e9ef; --mut:#8a93a6; --accent:#3b82f6; --warn:#f5a623; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--txt); font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; }}
  .wrap {{ max-width:900px; margin:0 auto; padding:32px 20px 80px; }}
  h1 {{ font-size:24px; margin:0 0 6px; }}
  .sub {{ color:var(--mut); margin:0 0 20px; }}
  .how {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px 18px; margin:0 0 24px; }}
  .how b {{ color:var(--txt); }}
  .how p {{ margin:8px 0; color:var(--mut); }}
  .how code {{ background:#0b0d12; border:1px solid var(--line); border-radius:5px; padding:1px 6px; color:#cbd3e1; }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ text-align:left; padding:10px 8px; border-bottom:1px solid var(--line); vertical-align:middle; }}
  th {{ color:var(--mut); font-weight:600; font-size:12px; text-transform:uppercase; letter-spacing:.04em; position:sticky; top:0; background:var(--bg); }}
  .num {{ color:var(--mut); width:34px; }}
  .name {{ font-weight:600; }}
  .links {{ text-align:right; white-space:nowrap; }}
  .btn {{ display:inline-block; text-decoration:none; color:var(--txt); background:var(--card); border:1px solid var(--line); border-radius:8px; padding:6px 11px; margin-left:6px; font-size:13px; }}
  .btn:hover {{ border-color:var(--accent); }}
  .btn.primary {{ background:var(--accent); border-color:var(--accent); color:#fff; }}
  .alt {{ display:inline-block; margin-left:8px; font-size:12px; color:var(--mut); text-decoration:none; }}
  .alt:hover {{ color:var(--accent); text-decoration:underline; }}
  .flag {{ display:inline-block; margin-left:8px; font-size:11px; color:var(--warn); border:1px solid rgba(245,166,35,.4); border-radius:20px; padding:1px 8px; vertical-align:middle; }}
  .foot {{ color:var(--mut); font-size:12px; margin-top:26px; }}
  a {{ color:var(--accent); }}
</style>
</head>
<body>
  <div class="wrap">
    <h1>Meta ad-spend check &middot; {len(COMPANIES)} companies</h1>
    <p class="sub">Click a link — it opens Meta's public Ad Library filtered to <b>active</b> ads. Any results = the brand is currently running Meta ads.</p>

    <div class="how">
      <p><b>How to read it.</b> Each link opens the <a href="https://www.facebook.com/ads/library/" target="_blank" rel="noopener">Meta Ad Library</a> pre-filtered to <b>active ads, all categories</b>. If you see ad cards, that advertiser is <b>spending on Meta right now</b>. "0 results" for an active search means no live Meta ads at this moment.</p>
      <p><b>All countries vs US only.</b> <code>All countries</code> catches spend anywhere; <code>US only</code> narrows to US delivery. Use "All" for a yes/no, "US" if you only care about US spend.</p>
      <p><b><span style="color:var(--warn)">confirm advertiser</span> tag.</b> That brand's name is a common word, so keyword results include unrelated advertisers. Skim the page names and match the real brand (or click the advertiser to pin it via "See ads from this advertiser").</p>
      <p><b>Want history, not just live?</b> On the opened page switch <b>Active</b> → <b>Inactive/All</b> (top filter) to see past ads too.</p>
    </div>

    <table>
      <thead><tr><th>#</th><th>Company</th><th class="links">Open Ad Library</th></tr></thead>
      <tbody>
{table}
      </tbody>
    </table>

    <p class="foot">Generated {generated} &middot; {len(COMPANIES)} unique brands (deduplicated from the source list) &middot; Data source: Meta Ad Library, which is the public transparency record for all Facebook/Instagram ads.</p>
  </div>
</body>
</html>
"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    write_csv(os.path.join(here, "companies.csv"))
    write_html(os.path.join(here, "index.html"))
    print(f"Wrote index.html and companies.csv for {len(COMPANIES)} companies.")
    print("Sample URL:", lib_url(COMPANIES[0][1]))
