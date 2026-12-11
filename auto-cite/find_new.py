"""Add the PI's new papers to _data/sources.yaml automatically, from OpenAlex.

Runs before auto-cite.py. It looks up every work by the PI (the person with role "pi" in
_data/people.yaml, found by their ORCID and exact name) in OpenAlex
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
PAPER_TYPES = "article|conference-paper|book-chapter|review|letter|book"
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


def get(path, params):
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if key:
        params = dict(params, api_key=key)
    url = f"https://api.openalex.org/{path}?" + urlencode(params, quote_via=quote, safe=":/,|*")
    request = Request(url, headers={"User-Agent": "lab-website-auto-cite"})
    with urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def author_ids(orcid, name):
    """OpenAlex author profiles for the PI: the one tied to their ORCID, plus
    any profile with exactly their name (OpenAlex sometimes splits one person
    into several profiles, and many papers aren't linked to the ORCID)."""
    ids = set()
    for author in get("authors", {"filter": f"orcid:https://orcid.org/{orcid}", "per_page": 25}).get("results", []):
        ids.add(author["id"].rsplit("/", 1)[-1])
    if name:
        for author in get("authors", {"search": name, "per_page": 25}).get("results", []):
            if norm_title(author.get("display_name")) == norm_title(name):
                ids.add(author["id"].rsplit("/", 1)[-1])
    return sorted(ids)


def fetch_all(orcid, name=None):
    ids = author_ids(orcid, name)
    print(f"OpenAlex author profiles: {', '.join(ids) or 'none'}")
    if not ids:
        return []
    works, cursor = [], "*"
    while cursor:
        page = get("works", {
            "filter": f"author.id:{'|'.join(ids)},type:{PAPER_TYPES},has_doi:true,is_paratext:false",
            "select": "doi,display_name,type,publication_date",
            "per_page": 100,
            "cursor": cursor,
        })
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
        works = fetch_all(orcid, name)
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
