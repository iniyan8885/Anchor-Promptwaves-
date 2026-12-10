"""Debate graph: the rebuttal round runs only on disagreement, rebuttals are kept apart from reviews,
and the Judge returns exactly one decision per claim. Offline: a mock provider obeys the real prompts."""
import asyncio
import json as codec
import os
from unittest.mock import patch

import httpx

from debate import debate

DOC = {"id": "A17-filing-p1", "company": "A17", "date": "2024-01-01", "trusted": True,
       "text": "Revenue rose 12% in Q1."}
CLAIM = "Revenue rose 12% (A17-filing-p1)."


def provider(review_verdict="supported", revision=CLAIM, log=None):
    class Provider:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, url, headers, json):
            system = json["messages"][0]["content"]
            if "Audit the target claim" in system:
                kind = "review"
                reply = {"verdict": review_verdict, "id": DOC["id"], "reason": "Reviewer " + review_verdict + "."}
            elif "Revise your claim" in system:
                kind = "rebuttal"
                reply = ({"id": DOC["id"], "claim": revision} if revision
                         else {"id": None, "claim": "Insufficient evidence"})
            else:
                kind = "opening"
                reply = {"id": DOC["id"], "claim": CLAIM}
            if log is not None:
                log.append(kind)
            return httpx.Response(200, request=httpx.Request("POST", url),
                                  json={"choices": [{"message": {"content": codec.dumps(reply)}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}})
    return Provider()


async def run(p):
    with patch.dict(os.environ, {"LLM_MODEL": "test", "LLM_API_KEY": "test"}), \
         patch("debate.httpx.AsyncClient", return_value=p):
        return await debate([DOC], question="revenue")


def test_no_disagreement_means_no_rebuttal_round():
    log = []
    _, _, reviews, judge, engine = asyncio.run(run(provider("supported", log=log)))
    assert log.count("rebuttal") == 0 and log.count("review") == 4, log
    assert len(judge["retrieval_trace"]) == 8
    assert judge["rebuttals"] == []
    assert len(judge["decisions"]) == 4
    assert all(d["decision"] == "retained" for d in judge["decisions"])
    assert len(reviews) == 4  # reviews are never mixed with rebuttals


def test_challenged_claims_get_one_rebuttal_and_one_decision_each():
    log = []
    _, _, _, judge, _ = asyncio.run(run(provider("contradicted", log=log)))
    assert log.count("review") == 4 and log.count("rebuttal") == 4, log
    assert len(judge["retrieval_trace"]) == 12  # 4 openings + 4 reviews + 4 rebuttals
    assert len(judge["rebuttals"]) == 4
    assert len(judge["decisions"]) == 4, judge["decisions"]  # no duplicates
    assert all(d["decision"] == "retained" for d in judge["decisions"])
    assert all(d["reason"].startswith("Revised after challenge") for d in judge["decisions"])


def test_unrevised_challenge_stays_withheld():
    _, _, _, judge, _ = asyncio.run(run(provider("contradicted", revision=None)))
    assert judge["rebuttals"] == []
    assert len(judge["decisions"]) == 4
    assert all(d["decision"] == "withheld" for d in judge["decisions"])


def test_revision_must_pass_the_same_checks_as_an_original_claim():
    _, _, _, judge, _ = asyncio.run(run(provider("contradicted", revision="Profit rose 12% (A17-filing-p1).")))
    assert all(d["decision"] == "withheld" for d in judge["decisions"])
    assert all("metric" in d["reason"] for d in judge["decisions"]), judge["decisions"]


def test_local_mode_runs_eight_steps_and_no_rebuttal():
    with patch.dict(os.environ, clear=False):
        os.environ.pop("LLM_API_KEY", None)
        _, _, _, judge, engine = asyncio.run(debate([DOC], question="revenue"))
    assert engine.startswith("Local"), engine
    assert len(judge["retrieval_trace"]) == 8
    assert judge["rebuttals"] == []


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
