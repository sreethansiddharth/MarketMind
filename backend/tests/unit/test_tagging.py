from app.services.tagging import tag_text


def types(title, body=""):
    return {t.type for t in tag_text(title, body)}


def test_oil_spike_needs_oil_and_rise():
    assert "oil_spike" in types("Brent crude surges 5% on supply fears")
    assert "oil_spike" not in types("Crude oil stocks reviewed by committee")


def test_war_and_oil_multi_tag():
    assert {"war", "oil_spike"} <= types(
        "Missile strikes lift Brent crude prices as war fears grow"
    )


def test_rbi_case_sensitive_and_rate():
    assert "rate_decision" in types("RBI cuts repo rate by 25 bps")
    assert "rate_decision" not in types(
        "He was fed up with the delay"
    )  # lowercase 'fed' is not the Fed


def test_budget_election_disaster():
    assert "budget" in types("Union Budget: finance minister cuts fiscal deficit target")
    assert "election" in types("Exit poll results move markets before vote counting")
    assert "disaster" in types("Cyclone and floods disrupt ports")


def test_gold_move():
    assert "gold_move" in types("Gold hits record high as investors seek safety")
    assert "gold_move" not in types("Gold medal for Indian wrestler")


def test_no_tag_for_irrelevant_text():
    assert tag_text("Local cricket club wins trophy") == []


def test_confidence_title_beats_body_and_is_capped():
    title = tag_text("RBI repo rate cut: monetary policy decision")[0]
    body_only = tag_text("Markets calm", "The RBI announced something")[0]
    assert title.confidence > body_only.confidence
    assert title.confidence <= 0.9


def test_matched_keywords_are_recorded():
    t = tag_text("RBI cuts repo rate")[0]
    assert "RBI" in t.matched and "repo rate" in t.matched
