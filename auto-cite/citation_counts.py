# look up citation counts for each publication from OpenAlex (https://openalex.org)
# a free, open index of scholarly works. no account is needed; if the repository
# has an OPENALEX_API_KEY secret it is used for a larger daily allowance.

import json
import os
import re
from urllib.parse import quote
from urllib.request import Request, urlopen

from util import log

endpoint = "https://api.openalex.org/works/doi:"


def get_doi(citation):
    """Pull a DOI out of a citation's id or link, if there is one."""
    for value in [citation.get("id", ""), citation.get("link", "")]:
        match = re.search(r"(10\.\d{4,9}/\S+)", str(value))
        if match:
            return match.group(1)
    return None


def lookup(doi):
    url = endpoint + quote(doi.lower(), safe="/")
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        url += "?api_key=" + quote(key)
    request = Request(url, headers={"User-Agent": "lab-website-auto-cite"})
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read()).get("cited_by_count")


def add_citation_counts(new_citations, old_citations):
    # previous counts, so a failed lookup keeps the last known number
    previous = {c.get("id"): c.get("cited_by") for c in old_citations or []}

    for citation in new_citations:
        doi = get_doi(citation)
        count = None
        if doi:
            try:
                count = lookup(doi)
                log(f"{doi}: cited {count} times", 3)
            except Exception as e:
                log(f"{doi}: couldn't get citation count ({e})", 3, "yellow")
        if count is None:
            count = previous.get(citation.get("id")) or citation.get("cited_by") or 0
        citation["cited_by"] = int(count)
