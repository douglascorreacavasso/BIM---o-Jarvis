"""R12: evidence reconciliation and a D28 read-only staging mission contract.

Trusted host supplies fresh native observations, external evidence and registry
reads. This module has no filesystem access, process launching, IPC, dispatcher,
or authority creation. A verified receipt is not a grant. Staged SHA review
never closes a production objective or promotes model weights.
"""
import copy
import datetime as dt
import re
from bim_rip_supervisor_r10 import CAPABILITY, digest, is_hash, require, verified_external
from bim_rip_recovery_r11 import normalize

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z")
PROVIDER = "triad.d28.readonly.sha256"
ARTIFACT = "evidence.json"
REVIEWABLE = frozenset(("PLAYER", "ROBOFICINA"))
VALID_ERRORS = (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError, TimeoutError)

def valid_id(value):
    return isinstance(value, str) and ID.fullmatch(value) is not None

def zeroes():
    return {"objectiveComplete": False, "executionConfirmed": False,
            "authorityCreated": False, "productionDispatches": 0, "sourceChanges": 0}

def _verify_receipt(receipt, target):
    result = verified_external(receipt, target)
    scope, proof = receipt["scope"], receipt["proof"]
    require(set(scope) == {"projectId", "studyId", "studySha", "nativeRevision", "capability"}
            and set(proof) == {"terminalSha", "jobSha", "confirmed", "total", "thermalTargetsZero", "installedHashes"}
            and type(proof["confirmed"]) is int and 1 <= len(proof["installedHashes"]) <= 50,
            "noncanonical external proof")
    return result

def expected_record(receipt, target):
    """Exact R10 canonical ledger record; not a writer or an approval."""
    _verify_receipt(receipt, target)
    s = receipt["scope"]
    k = digest([s["projectId"], s["studyId"], s["nativeRevision"], s["capability"]])
    return k, {"receiptId": "external-" + digest([k, receipt["reconciliationId"]]),
               "scope": s, "scopeDigest": receipt["scopeDigest"],
               "reconciliationId": receipt["reconciliationId"], "resultSha": receipt["resultSha"],
               "capabilityComplete": True, "objectiveComplete": False,
               "executionConfirmed": False, "productionDispatches": 0, "authorityCreated": False}

def review(observation, *, read_external=None, read_registered=None, prior=None):
    """Overlay the R11/R10 observation: reconcile already-registered proof.

    read_external and read_registered are trusted read-only native adapters, not
    user payloads. They must return fresh data for the requested target/key. The
    caller must authenticate the adapters and use current-revision observations.
    No record is registered here. Unexpected input fails closed; no cached
    positive is preserved if a proof or native registry read becomes stale.
    """
    obs = copy.deepcopy(observation)
    # First preserve the existing all-five validation and global/authority guards.
    baseline = normalize(obs)
    target = obs["objectives"]["OctoPrint"]
    receipt = target.get("externalEvidence")
    outcome = "no_independent_evidence"
    capability = None
    lesson = None
    try:
        if read_external is not None:
            require(callable(read_external), "external adapter unavailable")
            native = read_external(copy.deepcopy(target))
            if receipt is not None and native is not None:
                require(digest(receipt) == digest(native), "native evidence diverges")
            receipt = native
        if receipt is not None:
            capability = {**_verify_receipt(receipt, target), "capabilityComplete": False}
            if read_registered is None:
                outcome = "observed_only_registry_unavailable"
            else:
                require(callable(read_registered), "registry adapter unavailable")
                key, expected = expected_record(receipt, target)
                actual = read_registered(key, copy.deepcopy(expected["scope"]))
                if actual is None:
                    outcome = "observed_only_native_confirmation_required"
                else:
                    # Strict JSON canonical equality rejects booleans masquerading as ints.
                    require(digest(actual) == digest(expected), "adoption scope or digest mismatch")
                    outcome = "registered_capability_verified_no_replay"
                    capability = {**capability, "state": outcome, "capabilityComplete": True,
                                  "adoptionReceiptId": expected["receiptId"]}
                    lesson = {"cause": "observation_without_adoption_reconciliation",
                              "rule": "check_current_scope_and_registered_receipt_before_any_retry",
                              "receiptSha": receipt["resultSha"], "scopeDigest": receipt["scopeDigest"]}
                    lesson["lessonId"] = digest(lesson)
    except VALID_ERRORS:
        outcome = "hold_evidence_or_registry_diverged"
        capability = None
        lesson = None
    result = copy.deepcopy(baseline)
    result["schema"] = "bim.rip-triad-review/12"
    item = result["objectives"]["OctoPrint"]
    item.pop("verifiedCapability", None)
    if capability is not None:
        item["verifiedCapability"] = capability
    item["capabilityReview"] = outcome
    item["nativeState"] = item["state"]  # preserve the R11 study state separately
    if outcome == "registered_capability_verified_no_replay":
        item["state"] = "capability_adopted_verified"
        item["next"] = "preserve_adoption_review_separate_explicit_goal_only"
    elif outcome.startswith("hold"):
        item["next"] = "hold_revalidate_independent_proof"
    elif outcome.startswith("observed_only"):
        item["next"] = "await_native_confirmation_or_registry"
    if lesson is not None:
        old = (prior or {}).get("lesson")
        lesson["event"] = "same_receipt_no_replay" if isinstance(old, dict) and old.get("lessonId") == lesson["lessonId"] else "new_verified_learning_candidate"
    result["lesson"] = lesson
    result["globalComplete"] = False
    result.update(zeroes())
    return result

def _grant_ok(grant, name, row, now, verify_grant):
    fields = {"schema", "grantId", "projectId", "revision", "providerId", "purpose",
              "stageOnly", "allowedCapabilities", "allowedEffects", "expectedSha",
              "issuedAt", "expiresAt"}
    require(name in REVIEWABLE and row.get("state") in ("blocked_native_authority", "reconcile_only"),
            "objective not eligible for isolated review")
    require(row.get("busy") is not True and row.get("authority") == "none_currently_verified",
            "busy or authority scope changed")
    require(type(grant) is dict and set(grant) == fields and grant["schema"] == "bim.rip-staging-review-grant/1",
            "explicit staging grant required")
    require(valid_id(grant["grantId"]) and valid_id(row["projectId"]) and grant["projectId"] == row["projectId"]
            and type(row["revision"]) is int and type(grant["revision"]) is int
            and grant["revision"] == row["revision"], "grant identity/revision mismatch")
    require(grant["providerId"] == PROVIDER and grant["purpose"] == "verify_staged_evidence_sha"
            and grant["stageOnly"] is True and grant["allowedCapabilities"] == ["files.sha256"]
            and grant["allowedEffects"] == ["read_only"] and is_hash(grant["expectedSha"]),
            "grant exceeds isolated evidence scope")
    require(type(now) is int and 0 <= now and type(grant["issuedAt"]) is int
            and type(grant["expiresAt"]) is int
            and 0 <= grant["issuedAt"] <= now < grant["expiresAt"] and grant["expiresAt"] - grant["issuedAt"] <= 3600,
            "expired or malformed grant")
    require(callable(verify_grant) and verify_grant(copy.deepcopy(grant)) is True,
            "independent grant verification denied")

def review_contract(observation, name, grant, *, now, verify_grant):
    """Materialize a single D28 read-only SHA mission after independent approval.

    This returns a contract, not a running command. Native grant/provider binding,
    D28 peer verification and a dedicated staging root must be checked by host.
    Only the fixed staged evidence.json basename can be observed.
    """
    normalize(copy.deepcopy(observation))
    row = observation["objectives"][name]
    _grant_ok(grant, name, row, now, verify_grant)
    binding = {"projectId": row["projectId"], "revision": row["revision"],
               "grantDigest": digest(grant), "providerId": PROVIDER, "expectedSha": grant["expectedSha"]}
    mission = {
        "schema_version": "1.0.0", "mission_id": "bim-review-" + digest(binding),
        "scope": {"receptor_id": "bim-rip-staging", "project_id": row["projectId"],
                  "scope_ref": "sha256:" + digest(binding), "authorization_ref": grant["grantId"]},
        "objective": "Verificar SHA de um artefato de evidência em staging; não fechar objetivo global.",
        "criteria": [{"predicate_id": "files.sha256.equals", "arguments": {"path": ARTIFACT, "sha256": grant["expectedSha"]}}],
        "allowed_capabilities": ["files.sha256"], "allowed_effects": ["read_only"],
        "budget": {"max_tasks": 1, "max_attempts_per_task": 1, "max_duration_seconds": 30, "max_concurrency": 1},
        "resume_policy": "manual",
        "created_at": dt.datetime.fromtimestamp(grant["issuedAt"], tz=dt.timezone.utc).isoformat(),
    }
    return {"schema":"bim.rip-staging-review-contract/1", "binding":binding,
            "mission": mission, "contractSha":digest([binding, mission]), **zeroes()}

def select_review(observation, grants, *, now, verify_grant, lookup_prior=None, verify_native=None):
    """Bound selection to one independently granted review per invocation."""
    require(type(grants) is dict and set(grants) <= REVIEWABLE, "unexpected grant domain")
    require(lookup_prior is None or (callable(lookup_prior) and callable(verify_native)), "trusted review ledger required")
    # Fixed ordering; previously returned proof skips this contract rather than
    # allowing an unresolved or already verified receipt to trigger a replay.
    for name in sorted(grants):
        try:
            contract = review_contract(observation, name, grants[name], now=now, verify_grant=verify_grant)
            if lookup_prior is not None:
                previous = lookup_prior(copy.deepcopy(contract))
                if previous is not None:
                    reconcile_review(observation, name, grants[name], contract, previous, now=now,
                                     verify_grant=verify_grant, verify_native=verify_native)
                    continue  # existing or uncertain: no repeat; review separately
            return contract
        except VALID_ERRORS:
            continue
    return None

def reconcile_review(observation, name, grant, contract, proof, *, now, verify_grant, verify_native):
    """Accept proof only via independent native D28 verifier and current grant.

    No provider is called here. Native triad content_evidence carries command,
    receipt and actual measured hash. A matched staged hash is not production
    completion. Drift/uncertainty produces HOLD, not automatic retry.
    """
    blocked = {"schema": "bim.rip-staging-review-result/1", "state": "hold_no_replay", **zeroes()}
    try:
        current = review_contract(observation, name, grant, now=now, verify_grant=verify_grant)
        require(digest(contract) == digest(current), "stale review contract")
        require(type(proof) is dict and set(proof) == {"command", "receipt", "evidence"}, "missing native evidence")
        c, r, e = proof["command"], proof["receipt"], proof["evidence"]
        m = current["mission"]
        require(c["scope"] == m["scope"] and c["mission_id"] == m["mission_id"] and c["task_id"] == "task-001"
                and c["capability"] == "files.sha256" and c["effect_class"] == "read_only"
                and c["inputs"] == {"path": ARTIFACT} and c["depends_on"] == [], "command scope mismatch")
        require(r["scope"] == c["scope"] and r["command_id"] == c["command_id"]
                and r["mission_id"] == c["mission_id"] and r["task_id"] == c["task_id"]
                and r["command_sha256"] == digest(c) and r["status"] == "succeeded"
                and r["effect_status"] == "verified" and r["verification"]["status"] == "passed"
                and r["fixture"] is False and r["verification"]["evidence_sha256"] == digest(e),
                "receipt correlation invalid")
        require(type(e) is dict and set(e) == {"path", "bytes", "sha256"}
                and e["path"] == ARTIFACT and type(e["bytes"]) is int and 0 <= e["bytes"] <= 1048576
                and e["sha256"] == current["binding"]["expectedSha"], "criterion not met")
        require(callable(verify_native) and verify_native(copy.deepcopy(m), copy.deepcopy(proof)) is True,
                "native verification denied")
        return {**blocked, "state": "staged_evidence_verified", "contractSha": current["contractSha"],
                "nativeReceiptSha": digest(r), "evidenceSha": digest(e)}
    except VALID_ERRORS:
        return blocked
