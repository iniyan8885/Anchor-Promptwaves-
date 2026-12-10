"""Deterministic checks (direction, periods, grounding) and type-balanced retrieval.
Offline: pure functions only, so it runs without a provider key."""
import retrieval
from debate import clean_structured, summarise_usage
from debate import decide, failure_reason, direction, periods
from evidence import facts

FILING = {"id": "A17-filing-p1", "company": "A17", "date": "2024-01-01", "trusted": True,
          "text": "Revenue rose 12% in FY 24."}


def reason(text, quote, source_text=None):
    doc = dict(FILING, text=source_text or quote)
    target = {"role": "Bull", "claim_id": "bull", "id": doc["id"], "quote": quote, "argument": text}
    return failure_reason([doc], {doc["id"]: doc}, target)


def test_quote_saying_rose_and_fell_does_not_block_a_correct_fall():
    # Previously the quote was classed 'up' because 'rose' came first, so a correct 'fell' claim was rejected.
    quote = "Sales rose in Q1 but costs fell."
    assert direction(quote) is None
    assert reason("Costs fell in Q1.", quote) == ""


def test_opposite_direction_is_still_rejected():
    r = reason("Sales rose in Q1.", "Sales fell in Q1 versus the previous quarter.")
    assert r and "irection" in r, r


def test_period_must_appear_in_the_quote_not_elsewhere_in_the_source():
    # Q2 exists in the source but not in the quote, so the claim is not supported by its citation.
    r = reason("Revenue rose in Q2.", "Revenue rose in Q1.", source_text="Revenue rose in Q1. Guidance for Q2 was raised.")
    assert r and "period" in r, r


def test_fiscal_year_notation_is_normalised():
    assert periods("FY 24") == periods("FY24") == periods("fy2024") == {"fy24"}
    assert facts("Revenue rose 12% in FY 24.")["period"] == {"fy24"}
    assert reason("Revenue rose 12% in FY24.", "Revenue rose 12% in FY 24.") == ""


def test_grounding_check_rejects_vague_claims_in_the_judge():
    judge = decide([FILING], [{"role": "Bull", "claim_id": "bull", "id": FILING["id"],
                               "quote": FILING["text"], "argument": "The company looks very strong."}],
                   [{"role": "Bear", "target_claim_id": "bull", "target_claim": "x",
                     "verdict": "supported_as_quoted", "argument": "ok", "id": FILING["id"], "quote": FILING["text"]}])
    assert judge["decisions"][0]["decision"] == "withheld"
    assert judge["decisions"][0]["reason"] == "Claim shares too little content with its quote."


def test_retrieval_keeps_a_filing_when_news_scores_higher():
    # Type balance must survive the final ranking: a lower-scoring filing still gets one of k slots.
    docs = [{"id": f"news-{i}", "company": "A17", "text": "sales rose sales rose profit growth"} for i in range(6)]
    docs.append({"id": "A17-filing-p1", "company": "A17", "text": "sales rose once"})
    ids = [d["id"] for d in retrieval.search(docs, "sales rose profit", k=3)]
    assert "A17-filing-p1" in ids, ids


def test_retrieval_is_deterministic_and_breaks_ties_on_id():
    docs = [{"id": f"news-{i}", "company": "A17", "text": "same words here"} for i in (3, 1, 2)]
    first = [d["id"] for d in retrieval.search(docs, "same words", k=3)]
    assert first == [d["id"] for d in retrieval.search(docs, "same words", k=3)]
    assert first == sorted(first)


def test_doc_type_is_inferred_from_passage_id():
    assert retrieval.doc_type({"id": "A17-filing-p1"}) == "filing"
    assert retrieval.doc_type({"id": "news-4"}) == "news"
    assert retrieval.doc_type({"id": "price-window-A17"}) == "other"
    assert retrieval.doc_type({"id": "x", "source_type": "transcript"}) == "transcript"


def reason_s(text, quote, structured):
    doc = dict(FILING, text=quote)
    target = {"role": "Bull", "claim_id": "bull", "id": doc["id"], "quote": quote, "argument": text, "structured": structured}
    return failure_reason([doc], {doc["id"]: doc}, target)


def test_structured_direction_disagreeing_with_claim_text_is_rejected():
    assert reason_s("Sales fell in Q1.", "Sales fell in Q1.", {"direction": "up"}) == "Structured direction and claim text disagree."


def test_structured_value_must_appear_in_the_quote():
    assert reason_s("Revenue rose 12% in Q1.", "Revenue rose 12% in Q1.", {"direction": "up", "value": "15"}) == \
        "Structured value not found in the cited passage."


def test_structured_fields_pass_when_they_match_the_quote():
    assert reason_s("Revenue rose 12% in Q1.", "Revenue rose 12% in Q1.",
                    {"direction": "up", "value": "12", "period": "Q1", "metric": "revenue"}) == ""


def test_malformed_structured_fields_are_dropped():
    assert clean_structured({"direction": "sideways", "value": 12, "metric": "revenue"}) == {"metric": "revenue"}
    assert clean_structured("not a dict") is None


def test_usage_summary_counts_calls_tokens_and_stages():
    s = summarise_usage([{"stage": "opening", "prompt": 10, "completion": 2},
                         {"stage": "review", "prompt": 7, "completion": 1}])
    assert s == {"calls": 2, "prompt_tokens": 17, "completion_tokens": 3, "by_stage": {"opening": 1, "review": 1}}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
