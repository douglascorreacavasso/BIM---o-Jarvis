"""Receipt-gated workflow for the BIM's MOTRIZ objective (candidate).
The reducer is pure and owns no credentials, filesystem, launcher or publication
endpoint. The host must supply independent verification for each typed receipt.
It does not convert mining metadata into motors.
"""
from dataclasses import dataclass, replace
import re

FACTORIES = ("regras", "formulas", "receitas", "metacognicao")
STAGES = ("intake", "qualify", "dedup", "contract", "factory_proof",
          "registry", "remote_publication", "factory_handoffs", "closed")
ALLOWED_DISPOSITIONS = {"motor_novel", "motor_upgrade", "motor_reuse",
                        "non_motor", "source_hold"}
RECEIPT_KEYS = {"source_sha", "project", "step", "receipt", "previous", "claims"}
HEX = re.compile(r"[a-f0-9]{64}\Z")
PROJECT = re.compile(r"[a-zA-Z0-9._-]{1,80}\Z")


class Refused(ValueError):
    pass


def _need(flag, reason):
    if not flag:
        raise Refused(reason)


def _sha(x):
    return isinstance(x, str) and HEX.fullmatch(x) is not None


@dataclass(frozen=True)
class Work:
    project: str
    source_sha: str
    step: str = "intake"
    last_receipt: str | None = None
    receipts: tuple = ()
    disposition: str | None = None
    signature: str | None = None
    contract_sha: str | None = None
    proof_sha: str | None = None
    registration_sha: str | None = None
    motor_id: str | None = None
    remote_commit: str | None = None
    factory_done: tuple = ()


def new_work(project, source_sha):
    _need(isinstance(project, str) and PROJECT.fullmatch(project), "Invalid project")
    _need(_sha(source_sha), "Invalid immutable source digest")
    return Work(project, source_sha)


def _claims(r, step, keys):
    c = r["claims"]
    _need(isinstance(c, dict) and set(c) == set(keys), f"Bad {step} contract")
    return c


def advance(w, r, verify):
    """Accept one typed, independently verified receipt. No action performed.

    verify(w, r) is the trusted host's *independent* checker, not input text or
    a user-supplied flag. It must validate bytes, provenance, authority, test
    evidence and remote commit/readback as appropriate to this stage.
    The receipt source/project and previous digest are never inferred or reused.
    """
    _need(isinstance(w, Work) and w.step != "closed", "Item terminal")
    _need(isinstance(r, dict) and set(r) == RECEIPT_KEYS, "Receipt contract")
    _need(r["project"] == w.project and r["source_sha"] == w.source_sha,
          "Cross-project/source receipt")
    _need(r["step"] == w.step and r["previous"] == w.last_receipt
          and _sha(r["receipt"]) and r["receipt"] not in w.receipts
          and len(w.receipts) < 64, "Replay/order mismatch")
    _need(callable(verify) and verify(w, r) is True, "Independent evidence not verified")
    p = {"last_receipt": r["receipt"], "receipts": w.receipts + (r["receipt"],)}
    step = w.step
    if step == "intake":
        c = _claims(r, step, ["mining_receipt_sha", "authorized_scope", "source_preserved"])
        _need(_sha(c["mining_receipt_sha"]) and c["authorized_scope"] is True and
              c["source_preserved"] is True, "Unauthorized intake")
        p["step"] = "qualify"
    elif step == "qualify":
        c = _claims(r, step, ["provenance_sha", "rights", "disposition"])
        _need(_sha(c["provenance_sha"]) and isinstance(c["disposition"], str) and
              c["disposition"] in ALLOWED_DISPOSITIONS, "Qualification invalid")
        if c["disposition"] == "source_hold":
            # An unresolved hold is never terminal. Keep it in the qualification
            # step with a new receipt, waiting for reviewed provenance.
            _need(c["rights"] == "unresolved", "Hold classification invalid")
            p.update(disposition="source_hold", step="qualify")
        else:
            _need(c["rights"] == "verified_authorized", "Rights not verified")
            p.update(disposition=c["disposition"],
                     step="factory_handoffs" if c["disposition"] == "non_motor" else "dedup")
    elif step == "dedup":
        c = _claims(r, step, ["signature_sha", "native_catalog_sha", "comparison",
                              "semantic_proof_sha", "existing_motor_id"])
        _need(_sha(c["signature_sha"]) and _sha(c["native_catalog_sha"]) and
              _sha(c["semantic_proof_sha"]), "Catalog/dedup proof missing")
        _need(c["comparison"] == w.disposition, "Qualification/dedup contradiction")
        p["signature"] = c["signature_sha"]
        if w.disposition == "motor_novel":
            _need(c["existing_motor_id"] is None, "Existing motor contradicts novelty")
        else:
            _need(isinstance(c["existing_motor_id"], str) and
                  PROJECT.fullmatch(c["existing_motor_id"]), "Existing motor proof missing")
            p["motor_id"] = c["existing_motor_id"]
        p["step"] = "factory_handoffs" if w.disposition == "motor_reuse" else "contract"
    elif step == "contract":
        c = _claims(r, step, ["contract_sha", "signature_sha", "safe_export_sha"])
        _need(_sha(c["contract_sha"]) and c["signature_sha"] == w.signature and
              _sha(c["safe_export_sha"]), "Invalid candidate contract")
        p.update(contract_sha=c["contract_sha"], step="factory_proof")
    elif step == "factory_proof":
        c = _claims(r, step, ["contract_sha", "proof_sha", "passed", "native_factory",
                              "independent_oracle", "no_regression"])
        _need(c["contract_sha"] == w.contract_sha and _sha(c["proof_sha"]) and
              all(c[k] is True for k in ("passed", "native_factory", "independent_oracle",
                                          "no_regression")), "Candidate not proven")
        p.update(proof_sha=c["proof_sha"], step="registry")
    elif step == "registry":
        c = _claims(r, step, ["contract_sha", "proof_sha", "native_receipt_sha",
                              "motor_id", "activation"])
        _need(c["contract_sha"] == w.contract_sha and c["proof_sha"] == w.proof_sha and
              _sha(c["native_receipt_sha"]) and isinstance(c["motor_id"], str) and
              PROJECT.fullmatch(c["motor_id"]) and c["activation"] is False,
              "Registry receipt invalid; candidate only")
        if w.disposition == "motor_upgrade":
            _need(c["motor_id"] == w.motor_id, "Upgrade would duplicate motor")
        p.update(motor_id=c["motor_id"], registration_sha=c["native_receipt_sha"], step="remote_publication")
    elif step == "remote_publication":
        c = _claims(r, step, ["motor_id", "registry_proof_sha", "registry_receipt_sha", "payload_sha",
                              "approval_sha", "remote_commit", "remote_readback_sha"])
        _need(c["motor_id"] == w.motor_id and c["registry_proof_sha"] == w.proof_sha and
              c["registry_receipt_sha"] == w.registration_sha and _sha(c["payload_sha"]) and _sha(c["approval_sha"]) and
              c["payload_sha"] == c["remote_readback_sha"] and
              isinstance(c["remote_commit"], str) and
              re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", c["remote_commit"]),
              "Publication approval or readback missing")
        p.update(remote_commit=c["remote_commit"], step="factory_handoffs")
    elif step == "factory_handoffs":
        c = _claims(r, step, ["factory", "disposition", "receipt_sha"])
        _need(isinstance(c["factory"], str) and c["factory"] in FACTORIES and
              c["factory"] not in w.factory_done and c["disposition"] in
              ("absorbed_verified", "not_applicable_reviewed") and
              _sha(c["receipt_sha"]), "Factory handoff missing or repeated")
        done = w.factory_done + (c["factory"],)
        p.update(factory_done=done, step="closed" if set(done) == set(FACTORIES) else step)
    else:
        raise Refused("Unknown stage")
    return replace(w, **p)


def proposal(w):
    """Plan next stage for the Gerente; never dispatch. Explicit authorization
    must be provisioned independently through ÍMPETO/EXEGESE/Executor host.
    """
    return {"project": w.project, "source_sha": w.source_sha, "stage": w.step,
            "last_receipt": w.last_receipt, "terminal_item": w.step == "closed",
            "required_factory_handoffs": [x for x in FACTORIES if x not in w.factory_done],
            "dispatch_authorized": False, "publication_authorized": False,
            "creative_advice_only": True}
