"""Source authentication (BUILD step 36).

In judging mode a document is trusted only when an organiser signature covers every field of the document
except the signature itself and the derived trust_basis label. A `trusted` label the file sets about itself is
not enough, and neither is an unsigned change to metadata such as event, shock_only, type, scenario or origin. Demo and development
fixtures keep their labels, and every document records which basis it was trusted on, so a fixture
label is never mistaken for an authenticated source.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path

# Only the signature itself and the derived trust_basis label are left out. Everything else is signed,
# including metadata that changes meaning (event, shock_only, type, scenario, origin).
UNSIGNED_FIELDS = ("signature", "trust_basis")


def payload(doc):
    body = {k: v for k, v in doc.items() if k not in UNSIGNED_FIELDS}
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf8")


def snapshot_revision(folder):
    """Recompute a snapshot's revision from its files, using the same formula as import_market.ingest."""
    folder = Path(folder)
    return hashlib.sha256((folder / "prices.csv").read_bytes() + b"\0" + (folder / "documents.json").read_bytes()).hexdigest()


def sign(doc, key):
    """Organiser-side helper. The key never ships with the project."""
    return hmac.new(key.encode("utf8"), payload(doc), hashlib.sha256).hexdigest()


def verified(doc, key):
    signature = doc.get("signature")
    return bool(key and signature and doc.get("trusted") is True
                and hmac.compare_digest(str(signature), sign(doc, key)))


def apply_trust(docs, mode, key=None):
    """Return copies of the documents with `trusted` decided by provenance, not by the file's own label."""
    key = os.getenv("ORGANISER_KEY") if key is None else key
    if mode == "judging" and not key:
        raise RuntimeError("ORGANISER_KEY must be set in judging mode: trusted sources need an organiser signature")
    out = []
    for doc in docs:
        doc = dict(doc)
        if mode == "judging":
            doc["trusted"] = verified(doc, key)
            doc["trust_basis"] = "organiser signature" if doc["trusted"] else "unverified"
        else:
            doc["trust_basis"] = "fixture label"
        out.append(doc)
    return out


if __name__ == "__main__":
    # Organiser-side: python provenance.py documents.json signed.json  (reads ORGANISER_KEY from the environment)
    import sys
    key = os.environ.get("ORGANISER_KEY")
    if not key or len(sys.argv) != 3:
        raise SystemExit("usage: ORGANISER_KEY=... python provenance.py <documents.json> <signed.json>")
    with open(sys.argv[1], encoding="utf8") as f:
        docs = json.load(f)
    signed = [dict(d, signature=sign(d, key)) if d.get("trusted") is True else d for d in docs]
    with open(sys.argv[2], "w", encoding="utf8") as f:
        json.dump(signed, f, ensure_ascii=False, indent=2)
    print(f"signed {sum(1 for d in docs if d.get('trusted') is True)} trusted passages")
