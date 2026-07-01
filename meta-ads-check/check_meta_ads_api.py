#!/usr/bin/env python3
"""
OPTIONAL / ADVANCED: bulk-check Meta ad spend via the official Ad Library API.

This turns the manual click-through (index.html) into an automated yes/no CSV.
It reads companies.csv and, for each brand, asks Meta's Ad Library API whether
there are ACTIVE ads, then writes results_api.csv.

------------------------------------------------------------------------------
IMPORTANT — what this can and can't see
------------------------------------------------------------------------------
The Ad Library API returns *commercial* (non-political) ads only for ads that
delivered in the EU — this is the transparency data Meta is required to expose
under the EU Digital Services Act (DSA). So this script detects brands that run
ads reaching the EU. That covers most global consumer apps, but a brand that
advertises ONLY in the US (never the EU) may show 0 here even though it is
spending. For a country-agnostic ground-truth check, use index.html (the web
Ad Library shows all countries with no API/token needed).

------------------------------------------------------------------------------
Setup (one time)
------------------------------------------------------------------------------
1. Confirm your identity for the Ad Library at https://www.facebook.com/ID
   (upload a government ID; approval takes ~1-3 business days).
2. Create an app at https://developers.facebook.com/ and add the
   "Ad Library API" product.
3. Generate an access token (a 60-day user token, or a non-expiring system-user
   token with ads_archive scope for recurring runs).
4. Export it and run:

       export META_ACCESS_TOKEN="EAAB...your token..."
       python3 check_meta_ads_api.py

Rate limit is ~200 calls/hour/token; this script sleeps between calls.
Docs: https://www.facebook.com/ads/library/api/
"""

import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API_VERSION = "v21.0"
ENDPOINT = f"https://graph.facebook.com/{API_VERSION}/ads_archive"

# EU/EEA countries whose ad delivery Meta must expose for ALL (commercial) ads.
EU_COUNTRIES = ["DE", "FR", "IT", "ES", "NL", "IE", "PL", "SE", "BE", "AT",
                "DK", "FI", "PT", "GR", "CZ", "RO", "HU"]

SLEEP_SECONDS = 1.0   # be gentle with the 200/hour limit
HERE = os.path.dirname(os.path.abspath(__file__))
IN_CSV = os.path.join(HERE, "companies.csv")
OUT_CSV = os.path.join(HERE, "results_api.csv")


def query(term, token):
    """Return (count_on_first_page, sample_page_names, error_or_None)."""
    params = {
        "search_terms": term,
        "ad_type": "ALL",
        "ad_active_status": "ACTIVE",
        "ad_reached_countries": json.dumps(EU_COUNTRIES),
        "fields": "id,page_name,ad_delivery_start_time",
        "limit": "50",
        "access_token": token,
    }
    url = ENDPOINT + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            payload = json.load(resp)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e)["error"]["message"]
        except Exception:
            msg = f"HTTP {e.code}"
        return 0, [], msg
    except Exception as e:  # noqa: BLE001
        return 0, [], str(e)

    data = payload.get("data", [])
    names = sorted({row.get("page_name", "") for row in data if row.get("page_name")})
    return len(data), names[:5], None


def main():
    token = os.environ.get("META_ACCESS_TOKEN")
    if not token:
        sys.exit("ERROR: set META_ACCESS_TOKEN (see the header of this file).")

    if not os.path.exists(IN_CSV):
        sys.exit("ERROR: companies.csv not found — run generate.py first.")

    with open(IN_CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    results = []
    for i, row in enumerate(rows, 1):
        company, term = row["company"], row["search_term"]
        count, names, err = query(term, token)
        spending = "yes" if count > 0 else ("error" if err else "no")
        print(f"[{i:>2}/{len(rows)}] {company:<24} "
              f"{'ADS FOUND' if count else ('ERR' if err else 'none')}"
              f"{'  -> ' + ', '.join(names) if names else ''}"
              f"{'  (' + err + ')' if err else ''}")
        results.append({
            "company": company,
            "search_term": term,
            "spending_eu_reach": spending,
            "active_ads_on_first_page": count,
            "sample_advertiser_pages": "; ".join(names),
            "error": err or "",
        })
        time.sleep(SLEEP_SECONDS)

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    found = sum(1 for r in results if r["spending_eu_reach"] == "yes")
    print(f"\nDone. {found}/{len(results)} brands have active EU-reaching ads. "
          f"Wrote {OUT_CSV}")
    print("Note: brands that advertise only outside the EU can still show 'no' "
          "here — confirm those with index.html (all countries, no token).")


if __name__ == "__main__":
    main()
