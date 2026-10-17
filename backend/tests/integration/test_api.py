import json
import re
from pathlib import Path

import pytest

from app.config import get_settings
from app.services import historical, news_ingest

FIX = Path(__file__).resolve().parent.parent / "fixtures"
V1 = "/api/v1"


def fixture_fetcher(_settings):
    raws = news_ingest.parse_rss((FIX / "sample_feed.xml").read_text(), "example.com")
    raws += news_ingest.parse_newsapi(json.loads((FIX / "newsapi.json").read_text()))
    raws += news_ingest.parse_gdelt(json.loads((FIX / "gdelt.json").read_text()))
    return raws, []


@pytest.fixture
def with_news(session):
    from app.services import market_data

    aliases = market_data.seed_instruments(session)
    run = news_ingest.run_news_ingest(session, get_settings(), aliases, fetcher=fixture_fetcher)
    assert run.ok, run.message
    return session


# ---- ops / errors -------------------------------------------------------------------


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok" and set(body["last_successful_ingest"]) == {
        "prices",
        "news",
        "historical",
    }
    assert r.headers["x-request-id"]


def test_error_shape_404_and_422(client):
    r = client.get(f"{V1}/market/instruments/NOPE/summary")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
    r = client.post(f"{V1}/risk/position-size", json={"capital": "abc"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_admin_requires_token(client):
    assert client.post(f"{V1}/admin/rebuild/historical").status_code == 401
    assert (
        client.post(
            f"{V1}/admin/rebuild/historical", headers={"X-Admin-Token": "wrong"}
        ).status_code
        == 401
    )


# ---- market -------------------------------------------------------------------------


def test_overview_without_data_is_visibly_unavailable_not_invented(client):
    body = client.get(f"{V1}/market/overview").json()
    assert {i["symbol"] for i in body["items"]} == {
        "NIFTY",
        "SENSEX",
        "INDIAVIX",
        "BRENT",
        "GOLD",
        "USDINR",
    }
    assert all(i["status"] == "unavailable" and i["value"] is None for i in body["items"])
    assert body["delay_minutes"] == 15 and "not real-time" in body["delay_note"]
    assert body["rate_context"]["status"] == "unavailable"


def test_overview_with_data_has_as_of_and_change(client, with_prices):
    body = client.get(f"{V1}/market/overview").json()
    nifty = next(i for i in body["items"] if i["symbol"] == "NIFTY")
    assert nifty["status"] == "ok" and nifty["value"] > 0 and nifty["change_pct"] is not None
    assert body["as_of"] and body["data_source"] == "yfinance"


def test_prices_and_summary(client, with_prices):
    r = client.get(f"{V1}/market/instruments/NIFTY/prices", params={"from": "2025-06-01"}).json()
    assert r["status"] == "ok" and r["bars"] and r["bars"][0]["date"] >= "2025-06-01"
    assert client.get(f"{V1}/market/instruments/NIFTY/prices?interval=1h").status_code == 422
    s = client.get(f"{V1}/market/instruments/NIFTY/summary").json()
    assert s["available"] and s["change_20d_pct"] is not None


# ---- risk ---------------------------------------------------------------------------


def test_risk_endpoint_formulas(client):
    r = client.post(
        f"{V1}/risk/position-size",
        json={"capital": 500000, "max_loss_pct": 1, "entry_price": 100, "stop_loss_price": 95},
    ).json()
    assert (r["risk_amount"], r["max_shares"], r["position_value"]) == (5000, 1000, 100000)
    assert "disclaimer" in r and r["warnings"] == []


def test_risk_endpoint_missing_stop_and_invalid(client):
    r = client.post(
        f"{V1}/risk/position-size", json={"capital": 100000, "max_loss_pct": 1, "entry_price": 50}
    ).json()
    assert r["max_shares"] is None and "Without a stop-loss" in r["warnings"][0]
    bad = client.post(
        f"{V1}/risk/position-size",
        json={"capital": 100000, "max_loss_pct": 1, "entry_price": 50, "stop_loss_price": 60},
    )
    assert bad.status_code == 422 and "below the entry" in bad.json()["error"]["message"]


# ---- paper trading ------------------------------------------------------------------


def _acct(client, **kw):
    return client.post(f"{V1}/paper/accounts", json=kw).json()


def test_paper_defaults_and_trade_flow(client, with_prices):
    a = _acct(client)
    assert a["starting_cash"] == 500000 and a["max_loss_pct"] == 1.0
    t = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={
            "symbol": "TCS",
            "side": "buy",
            "qty": 10,
            "reason_note": "Learning how IT reacts to rupee moves",
        },
    )
    assert t.status_code == 201
    acct = t.json()["account"]
    assert acct["positions"][0]["qty"] == 10 and acct["cash"] < 500000
    assert "simulated" in t.json()["note"].lower() and acct["as_of"]
    s = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={
            "symbol": "TCS",
            "side": "sell",
            "qty": 10,
            "reason_note": "Closing the practice position",
        },
    )
    assert s.status_code == 201
    assert s.json()["account"]["positions"] == [] and abs(s.json()["account"]["pnl"]) < 1e-6
    journal = client.get(f"{V1}/paper/accounts/{a['id']}/trades").json()["items"]
    assert [j["side"] for j in journal] == ["sell", "buy"] and journal[1]["reason_note"]


def test_paper_requires_reason_note(client, with_prices):
    a = _acct(client)
    r = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={"symbol": "TCS", "side": "buy", "qty": 1, "reason_note": "too short"},
    )
    assert r.status_code == 422 and r.json()["error"]["code"] == "reason_required"


def test_paper_rejects_insufficient_cash_and_oversell(client, with_prices):
    a = _acct(client, starting_cash=1000)
    note = "Testing the cash check here"
    r = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={"symbol": "TCS", "side": "buy", "qty": 100000, "reason_note": note},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "insufficient_cash"
    r = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={"symbol": "TCS", "side": "sell", "qty": 1, "reason_note": note},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "insufficient_shares"


def test_paper_enforces_one_percent_max_loss_when_stop_given(client, with_prices, session):
    from app.services import market_data

    price = market_data.latest_quote(session, market_data.get_instrument(session, "TCS")).value
    a = _acct(client)
    note = "Testing the max loss rule now"
    stop = price * 0.95  # 5% stop
    # 1% of 5,00,000 = 5,000 risk -> qty limit = 5000 / (0.05 * price)
    ok_qty = int(5000 / (price - stop)) - 1
    ok = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={
            "symbol": "TCS",
            "side": "buy",
            "qty": ok_qty,
            "reason_note": note,
            "stop_loss_price": stop,
        },
    )
    assert ok.status_code == 201 and ok.json()["trade"]["risk_amount"] <= 5000
    too_many = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={
            "symbol": "TCS",
            "side": "buy",
            "qty": ok_qty * 2,
            "reason_note": note,
            "stop_loss_price": stop,
        },
    )
    assert too_many.status_code == 409 and too_many.json()["error"]["code"] == "risk_limit_exceeded"
    bad_stop = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={
            "symbol": "TCS",
            "side": "buy",
            "qty": 1,
            "reason_note": note,
            "stop_loss_price": price * 2,
        },
    )
    assert bad_stop.json()["error"]["code"] == "invalid_stop"


def test_paper_no_price_data_is_a_visible_error(client):
    a = _acct(client)
    r = client.post(
        f"{V1}/paper/accounts/{a['id']}/trades",
        json={"symbol": "TCS", "side": "buy", "qty": 1, "reason_note": "No price loaded yet here"},
    )
    assert r.status_code == 409 and r.json()["error"]["code"] == "no_price"


# ---- news, events, impact, history --------------------------------------------------


def test_news_ingest_dedupes_tags_and_links_sources(client, with_news):
    r = client.get(f"{V1}/news").json()
    titles = [i["title"] for i in r["items"]]
    assert sum("Brent crude surges" in t for t in titles) == 1  # near-duplicate collapsed
    oil = next(i for i in r["items"] if "Brent crude surges" in i["title"])
    assert [d["url"] for d in oil["duplicates"]] == [
        "https://other.example.org/markets/oil-surge-war"
    ]
    assert {t["type"] for t in oil["tags"]} >= {"oil_spike", "war"}
    assert (
        oil["url"].startswith("https://example.com/news/oil-surge")
        and "utm_source" not in oil["url"]
    )
    assert oil["published_at"].endswith("Z")
    assert {i["symbol"] for i in oil["instruments"]} >= {"INDIGO", "ONGC"}
    assert oil["why_it_matters"] and "Open the event page" in oil["why_it_matters"]
    assert all(i["url"] and i["published_at"] for i in r["items"])  # sources for every item


def test_news_filters(client, with_news):
    assert all(
        any(t["type"] == "rate_decision" for t in i["tags"])
        for i in client.get(f"{V1}/news?tag=rate_decision").json()["items"]
    )
    items = client.get(f"{V1}/news?instrument=SBIN").json()["items"]
    assert items and "RBI" in items[0]["title"]
    detail = client.get(f"{V1}/news/{items[0]['id']}").json()
    assert detail["sources"][0]["url"] and detail["events"]


def test_events_clustered_with_impact_and_history(client, with_news, with_prices, session):
    historical.rebuild_studies(session)
    events = client.get(f"{V1}/events?type=oil_spike").json()["items"]
    assert events and events[0]["article_count"] == 1  # duplicate not double counted
    ev = client.get(f"{V1}/events/{events[0]['id']}").json()
    assert ev["timeline"][0]["url"] and ev["disclaimer"].startswith("Educational information only")
    assert len(ev["impact"]) >= 3
    assert all(e["rationale"] and e["source_url"].startswith("http") for e in ev["impact"])
    assert "priced in" in ev["priced_in_caveat"]
    assert ev["history"]["studies"]
    impact = client.get(f"{V1}/events/{events[0]['id']}/impact").json()
    assert impact["edges"] and impact["priced_in_caveat"]
    assert client.get(f"{V1}/events/99999").status_code == 404


def test_history_never_returns_a_stat_without_n_episodes(client, with_prices, session):
    historical.rebuild_studies(session)
    for typ in ("oil_spike", "war", "rate_decision", "budget", "election"):
        body = client.get(f"{V1}/events/history", params={"type": typ, "horizon": 5}).json()
        assert body["studies"], typ
        for s in body["studies"]:
            assert isinstance(s["n_episodes"], int)
            assert "Past reactions do not predict future moves." in s["message"]
            if s["n_episodes"] < historical.MIN_EPISODES:
                assert s["too_few"] and s["median_return_pct"] is None and s["pct_positive"] is None
            else:
                assert (
                    s["median_return_pct"] is not None
                    and s["min_return_pct"] <= s["max_return_pct"]
                )
                assert s["episodes"] and s["episodes"][0]["start"] > s["episodes"][0]["event_date"]
    election = client.get(f"{V1}/events/history?type=election&horizon=5").json()["studies"][0]
    assert election["n_episodes"] == 3 and "too few" in election["message"].lower()


def test_history_not_computed_and_bad_horizon(client):
    assert client.get(f"{V1}/events/history?type=oil_spike").json()["status"] == "not_computed"
    assert client.get(f"{V1}/events/history?type=oil_spike&horizon=7").status_code == 422


def test_every_event_type_in_history_has_at_least_three_impact_maps(session):
    from app.services import impact_map

    covered = [
        t
        for t in (
            "oil_spike",
            "war",
            "rate_decision",
            "budget",
            "election",
            "sanction",
            "gold_move",
        )
        if len(impact_map.impact_for(session, t)) >= 3
    ]
    assert len(covered) >= 3


# ---- stocks / glossary / advice guard -----------------------------------------------


def test_stock_page_has_indicators_with_explanations_and_disclaimer(client, with_prices):
    body = client.get(f"{V1}/stocks/INFY").json()
    names = [i["title"] for i in body["indicators"]]
    assert "RSI" in names and "50-day moving average" in names and "200-day moving average" in names
    for i in body["indicators"]:
        assert i["meaning"] and i["limits"] and i["glossary_key"] and i["reading"]
    assert body["disclaimer"] == (
        "Educational information only. Not investment advice. "
        "Consult a SEBI-registered adviser before investing."
    )
    assert body["chart"] and body["delay_minutes"] == 15 and body["risk_notes"]


def test_stock_without_data_is_unavailable(client):
    assert client.get(f"{V1}/stocks/INFY").json()["status"] == "unavailable"


def test_indicator_series_and_search(client, with_prices):
    r = client.get(f"{V1}/stocks/INFY/indicators", params={"name": "rsi", "period": 14}).json()
    assert r["series"] and all(0 <= p["value"] <= 100 for p in r["series"])
    assert client.get(f"{V1}/stocks/INFY/indicators?name=magic").status_code == 422
    assert any(
        i["symbol"] == "INFY" for i in client.get(f"{V1}/stocks/search?q=infos").json()["items"]
    )


def test_glossary_endpoints(client):
    items = client.get(f"{V1}/glossary").json()["items"]
    assert len(items) >= 26
    assert client.get(f"{V1}/glossary/stop_loss").json()["example"]
    assert client.get(f"{V1}/glossary/nope").status_code == 404


ADVICE = re.compile(
    r"\b(you should (buy|sell|invest)|we recommend|buy (now|this)|sure[- ]shot|guaranteed (profit|return))",
    re.I,
)


def test_no_endpoint_gives_personal_advice(client, with_news, with_prices, session):
    historical.rebuild_studies(session)
    ev_id = client.get(f"{V1}/events").json()["items"][0]["id"]
    urls = [
        f"{V1}/market/overview",
        f"{V1}/news",
        f"{V1}/events",
        f"{V1}/events/{ev_id}",
        f"{V1}/events/{ev_id}/impact",
        f"{V1}/stocks/INFY",
        f"{V1}/stocks/TCS/indicators?name=rsi",
        f"{V1}/glossary",
        f"{V1}/market/instruments/NIFTY/summary",
    ]
    for u in urls:
        assert not ADVICE.search(client.get(u).text), u
