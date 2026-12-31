import json
import os
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen

import pytest

FIXTURES = Path(__file__).resolve().parents[3] / "fixtures"
PAIRS = json.loads((FIXTURES / "pairs.json").read_text(encoding="utf-8"))


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.assets = set()
        self.html_attrs = {}
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        attrs = dict(attrs)
        if tag == "html":
            self.html_attrs = attrs
        attribute = {"link": "href", "script": "src", "img": "src"}.get(tag)
        if attribute:
            self.assets.add(attrs[attribute])


def read_files(pair, side):
    directory = FIXTURES / pair / side
    return {path.name: path.read_bytes() for path in directory.iterdir() if path.is_file()}


@pytest.mark.parametrize("pair", PAIRS, ids=lambda pair: pair["id"])
def test_fixture_pair(pair):
    pair_id = pair["id"]
    files_a = read_files(pair_id, "a")
    files_b = read_files(pair_id, "b")
    page_a = Page(files_a["index.html"].decode())
    page_b = Page(files_b["index.html"].decode())
    for page, files in ((page_a, files_a), (page_b, files_b)):
        assert {"html", "head", "body", "h1"} <= set(page.tags)
        assert page.assets == {f"./{name}" for name in files if name != "index.html"}

    if pair_id == "identical-copy":
        assert files_a == files_b
    elif pair_id == "minified-js-reformatted-css":
        assert files_a["index.html"] == files_b["index.html"]
        assert files_a["map.png"] == files_b["map.png"]
        assert len(files_a["site.js"]) > len(files_b["site.js"])
        assert files_a["site.css"] != files_b["site.css"]
    elif pair_id == "restyled-copy":
        assert page_a.tags == page_b.tags
        assert files_a["site.js"] == files_b["site.js"]
        assert files_a["map.png"] != files_b["map.png"]
        assert files_a["site.css"] != files_b["site.css"]
        assert page_b.html_attrs == {"lang": "ur", "dir": "rtl"}
        assert any("\u0600" <= char <= "\u06ff" for char in files_b["index.html"].decode())
    elif pair_id == "same-framework-independent":
        baseline = json.loads((FIXTURES / pair_id / "baseline.json").read_text())
        assert baseline["files"] == ["framework.css"]
        assert files_a["framework.css"] == files_b["framework.css"]
        assert page_a.tags != page_b.tags
    elif pair_id == "unrelated":
        assert not (page_a.assets or page_b.assets)
        assert page_a.tags != page_b.tags
    else:
        pytest.fail(f"No assertions for fixture {pair_id}")


@pytest.mark.parametrize("pair", PAIRS, ids=lambda pair: pair["id"])
def test_served_fixture_assets(pair):
    base_url = os.getenv("SITEPROOF_FIXTURES_URL")
    if not base_url:
        pytest.skip("Set SITEPROOF_FIXTURES_URL to run HTTP fixture tests")
    for side in ("a", "b"):
        for name, expected in read_files(pair["id"], side).items():
            url = f"{base_url.rstrip('/')}/{pair['id']}/{side}/{name}"
            with urlopen(url, timeout=5) as response:
                assert response.status == 200
                assert response.read() == expected
