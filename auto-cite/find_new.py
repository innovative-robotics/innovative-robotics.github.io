"""Add the PI's new papers to _data/sources.yaml automatically, from OpenAlex.

Runs before auto-cite.py. It looks up every work linked to the PI's ORCID
(the person with role "pi" in _data/people.yaml) in OpenAlex
(https://openalex.org, a free open index of research papers) and appends any
paper whose DOI isn't in sources.yaml yet, marked "auto: true".

Nothing is ever removed or changed. To keep a paper off the website, set
"hidden: true" on its entry (or untick it in Pages CMS) instead of deleting
it; a deleted entry would just be added back next week.

Skipped: preprints (e.g. arXiv), datasets and other non-papers, works with no
DOI, and works whose title matches one already listed (e.g. the same paper
under a second DOI). If OpenAlex can't be reached, nothing changes.
"""

import json
import os
import re
import sys
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEOPLE = os.path.join(ROOT, "_data", "people.yaml")
SOURCES = os.path.join(ROOT, "_data", "sources.yaml")
CITATIONS = os.path.join(ROOT, "_data", "citations.yaml")
ENDPOINT = "https://api.openalex.org/works"
PAPER_TYPES = "article|book-chapter|review|letter|book"
SKIP_DOI_PREFIXES = ("10.48550/",)  # arXiv preprints


def norm_doi(value):
    value = str(value or "").strip().lower()
    value = re.sub(r"^(doi:|https?://(dx\.)?doi\.org/)", "", value)
    return value


def norm_title(value):
    return re.sub(r"\W+", "", str(value or "").lower())


def pi_orcid():
    for person in yaml.safe_load(open(PEOPLE, encoding="utf8")) or []:
        if person.get("role") == "pi":
            raw = str((person.get("links") or {}).get("orcid") or "")
            match = re.search(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]", raw)
            if match:
                return match.group(0), person.get("name")
    return None, None


def fetch_all(orcid):
    works, cursor = [], "*"
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    while cursor:
        params = {
            "filter": f"author.orcid:https://orcid.org/{orcid},type:{PAPER_TYPES},has_doi:true,is_paratext:false",
            "select": "doi,display_name,type,publication_date",
            "per_page": 100,
            "cursor": cursor,
        }
        if key:
            params["api_key"] = key
        url = ENDPOINT + "?" + urlencode(params, quote_via=quote, safe=":/,|*")
        request = Request(url, headers={"User-Agent": "lab-website-auto-cite"})
        with urlopen(request, timeout=60) as response:
            page = json.loads(response.read())
        works += page.get("results", [])
        cursor = (page.get("meta") or {}).get("next_cursor")
        if not page.get("results"):
            break
    return works


def main():
    orcid, name = pi_orcid()
    if not orcid:
        print("No ORCID for the PI in people.yaml; skipping")
        return 0
    try:
        works = fetch_all(orcid)
    except Exception as error:
        print(f"OpenAlex lookup failed ({error}); sources.yaml unchanged")
        return 0

    text = open(SOURCES, encoding="utf8").read()
    sources = yaml.safe_load(text) or []
    known_dois = {norm_doi(s.get("id")) for s in sources}
    # also treat commented-out DOIs (e.g. ones waiting to resolve) as known
    known_dois |= {norm_doi(m) for m in re.findall(r"#\s*-\s*id:\s*(\S+)", text)}
    try:
        citations = yaml.safe_load(open(CITATIONS, encoding="utf8")) or []
    except FileNotFoundError:
        citations = []
    known_titles = {norm_title(c.get("title")) for c in citations}

    added = []
    for work in sorted(works, key=lambda w: w.get("publication_date") or ""):
        doi = norm_doi(work.get("doi"))
        title = norm_title(work.get("display_name"))
        if not doi or doi.startswith(SKIP_DOI_PREFIXES) or doi in known_dois:
            continue
        if title and title in known_titles:
            continue
        known_dois.add(doi)
        known_titles.add(title)
        added.append((doi, work.get("display_name")))

    print(f"{name}: {len(works)} works in OpenAlex, {len(added)} new")
    if added:
        if not text.endswith("\n"):
            text += "\n"
        for doi, title in added:
            print(f"  + {doi}  {title}")
            text += f"\n- id: {doi}\n  auto: true\n"
        open(SOURCES, "w", encoding="utf8").write(text)
        write_notice(added)
    return 0


def write_notice(added):
    """Write the body of the "new paper" GitHub issue (the workflow opens it,
    and GitHub emails it to the assignee)."""
    path = os.environ.get("NEW_PAPERS_FILE")
    if not path:
        return
    lines = [
        f"{len(added)} new paper(s) were found in OpenAlex and added to the website:",
        "",
    ]
    for doi, title in added:
        lines.append(f"- **{title}**: https://doi.org/{doi}")
    lines += [
        "",
        "They'll show up in the Publications section of https://innovative-robotics.github.io in a few minutes.",
        "",
        "**Please upload an image for each one:** open https://app.pagescms.org, choose this repository, "
        "go to **Publications (added automatically)**, find the paper by its DOI, and use the **Image** field.",
        "",
        "If a paper shouldn't be on the website, tick **Hide this paper on the website** instead of deleting it.",
        "Close this issue once you're done.",
    ]
    open(path, "w", encoding="utf8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
