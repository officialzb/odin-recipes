# Meta ad-spend check

A quick, simple way to check whether a list of companies is currently spending
on **Meta ads** (Facebook / Instagram / Messenger / Audience Network).

## TL;DR

Open **[`index.html`](./index.html)** in a browser and click the links. Each one
opens Meta's public **[Ad Library](https://www.facebook.com/ads/library/)**
pre-filtered to that brand's **active** ads. If you see ad cards → the brand is
**spending on Meta right now**. Zero results → no live Meta ads at the moment.

That's the whole trick: the Ad Library is Meta's legally-required transparency
record of every ad running on its platforms. It's free, public, and needs **no
login and no API key** to view. It is the ground truth for "are they spending?"

## What's in here

| File | What it is |
|------|------------|
| `index.html` | One-click check page — 72 brands, each linking to the Ad Library (all countries + US only). **Start here.** |
| `companies.csv` | The same deduplicated list with the raw Ad Library URLs, for spreadsheets / scripts. |
| `generate.py` | Rebuilds `index.html` + `companies.csv` from the brand list. Edit the list at the top and re-run. |
| `check_meta_ads_api.py` | **Optional/advanced** — automates the check into a yes/no CSV via the official Ad Library API (needs a token; EU-reach only). |

## How the check works

Each link hits the Ad Library with these filters:

- `active_status=active` — only **currently running** ads (= currently paying).
- `ad_type=all` — every ad category.
- `country=ALL` (or `US`) — catches spend in any country, or just the US.
- `q=<brand>` — matches the brand name against advertisers and ad text.

To see **past** ads too, switch the **Active** filter to **Inactive/All** on the
opened page.

## Caveats (read these before trusting a result)

1. **Keyword vs. advertiser.** These links search by brand *name*, so common-word
   brands (Gamma, Runway, Speak, Calm, Ro, Chime, Stash, Hopper, Rover, Voodoo,
   Peanut, Stan, Splice, Ladder, …) return unrelated advertisers too. Those rows
   are tagged **"confirm advertiser"** — skim the page names and match the real
   brand. For a locked-in view, click the advertiser and choose **"See ads from
   this advertiser"** (that pins their `view_all_page_id`).
2. **Active = right now.** A brand between campaigns shows 0 active ads even if it
   normally advertises. Switch to **All** to see recent history.
3. **Region.** `All countries` is the broadest yes/no. `US only` narrows to US
   delivery.
4. **Rebrands / sub-brands.** Where the source list noted an old or parent name,
   the page includes an **alt** link (e.g. Captions ↔ Mirage, Volley ↔ Weekend,
   Lensa ↔ Prisma Labs, Ro ↔ Roman).

## Regenerating the list

Edit the `COMPANIES` list at the top of `generate.py` (add/remove brands, fix a
search term, toggle the "confirm advertiser" flag) and run:

```bash
python3 generate.py
```

## Optional: automate it (official API)

`check_meta_ads_api.py` turns the manual pass into a `results_api.csv` of
yes/no answers. It uses Meta's Ad Library API, which — for **commercial** ads —
only exposes ads that delivered in the **EU** (the DSA transparency dataset). So
it reliably flags brands running EU-reaching campaigns; a US-only advertiser can
still read as "no" there. Use `index.html` for the country-agnostic truth.

```bash
export META_ACCESS_TOKEN="…"   # see the file header for how to get one
python3 check_meta_ads_api.py
```

---

Data source: the [Meta Ad Library](https://www.facebook.com/ads/library/).
