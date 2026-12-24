import pytest

from app.services.glossary import REQUIRED_KEYS, GlossaryTerm, load_terms


def test_all_required_terms_present():
    assert REQUIRED_KEYS <= load_terms().keys()


def test_terms_are_valid_models_and_cross_references_resolve():
    terms = load_terms()
    for t in terms.values():
        assert isinstance(t, GlossaryTerm)
        assert t.plain_explanation and t.example
        assert all(r in terms for r in t.related_terms)


def test_every_indicator_glossary_key_exists():
    from app.services.indicators import INDICATORS

    for info in INDICATORS.values():
        assert info.glossary_key in load_terms()


@pytest.mark.parametrize("bad", ["buy now", "guaranteed return", "you should buy", "sure profit"])
def test_glossary_never_gives_advice_language(bad):
    text = " ".join(t.plain_explanation.lower() for t in load_terms().values())
    assert bad not in text
