"""Regression: an admitted rate CUT must not be reported as a hike.
Only a hike (shock_dir > 0) may reduce equity, label itself as a hike, or raise stress."""
import re
from evidence import admissibility_gate, policy

CUT = "RBI lowered the repo rate by 25 bps effective 2026-06-01."
HIKE = "RBI raised the repo rate by 50 bps effective 2026-06-01."
TRUSTED = [{"id": "t-cut", "text": CUT, "trusted": True},
           {"id": "t-hike", "text": HIKE, "trusted": True}]


def test_admitted_cut_parses_as_cut():
    assert policy(CUT)[4] == -1


def test_authenticated_cut_is_admitted_and_untrusted_cut_is_not():
    assert admissibility_gate(CUT, TRUSTED, cutoff="2026-12-10")[0] == "ADMIT"
    assert admissibility_gate(CUT, [], cutoff="2026-12-10")[0] == "QUARANTINE"


def test_shock_labels_and_stress_use_hike_flag_not_any_shock():
    src = open("app.py", encoding="utf-8").read()
    assert "hike = shock_dir > 0" in src
    for pattern in (
        r'rate_stress = 0\.08 \* equity_weight if hike else',
        r'if hike else "Standard exposure rules applied\."',
        r'Verified policy shock reduced equity exposure\." if hike else',
        r'"shock_multiplier":\.75 if hike else 1\.',
    ):
        assert re.search(pattern, src), pattern
    # equity scale itself must stay hike-only
    assert "equity_scale = 0.75 if (shock and shock_dir > 0) else 1.0" in src
