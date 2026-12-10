"""End-to-end counterfactual evaluation on an isolated, signed synthetic snapshot."""
import asyncio,json,os,tempfile
from pathlib import Path
import httpx
from synthetic_mvp import prepare
from thesis import QUESTION,TRANSCRIPTS

async def evaluate():
    import app
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app.app),base_url="http://test") as c:
        runs={}
        for scenario in ["filing",*TRANSCRIPTS]:
            r=await c.post("/run",json={"company":"A17","scenario":scenario,"question":QUESTION})
            r.raise_for_status()
            d=r.json();runs[scenario]=d
            ids={doc["id"] for doc in d["evidence"]}
            assert not any("A17-scenario-"+k in ids for k in TRANSCRIPTS if k!=scenario)
        report={}
        for k in TRANSCRIPTS:
            r=await c.get("/compare/"+runs["filing"]["id"]+"/"+runs[k]["id"])
            r.raise_for_status();v=r.json()
            assert v["same_question"] and len(v["claim_changes"])==4
            report[k]={"engine":runs[k]["engine"],"changes":{row["role"]:row["changed_fields"] for row in v["claim_changes"]},"probability_diff":v["probability_diff"],"claims":v["claim_changes"]}
        return report

def test_counterfactual_workflow(tmp_path, monkeypatch):
    # Collected by pytest: isolated state, a fresh app import in judging mode, and the same assertions as the script.
    import sys
    for key in ["STATE_DIR","MARKET_MODE","SYNTHETIC_MVP","ORGANISER_KEY","SYNTHETIC_INPUT_DIR"]:
        monkeypatch.setenv(key, os.environ.get(key,""))
    monkeypatch.setenv("STATE_DIR",str(tmp_path))
    saved=sys.modules.pop("app",None)
    try:
        prepare()
        results=asyncio.run(evaluate())
    finally:
        sys.modules.pop("app",None)
        if saved is not None:sys.modules["app"]=saved
    changed={role:fields for role,fields in results["one-time"]["changes"].items() if fields}
    assert set(changed)=={"bear"}
    for name in ("renewal","office"):
        assert not any(results[name]["changes"].values()) and results[name]["probability_diff"]==0.0

if __name__=="__main__":
    with tempfile.TemporaryDirectory() as root:
        os.environ["STATE_DIR"]=root
        prepare()
        results=asyncio.run(evaluate())
        Path("thesis-results.json").write_text(json.dumps(results,indent=2))
        for name,r in results.items():print(name,r["changes"],r["probability_diff"])
