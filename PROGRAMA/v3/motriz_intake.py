"""LOTE50 -> MOTRIZ native inbox adapter (candidate, no IO or dispatch).
Only explicit, independently verified ideas from an authorized extractor may
produce *metadata* inbox records. The current miner's structural descriptors
are not ideas, contracts, proofs or authorization. No path/text leaves the
adapter; exact replay is idempotent, semantic dedup still happens downstream.
"""
import json
import hashlib
import re

INBOX_SCHEMA = "motriz-experience-inbox/1"
IDEA_SCHEMA = "motriz-explicit-insight/1"
CATEGORY = {1: "lote50_codigo_motores", 2: "lote50_regras_formulacao",
            3: "lote50_experiencias_testes", 4: "lote50_design_visao",
            5: "lote50_aprendizado_criatividade", 6: "lote50_grafos",
            7: "lote50_metodos_arquitetura"}
RECORD_KEYS = {"source", "bytes", "sha256", "state", "category", "features", "approved_for_delete"}
IDEA_KEYS = {"schema", "source_sha256", "source_receipt_sha256", "idea_receipt_sha256",
             "signature_sha256", "contract_receipt_sha256"}
HEX = re.compile(r"[a-f0-9]{64}\Z")
MAX_RECORDS = 100
MAX_IDEAS_PER_SOURCE = 8
MAX_SOURCE_BYTES = 1_000_000
PROTECTED_PATH = re.compile(r"nerael|arch[ _-]*neural|cerebro|[.]ngb|credentials?|credenciais?|secrets?|senhas?|passwords?|tokens?|private[ _-]*keys?|conversas?|sessions?|cookies?|[.]git(?:[/\\\\]|$)|[.]ssh(?:[/\\\\]|$)|[.]env(?:[/\\\\]|$)|hardware|armas?|weapon|missil|missile|targeting|fire.control|drone.*(?:ataque|attack)", re.I)


def _hashok(v):
    return isinstance(v, str) and HEX.fullmatch(v) is not None


def _int(v):
    return type(v) is int and v >= 0


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()


def adapt_one(row, ideas, *, verify_source, verify_idea):
    """Return metadata-only records and a local provenance receipt list.

    Trusted verify_source(row,digest) checks exact LOTE50 provenance, approval,
    source identity/content hash, protective exclusions and rights. It returns
    "proprio" or "publico" only after verification. None/exception means refuse.
    Trusted verify_idea(row,idea) must validate the explicit idea receipt,
    sanitized semantic signature and any contract receipt independently; no
    fallback to name/pattern counts, nor trust an input boolean. The adapter
    does not open raw source or call these verifiers in a protected category.
    """
    out = {"schema": INBOX_SCHEMA, "records": []}
    rejected = {"outside_scope": 0, "duplicate_source": 0, "no_ideas": 0,
                "source_unverified": 0, "idea_unverified": 0, "duplicates": 0}
    receipts = []
    if not isinstance(row, dict):
        rejected["outside_scope"] += 1
        return out, receipts, rejected
    category = row.get("category")
    # Do not inspect any other protected row fields.
    if type(category) is not int or category not in CATEGORY:
        rejected["outside_scope"] += 1
        return out, receipts, rejected
    if row.get("state") == "duplicate_extracted_reference":
        rejected["duplicate_source"] += 1
        return out, receipts, rejected
    if row.get("state") != "extracted":
        rejected["outside_scope"] += 1
        return out, receipts, rejected
    if (set(row) != RECORD_KEYS or not _hashok(row.get("sha256"))
            or row["approved_for_delete"] is not False or not _int(row.get("bytes"))
            or not isinstance(row.get("source"), str) or PROTECTED_PATH.search(row["source"])
            or not isinstance(row.get("features"), dict)):
        rejected["outside_scope"] += 1
        return out, receipts, rejected
    if not isinstance(ideas, (list, tuple)) or len(ideas) > MAX_IDEAS_PER_SOURCE:
        rejected["idea_unverified"] += 1
        return out, receipts, rejected
    # Structural extraction only is not an insight. No source verification or
    # idea inference attempted for empty input.
    if not ideas:
        rejected["no_ideas"] += 1
        return out, receipts, rejected
    try:
        # This local digest binds the exact extracted record, including its
        # private path, but neither private path nor descriptors travel out.
        serialized = json.dumps(row, sort_keys=True, separators=(",", ":"),
                                ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(serialized) > MAX_SOURCE_BYTES:
            rejected["outside_scope"] += 1
            return out, receipts, rejected
        source_receipt = hashlib.sha256(serialized).hexdigest()
        origin = verify_source(row, source_receipt) if callable(verify_source) else None
    except Exception:
        origin = None
    if origin not in ("proprio", "publico"):
        rejected["source_unverified"] += 1
        return out, receipts, rejected
    seen = set()
    for idea in ideas:
        try:
            permitted = (isinstance(idea, dict) and set(idea) == IDEA_KEYS and
                         idea["schema"] == IDEA_SCHEMA and idea["source_sha256"] == row["sha256"] and
                         idea["source_receipt_sha256"] == source_receipt and
                         _hashok(idea["idea_receipt_sha256"]) and _hashok(idea["signature_sha256"]) and
                         (idea["contract_receipt_sha256"] is None or _hashok(idea["contract_receipt_sha256"])) and
                         callable(verify_idea) and verify_idea(row, idea) is True)
        except Exception:
            permitted = False
        if not permitted:
            rejected["idea_unverified"] += 1
            continue
        # One logical candidate per source digest and verified idea signature.
        # Native Fila.ingest uses 'sha256' as record identity; this is a derived
        # ID, not a claim that a source file hash has that value.
        identity = _digest([IDEA_SCHEMA, row["sha256"], idea["signature_sha256"]])
        if identity in seen:
            rejected["duplicates"] += 1
            continue
        seen.add(identity)
        provenance = {"schema": "bim-motriz-intake-receipt/1", "identity": identity,
                      "source_sha256": row["sha256"], "source_receipt_sha256": source_receipt,
                      "idea_receipt_sha256": idea["idea_receipt_sha256"],
                      "signature_sha256": idea["signature_sha256"],
                      "contract_receipt_sha256": idea["contract_receipt_sha256"],
                      "origin": origin, "category": category, "disposition": "metadata_only"}
        native = {"sha256": identity, "receipt_sha256": _digest(provenance),
                  "kind": "metadata", "label": "lote50_motor_" + identity[:20],
                  "category": CATEGORY[category], "origin": origin, "authorized": True,
                  "protected": False, "priority": 50, "source_status": "extracted"}
        out["records"].append(native)
        receipts.append(provenance)
    return out, receipts, rejected


def adapt_batch(items, *, verify_source, verify_idea):
    """Bounded, deterministic, in-memory batch. No production file or POST."""
    if not isinstance(items, (list, tuple)) or len(items) > MAX_RECORDS:
        raise ValueError("Bounded explicit list required")
    result = {"schema": INBOX_SCHEMA, "records": []}
    receipts = []
    seen = set()
    stats = {"outside_scope": 0, "duplicate_source": 0, "no_ideas": 0,
             "source_unverified": 0, "idea_unverified": 0, "duplicates": 0}
    for item in items:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            raise ValueError("Expected explicit (row, ideas) pair")
        batch, proof, rejected = adapt_one(*item, verify_source=verify_source, verify_idea=verify_idea)
        for k,v in rejected.items():
            stats[k] += v
        for native, receipt in zip(batch["records"],proof):
            if native["sha256"] in seen:
                stats["duplicates"] += 1
                continue
            seen.add(native["sha256"])
            result["records"].append(native)
            receipts.append(receipt)
    result["records"].sort(key=lambda r:r["sha256"])
    receipts.sort(key=lambda r:r["identity"])
    return result, receipts, stats


def dry_run_status(status):
    """Read only a bounded worker status aggregate. Counts eligible category
    extractions, not safe insights or admissible motors. No source contents."""
    empty = {"extracted_rows": None, "duplicate_reference_rows": None,
             "by_category": {}, "explicit_insights_verified": 0, "inbox_records": 0,
             "admissible_live_actions": 0, "state": "status_unverified"}
    if not isinstance(status, dict) or type(status.get("source_changes")) is not int or status.get("source_changes") != 0 or status.get("training_claim") is not False:
        return empty
    rows = status.get("by_category")
    if not isinstance(rows, list) or len(rows) > 128:
        return empty
    stats = {n: {"extracted": 0, "duplicate_extracted_reference": 0} for n in CATEGORY}
    seen = set()
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 4:
            return empty
        state, category, count, _ = row
        if type(category) is not int or category not in CATEGORY:
            continue
        if state not in ("extracted", "duplicate_extracted_reference"):
            continue
        if not _int(count) or (state,category) in seen:
            return empty
        seen.add((state,category)); stats[category][state] = count
    return {"state": "explicit_insight_producer_missing", "by_category": stats,
            "extracted_rows": sum(x["extracted"] for x in stats.values()),
            "duplicate_reference_rows": sum(x["duplicate_extracted_reference"] for x in stats.values()),
            "explicit_insights_verified": 0, "inbox_records": 0, "admissible_live_actions": 0}
