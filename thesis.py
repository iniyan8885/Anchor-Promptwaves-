"""Compare corresponding analyst slots; roles can select a different claim between runs."""
from typing import Literal

Scenario = Literal["none","filing","one-time","renewal","office"]
QUESTION="Does this quarter's revenue growth look repeatable?"
TRANSCRIPTS={
    "one-time":"Revenue growth came primarily from a one-time implementation contract. The customer has no recurring commitment.",
    "renewal":"The customer signed a three-year renewal for the recurring service that contributed to revenue growth.",
    "office":"The registered office moved to a new address during the quarter."
}

def fixtures():
    rows=[("filing","filing","Revenue rose 12% year over year this quarter."),*[(k,"transcript",v) for k,v in TRANSCRIPTS.items()]]
    return [dict(id="A17-scenario-"+name,company="A17",date="2025-02-21",trusted=True,scenario=name,type=kind,text=text) for name,kind,text in rows]

def decisions(run):
    opening={c["claim_id"]:c for c in run.get("opening",[])}
    revisions={c["target_claim_id"]:c for c in run.get("rebuttals",[])}
    evidence={d["id"]:d["text"] for d in run.get("evidence",[])}
    result={}
    for decision in run.get("judge",{}).get("decisions",[]):
        cid=decision["claim_id"]
        reviewed=revisions.get(cid,opening.get(cid,{}))
        ref=reviewed.get("id")
        result[cid]={"opening":opening.get(cid,{}).get("argument"),"claim":decision["claim"],
                     "decision":decision["decision"],"review":decision["reason"],"revised":cid in revisions,
                     "source":ref,"passage":evidence.get(ref),"review_source":decision.get("evidence_id")}
    return result

def delta(a,b):
    before,after=decisions(a),decisions(b)
    rows=[]
    for role in sorted(before.keys()|after.keys()):
        old,new=before.get(role),after.get(role)
        fields=[k for k in ("claim","decision","source","review","review_source") if (old or {}).get(k)!=(new or {}).get(k)]
        rows.append(dict(role=role,changed_fields=fields,before=old,after=new))
    return rows
