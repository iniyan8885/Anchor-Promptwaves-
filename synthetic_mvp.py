"""Create an isolated synthetic judging snapshot and run its web application."""
import argparse
import json
import os
from pathlib import Path
import secrets
import numpy as np
import pandas as pd
from import_market import ingest
from provenance import sign

ROOT=Path(__file__).resolve().parent

def prepare():
    state=Path(os.environ.get("STATE_DIR",ROOT/"state")).resolve()
    state.mkdir(parents=True,exist_ok=True)
    key_path=state/"synthetic-signing-key"
    if not key_path.exists():
        with key_path.open("x") as f:f.write(secrets.token_hex(32))
        key_path.chmod(0o600)
    key=key_path.read_text().strip()
    print("WARNING: fixtures are signed with a rehearsal key generated on this host. It is not an organiser key, "
          "and anyone with access to this state folder can sign passages.")
    os.environ.update(ORGANISER_KEY=key,MARKET_MODE="judging",STATE_DIR=str(state),SYNTHETIC_MVP="1")
    dest=state/"synthetic_inputs"
    os.environ["SYNTHETIC_INPUT_DIR"]=str(dest)
    raw=state/"synthetic_source"
    raw.mkdir(exist_ok=True)
    rng=np.random.default_rng(2612)
    dates=pd.bdate_range(end="2025-02-21",periods=360)
    benchmark=100*np.exp(np.cumsum(rng.normal(.0002,.003,len(dates))))
    rows=[]
    for i,(code,sector) in enumerate([("A17","Industry"),("B08","Retail"),("C12","Technology"),("D21","Industry"),("E09","Retail")]):
        # Deliberately persistent relative trends exercise allocations under the existing rules.
        relative=np.cumsum(rng.normal([.0015,.0012,.001,-.001,-.0015][i],.00045,len(dates)))
        for dt,price,idx in zip(dates,benchmark*np.exp(relative),benchmark):
            rows.append((dt.date(),code,sector,round(price,6),100000+int(rng.integers(30000)),round(idx,6)))
    pd.DataFrame(rows,columns="date company sector close volume benchmark".split()).to_csv(raw/"prices.csv",index=False)
    docs=json.loads((ROOT/"demo/documents.json").read_text())
    from thesis import fixtures
    docs.extend(fixtures())
    for d in docs:
        if d.get("trusted"):d["signature"]=sign(d,key)
    (raw/"documents.json").write_text(json.dumps(docs))
    ingest(raw,dates[-1],dest)
    return state

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=int(os.environ.get("PORT",8000)))
    parser.add_argument("--host",default="127.0.0.1")
    args=parser.parse_args()
    prepare()
    import uvicorn
    uvicorn.run("app:app",host=args.host,port=args.port)
