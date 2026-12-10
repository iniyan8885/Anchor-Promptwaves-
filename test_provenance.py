"""Source authentication (BUILD step 36): signatures decide trust in judging mode, and the importer enforces it.
Offline. Uses temp folders only."""
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pandas as pd

import provenance
from import_market import ingest

KEY = "test-organiser-key"
DOC = {"id": "A17-filing-p1", "company": "A17", "date": "2024-01-01", "trusted": True,
       "text": "Revenue rose 12% in Q1."}


def test_signature_verifies_and_tampering_is_detected():
    signed = dict(DOC, signature=provenance.sign(DOC, KEY))
    assert provenance.verified(signed, KEY)
    assert not provenance.verified(dict(signed, text="Revenue rose 21% in Q1."), KEY)
    assert not provenance.verified(signed, "wrong-key")
    assert not provenance.verified(dict(DOC), KEY)  # unsigned


def test_judging_mode_ignores_an_unsigned_trust_label():
    signed = dict(DOC, id="A17-filing-p2")
    signed["signature"] = provenance.sign(signed, KEY)
    unsigned, good = provenance.apply_trust([dict(DOC), signed], "judging", key=KEY)
    assert unsigned["trusted"] is False and unsigned["trust_basis"] == "unverified"
    assert good["trusted"] is True and good["trust_basis"] == "organiser signature"


def test_judging_mode_refuses_to_run_without_a_key():
    try:
        provenance.apply_trust([DOC], "judging", key="")
    except RuntimeError:
        return
    raise AssertionError("judging mode must require ORGANISER_KEY")


def test_fixture_mode_keeps_its_label_and_says_so():
    (doc,) = provenance.apply_trust([dict(DOC)], "demo", key=None)
    assert doc["trusted"] is True and doc["trust_basis"] == "fixture label"


def _source(tmp, docs):
    src = Path(tmp) / "src"
    src.mkdir()
    pd.DataFrame({"date": ["2024-01-02", "2024-01-03"], "company": ["A17", "A17"], "sector": ["Tech", "Tech"],
                  "close": [10.0, 11.0], "volume": [100, 120], "benchmark": [1.0, 1.0]}).to_csv(src / "prices.csv", index=False)
    (src / "documents.json").write_text(json.dumps(docs), encoding="utf8")
    return src


def test_importer_rejects_an_unsigned_trusted_passage():
    with tempfile.TemporaryDirectory() as tmp:
        src = _source(tmp, [DOC])
        with patch.dict(os.environ, {"ORGANISER_KEY": KEY}):
            try:
                ingest(src, pd.Timestamp("2024-01-03"), Path(tmp) / "out", check=True)
            except ValueError as error:
                assert "organiser signature" in str(error)
                return
    raise AssertionError("unsigned trusted passage was accepted")


def test_importer_accepts_a_signed_trusted_passage():
    with tempfile.TemporaryDirectory() as tmp:
        src = _source(tmp, [dict(DOC, signature=provenance.sign(DOC, KEY))])
        with patch.dict(os.environ, {"ORGANISER_KEY": KEY}):
            ingest(src, pd.Timestamp("2024-01-03"), Path(tmp) / "out", check=True)


def test_every_field_is_covered_by_the_signature():
    # event, shock_only, type, scenario and origin change how a passage is used, so they must be signed too.
    base = dict(DOC, event="rate_hike", shock_only=True, type="news", scenario="filing", origin="A17 filing")
    signed = dict(base, signature=provenance.sign(base, KEY))
    assert provenance.verified(signed, KEY)
    for field, value in [("event", "rate_cut"), ("shock_only", False), ("type", "filing"),
                         ("scenario", "one-time"), ("origin", "rumour")]:
        assert not provenance.verified(dict(signed, **{field: value}), KEY), field
    removed = {k: v for k, v in signed.items() if k != "event"}
    assert not provenance.verified(removed, KEY)
    added = dict(signed, extra="x")
    assert not provenance.verified(added, KEY)


def test_flipped_policy_event_is_not_trusted_after_signing():
    base = dict(DOC, id="policy-01", event="rate_hike", shock_only=True, type="policy")
    signed = dict(base, signature=provenance.sign(base, KEY))
    flipped = dict(signed, event="rate_cut")
    (doc,) = provenance.apply_trust([flipped], "judging", key=KEY)
    assert doc["trusted"] is False and doc["trust_basis"] == "unverified"


def test_snapshot_refuses_tampering_after_import():
    with tempfile.TemporaryDirectory() as tmp:
        src = _source(tmp, [dict(DOC, signature=provenance.sign(DOC, KEY))])
        dest = Path(tmp) / "out"
        with patch.dict(os.environ, {"ORGANISER_KEY": KEY}):
            ingest(src, pd.Timestamp("2024-01-03"), dest)
        (revision,) = (dest / "snapshots").iterdir()
        assert provenance.snapshot_revision(revision) == revision.name
        docs_file = revision / "documents.json"
        docs_file.write_text(docs_file.read_text(encoding="utf8").replace("rose 12%", "rose 21%"), encoding="utf8")
        assert provenance.snapshot_revision(revision) != revision.name


def test_snapshot_price_tampering_is_detected():
    with tempfile.TemporaryDirectory() as tmp:
        src = _source(tmp, [])
        dest = Path(tmp) / "out"
        with patch.dict(os.environ, {"ORGANISER_KEY": KEY}):
            ingest(src, pd.Timestamp("2024-01-03"), dest)
        (revision,) = (dest / "snapshots").iterdir()
        prices = revision / "prices.csv"
        prices.write_text(prices.read_text(encoding="utf8").replace("10.0", "9.0"), encoding="utf8")
        assert provenance.snapshot_revision(revision) != revision.name


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
