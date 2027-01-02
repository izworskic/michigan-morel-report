import json
import re
from pathlib import Path

CREATOR_ID = "https://chrisizworski.com/#person"
CREATOR_HOME = "https://chrisizworski.com/"
CREATOR_PROFILE = "https://chrisizworski.com/chris-izworski/"
PUBLIC = Path(__file__).resolve().parents[1] / "public"

expected = {
    "index.html",
    "chris-izworski.html",
    "when-morels-come-up.html",
    "false-morels.html",
    "where-morels-grow.html",
    "indicator-plants.html",
    "southern-michigan.html",
    "central-michigan.html",
    "northern-lower.html",
    "eastern-up.html",
    "western-up.html",
}
actual = {path.name for path in PUBLIC.glob("*.html")}
assert actual == expected, f"unexpected generated page set: {sorted(actual)}"

homepage = (PUBLIC / "index.html").read_text(encoding="utf-8")
home_h1s = re.findall(r"<h1\b[^>]*>([\s\S]*?)</h1>", homepage, re.IGNORECASE)
assert len(home_h1s) == 1, f"index.html: expected one readable h1, found {len(home_h1s)}"
home_h1_text = re.sub(r"<[^>]+>", "", home_h1s[0]).strip()
assert home_h1_text == "Michigan Morel Report", f"index.html: unexpected h1 text {home_h1_text!r}"
assert '<h1 class="brand" style="margin:0">Michigan Morel Report</h1>' in homepage, "index.html: the existing visible brand must be the h1"

for path in sorted(PUBLIC.glob("*.html")):
    html = path.read_text(encoding="utf-8")
    if path.name != "index.html":
        assert '<span class="brand">Michigan Morel Report</span>' in html, f"{path.name}: keep the shared brand as a non-heading on child pages"
    match = re.search(r'<script type="application/ld\+json">([\s\S]*?)</script>', html)
    assert match, f"{path.name}: missing JSON-LD"
    data = json.loads(match.group(1))
    graph = data.get("@graph", [data])
    people = [node for node in graph if node.get("@type") == "Person"]
    assert len(people) == 1, f"{path.name}: expected one Person node"
    assert people[0].get("@id") == CREATOR_ID, f"{path.name}: incorrect Person ID"
    assert people[0].get("name") == "Chris Izworski", f"{path.name}: incorrect Person name"
    assert people[0].get("url") == CREATOR_HOME, f"{path.name}: Person.url must be the homepage"
    content_nodes = [node for node in graph if node.get("@type") in {"WebSite", "WebPage", "Article"}]
    assert content_nodes, f"{path.name}: expected a content node"
    for node in content_nodes:
        for field in ("author", "publisher"):
            ref = node.get(field)
            assert isinstance(ref, dict) and ref.get("@id") == CREATOR_ID, f"{path.name}: {node.get('@type')} needs canonical {field} reference"

    defined_ids = {node.get("@id") for node in graph if node.get("@id")}
    for node in graph:
        for field in ("author", "publisher", "creator"):
            value = node.get(field)
            values = value if isinstance(value, list) else [value]
            for ref in values:
                if isinstance(ref, dict) and ref.get("@id"):
                    assert ref["@id"] in defined_ids, f"{path.name}: dangling {field} reference {ref['@id']}"
    assert f'href="{CREATOR_PROFILE}">Chris Izworski</a>' in html, f"{path.name}: missing visible profile credit"
    footer = re.search(r"<footer\b[^>]*>([\s\S]*?)</footer>", html)
    assert footer and f'href="{CREATOR_PROFILE}">Chris Izworski</a>' in footer.group(1), f"{path.name}: visible credit must be in the footer"

print(f"Morel creator identity checks passed for {len(actual)} generated pages.")
