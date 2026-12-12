"""Fill each lab member's "Publications" tray from OpenAlex, by ORCID.

For every person in _data/people.yaml with an ORCID (links: orcid:), this asks
OpenAlex (https://openalex.org, a free open index of research papers) for
their 3 newest and 3 most cited works, and writes them to
_data/person_publications.yaml, which the website reads.

No account is needed. If the repository has an OPENALEX_API_KEY secret it is
used for a larger daily allowance. If a lookup fails, that person's previous
results are kept, so the site never goes blank.
"""

import json
import os
import re
import sys
from datetime import datetime
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEOPLE = os.path.join(ROOT, "_data", "people.yaml")
OUTPUT = os.path.join(ROOT, "_data", "person_publications.yaml")
# Holds the date of the last successful refresh, shown in the site footer.
REFRESHED = os.path.join(ROOT, "_data", "publications_refreshed.yaml")
ENDPOINT = "https://api.openalex.org/works"
HOW_MANY = 3
FIELDS = "id,doi,display_name,publication_year,publication_date,cited_by_count,primary_location"


def orcid_of(person):
    raw = str(((person.get("links") or {}).get("orcid")) or person.get("orcid") or "")
    match = re.search(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", raw)
    return match.group(0) if match else None


def fetch(orcid, sort):
    params = {
        "filter": f"author.orcid:https://orcid.org/{orcid},is_paratext:false",
        "sort": sort,
        "per_page": 15,
        "select": FIELDS,
    }
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if key:
        params["api_key"] = key
    url = ENDPOINT + "?" + urlencode(params, quote_via=quote, safe=":/,")
    request = Request(url, headers={"User-Agent": "lab-website-publications"})
    with urlopen(request, timeout=60) as response:
        return json.loads(response.read()).get("results", [])


def clean(work):
    source = ((work.get("primary_location") or {}).get("source") or {})
    return {
        "title": work.get("display_name") or "",
        "link": work.get("doi") or work.get("id") or "",
        "venue": source.get("display_name") or "",
        "year": str(work.get("publication_year") or ""),
        "cited_by": int(work.get("cited_by_count") or 0),
    }


def top(works):
    """First HOW_MANY works, skipping untitled ones and duplicate titles
    (e.g. a preprint and the published version of the same paper)."""
    seen, picked = set(), []
    for work in works:
        item = clean(work)
        key = re.sub(r"\W+", "", item["title"].lower())
        if not key or key in seen:
            continue
        seen.add(key)
        picked.append(item)
        if len(picked) == HOW_MANY:
            break
    return picked


def main():
    people = yaml.safe_load(open(PEOPLE, encoding="utf8")) or []
    try:
        previous = yaml.safe_load(open(OUTPUT, encoding="utf8")) or {}
    except FileNotFoundError:
        previous = {}

    results, failures = {}, 0
    for person in people:
        orcid = orcid_of(person)
        if not orcid:
            continue
        try:
            results[orcid] = {
                "name": person.get("name"),
                "recent": top(fetch(orcid, "publication_date:desc")),
                "cited": top(fetch(orcid, "cited_by_count:desc")),
            }
            print(f"{person.get('name')}: {len(results[orcid]['recent'])} works")
        except Exception as error:
            failures += 1
            print(f"{person.get('name')}: lookup failed ({error}); keeping previous data")
            if orcid in previous:
                results[orcid] = previous[orcid]

    with open(OUTPUT, "w", encoding="utf8") as file:
        file.write("# DO NOT EDIT: generated weekly from OpenAlex by person-pubs/fetch.py\n")
        file.write("# A person appears here once their ORCID is in _data/people.yaml (see UPDATING.md)\n\n")
        yaml.safe_dump(results, file, sort_keys=False, allow_unicode=True)
    print(f"Wrote {len(results)} people ({failures} lookups failed)")

    # Only move the footer's "publications refreshed" date when at least one
    # lookup actually worked, so a total OpenAlex outage doesn't claim freshness.
    if len(results) > failures:
        today = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
        with open(REFRESHED, "w", encoding="utf8") as file:
            file.write("# DO NOT EDIT: set by person-pubs/fetch.py after each publication refresh\n")
            file.write(f"date: '{today}'\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
