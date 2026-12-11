"""Add the PI's new papers to _data/sources.yaml automatically, from OpenAlex.

Runs before auto-cite.py. It looks up every work by the PI (the person with role "pi" in
_data/people.yaml, found by their ORCID and exact name) in OpenAlex
(https://openalex.org, a free open index of research papers) and appends any
paper whose DOI isn't in sources.yaml yet, marked "auto: true".

Nothing is ever removed or changed. To keep a paper off the website, set
"hidden: true" on its entry (or untick it in Pages CMS) instead of deleting
it; a deleted entry would just be added back next week.

Preprints (arXiv, SSRN, OSF) are included and marked "preprint: true", unless
the published version is already listed; when a published version appears
later, its preprint gets "hidden: true". Skipped: datasets and other
non-papers, works with no DOI, and works whose title matches one already
listed. If OpenAlex can't be reached, nothing changes.
"""

import difflib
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
PAPER_TYPES = "article|conference-paper|book-chapter|review|letter|book|preprint"


def norm_doi(value):
    value = str(value or "").strip().lower()
    value = re.sub(r"^(doi:|https?://(dx\.)?doi\.org/)", "", value)
    return value


def norm_title(value):
    return re.sub(r"\W+", "", str(value or "").lower())


def same_paper(a, b, preprint=False):
    """Rough title match: the same title, nearly the same title, or (for a
    preprint) the same short name before the colon, e.g. "TinZr: ...". """
    na, nb = norm_title(a), norm_title(b)
    if not na or not nb:
        return False
    if na == nb or difflib.SequenceMatcher(None, na, nb).ratio() >= 0.85:
        return True
    if preprint and ":" in a and ":" in b:
        pa, pb = norm_title(a.split(":")[0]), norm_title(b.split(":")[0])
        return len(pa) >= 4 and pa == pb
    return False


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
    listed = [(norm_doi(c.get("id")), c.get("title") or "") for c in citations]
    preprint_ids = {norm_doi(x.get("id")) for x in sources if x.get("preprint") and not x.get("hidden")}

    added, hide = [], []
    # published papers first, so a preprint of one is recognised as a duplicate
    order = sorted(works, key=lambda w: (w.get("type") == "preprint", w.get("publication_date") or ""))
    for work in order:
        doi = norm_doi(work.get("doi"))
        title = work.get("display_name") or ""
        is_preprint = work.get("type") == "preprint"
        if not doi or doi in known_dois:
            continue
        matches = [d for d, t in listed if same_paper(title, t, preprint=is_preprint)]
        if is_preprint and matches:
            continue
        # a newly published paper replaces its preprint: hide the preprint
        hide += [d for d in matches if d in preprint_ids]
        if matches and not any(d in preprint_ids for d in matches):
            continue
        known_dois.add(doi)
        listed.append((doi, title))
        added.append((doi, title, is_preprint))

    print(f"{name}: {len(works)} works in OpenAlex, {len(added)} new, {len(hide)} preprints replaced")
    if not added and not hide:
        return 0
    for doi in hide:
        print(f"  hiding preprint {doi} (published version found)")
        text = re.sub(rf"(\n- id: {re.escape(doi)}\n(?:  .*\n)*?)(  preprint: true\n)",
                      lambda m: m.group(1) + m.group(2) + "  hidden: true\n", text, flags=re.I)
    if not text.endswith("\n"):
        text += "\n"
    for doi, title, is_preprint in added:
        print(f"  + {doi}  {title}")
        text += f"\n- id: {doi}\n  title: {json.dumps(' '.join(re.sub(r'<[^>]+>', '', str(title)).split()), ensure_ascii=False)}\n  auto: true\n" + ("  preprint: true\n" if is_preprint else "")
    open(SOURCES, "w", encoding="utf8").write(text)
    if added:
        write_notice([(d, t) for d, t, _ in added])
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
