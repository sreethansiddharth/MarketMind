from pathlib import Path

from app.services import news_ingest as ni

FIX = Path(__file__).resolve().parent.parent / "fixtures"


def test_normalize_url_strips_tracking_and_fragment():
    assert (
        ni.normalize_url("HTTPS://Example.com/a/b/?utm_source=x&id=3#top")
        == "https://example.com/a/b?id=3"
    )


def test_jaccard_and_threshold():
    a = ni.title_tokens("Brent crude surges 5% as Middle East war fears grow")
    b = ni.title_tokens("Brent crude surges 5% as Middle East war fears grow - Reuters")
    c = ni.title_tokens("RBI keeps repo rate unchanged")
    assert ni.jaccard(a, b) > ni.JACCARD_THRESHOLD
    assert ni.jaccard(a, c) < 0.2
    assert ni.jaccard(set(), a) == 0.0


def test_content_hash_ignores_case_and_spacing():
    assert ni.content_hash("Hello  World", "x") == ni.content_hash("hello world", "X")


def test_parse_rss_skips_items_without_date_and_cleans_html():
    items = ni.parse_rss((FIX / "sample_feed.xml").read_text(), "example.com")
    assert len(items) == 3
    assert "<p>" not in items[0].excerpt


def test_parse_newsapi_and_gdelt():
    import json

    n = ni.parse_newsapi(json.loads((FIX / "newsapi.json").read_text()))
    assert len(n) == 1 and n[0].publisher == "Example Wire"
    g = ni.parse_gdelt(json.loads((FIX / "gdelt.json").read_text()))
    assert g[0].published_at.year == 2025 and g[0].language == "en"


def test_alias_matching_short_aliases_are_case_sensitive():
    table = ni.build_alias_table({"ITC": ["itc"], "RELIANCE": ["reliance"], "SBIN": ["sbi"]})
    hit = ni.match_instruments("Reliance rallies, ITC steady", "", table)
    assert hit == {"RELIANCE": 0.9, "ITC": 0.9}
    assert ni.match_instruments("the itc of it", "", table) == {}
    assert ni.match_instruments("Markets", "SBI gained", table) == {"SBIN": 0.6}
