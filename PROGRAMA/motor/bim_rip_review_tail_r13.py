"""R13 generic, read-only review tail. No scheduler, dispatcher, grants or writes."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

TAIL_LIMIT = 262144
HEX = re.compile(r"[a-f0-9]{64}\Z")
IDENTITY = re.compile(r"local-[a-f0-9]{64}\Z")
AUTHORITY = "none_currently_verified"
ACTIONS = {
    "resolve_native_clarification": "Review existing clarification and answer actual open questions.",
    "select_existing_native_request_requires_authority": "Review the existing request selection; no automatic selection.",
    "reconcile_native_receipt_no_replay": "Reconcile existing receipts before any retry; do not replay.",
    "request_native_planning_authority": "Review exact planning scope and authority; do not grant automatically.",
    "review_native_plan_and_specific_authority": "Review the current plan and independent evidence; do not execute.",
    "read_native_candidate_comparison_and_independent_pending_proofs": "Review candidate comparison and independent pending proofs; legacy hold stays.",
    "inspect_native_contract_and_proofs": "Inspect existing native contract and evidence only.",
    "reconcile_native_identity_read_only": "Verify registration identity from native evidence only.",
}


def digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf8")).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def zero(value):
    return type(value) is int and value == 0


def no_dispatch(row):
    return (isinstance(row, dict) and row.get("authority") == AUTHORITY
            and row.get("objectiveComplete") is False and zero(row.get("dispatches")))


def valid_previous(previous):
    require(isinstance(previous, dict) and previous.get("schema") == "bim.rip-supervisor/11"
            and previous.get("state") == "observed_r11"
            and all(zero(previous.get(k)) for k in ("dispatches", "productionDispatches", "sourceChanges"))
            and previous.get("globalComplete") is False, "prior scope")
    jobs = previous.get("jobs")
    require(isinstance(jobs, dict) and len(jobs) <= 32, "prior jobs")
    for job in jobs.values():
        require(no_dispatch(job) and type(job.get("sameCycles")) is int
                and 1 <= job["sameCycles"] <= 3 and type(job.get("replanRequested")) is bool
                and HEX.fullmatch(str(job.get("fingerprint", ""))), "prior job")
    return previous


def _stat_key(info):
    return (info.st_size, info.st_mtime_ns, info.st_dev, info.st_ino)


def read_previous(log):
    """Read at most TAIL_LIMIT+1 bytes, independent of total log size.

    Reject redirected, concurrent, malformed, incomplete and oversized latest
    records. Never fall back to an older record after a failed last record.
    The explicit caller-supplied log is read-only, never created or rewritten.
    """
    try:
        file = Path(log).absolute()
        before = file.lstat()
        if (file.is_symlink() or file.resolve() != file or not stat.S_ISREG(before.st_mode)
                or getattr(before, "st_file_attributes", 0) & 0x400 or before.st_size <= 0):
            return None
        begin = max(0, before.st_size - TAIL_LIMIT)
        with file.open("rb") as handle:
            if _stat_key(os.fstat(handle.fileno())) != _stat_key(before):
                return None
            handle.seek(begin)
            data = handle.read(TAIL_LIMIT + 1)
            after = os.fstat(handle.fileno())
        final = file.lstat()
        if (len(data) != before.st_size - begin or not data.endswith(b"\n")
                or _stat_key(after) != _stat_key(before) or _stat_key(final) != _stat_key(before)):
            return None
        body = data[:-1]
        if begin and b"\n" not in body:
            return None
        row = json.loads(body.rsplit(b"\n", 1)[-1])
        if not isinstance(row, dict) or row.get("schema") != "bim-proactivity-cycle/1":
            return None
        return valid_previous(row.get("rip_supervisor_r10"))
    except (OSError, ValueError, TypeError, AttributeError, IndexError, RecursionError):
        return None


def _observation_rows(observation):
    require(isinstance(observation, dict)
            and observation.get("schema") == "rip.native-supervision-observation/11"
            and observation.get("verifiedNativeObservation") is True
            and zero(observation.get("dispatches")) and zero(observation.get("sourceChanges"))
            and observation.get("authorityCreated") is False
            and observation.get("globalComplete") is False, "observation scope")
    rows = observation.get("objectives")
    registry = observation.get("registryProjection")
    require(isinstance(rows, dict) and len(rows) <= 32 and isinstance(registry, dict)
            and registry.get("schema") == "bim.native-rip-registry-projection/1"
            and registry.get("registrationOnly") is True and registry.get("grantsCreated") is False
            and isinstance(registry.get("jobs"), list) and len(registry["jobs"]) <= 32, "registry")
    by_id = {}
    for name, row in rows.items():
        require(isinstance(name, str) and 0 < len(name) <= 128 and isinstance(row, dict)
                and IDENTITY.fullmatch(str(row.get("id", ""))) and row["id"] not in by_id
                and row.get("authority") == AUTHORITY and row.get("objectiveComplete") is False
                and row.get("legacyApproval") is False and zero(row.get("sourceChanges"))
                and type(row.get("registered")) is bool and isinstance(row.get("objectives"), list)
                and isinstance(row.get("phase"), str), "objective")
        by_id[row["id"]] = row
        for item in row["objectives"]:
            require(isinstance(item, dict) and isinstance(item.get("requestId"), str)
                    and 0 < len(item["requestId"]) <= 128
                    and item.get("executionConfirmed") is False, "native request")
    seen = set()
    for job in registry["jobs"]:
        require(isinstance(job, dict) and job.get("source") == "rip_native_registration_projection"
                and job.get("authority") == AUTHORITY and job.get("managedReadOnly") is True
                and job.get("objectiveComplete") is False and job.get("executionConfirmed") in (False, None)
                and isinstance(job.get("nativeProjectId"), str), "registry job")
        key = job["nativeProjectId"]
        row = by_id.get(key, {})
        require(key not in seen and row.get("registered") is True
                and job.get("id") == "rip-" + key[6:38] + "-development"
                and isinstance(row.get("registration"), dict)
                and HEX.fullmatch(str(job.get("registrationDigest", "")))
                and row["registration"].get("eventSha") == job["registrationDigest"]
                and job.get("phase") == row["phase"]
                and job.get("requestIds") == [item["requestId"] for item in row["objectives"]],
                "registry evidence")
        seen.add(key)
    # A registered row must be in the read-only projection before an advisory.
    return rows, registry, seen


def plan_review(observation, prior=None):
    """Consultive-only cycle; emits one advisory per unchanged registered fact set.

    No command or grant leaves this function. A trusted host must supply the
    observation, and validate any review action independently.
    """
    rows, registry, registered = _observation_rows(observation)
    old_jobs = valid_previous(prior)["jobs"] if prior is not None else {}
    jobs = {}
    for name, row in rows.items():
        facts = {k: row.get(k) for k in ("id", "registered", "phase", "requestId", "next",
                                       "objectives", "legacyHold", "cleanSourceOnly", "link")}
        fingerprint = digest(facts)
        old = old_jobs.get(name, {})
        same = old.get("fingerprint") == fingerprint
        cycles = min(3, old.get("sameCycles", 0) + 1) if same else 1
        allowed = row["id"] in registered
        asked = allowed and same and old.get("replanRequested") is True
        due = allowed and cycles >= 3 and not asked
        action = row.get("next")
        if not isinstance(action, str) or action not in ACTIONS:
            action = "reconcile_native_identity_read_only"
        job = {
            "id": row["id"], "state": action, "phase": row["phase"], "revision": row.get("revision"),
            "fingerprint": fingerprint, "sameCycles": cycles, "newEvidence": not same,
            "replanRequested": bool(asked or due), "managerAdvisoryDue": bool(due),
            "authority": AUTHORITY, "managedReadOnly": True, "objectiveComplete": False, "dispatches": 0,
        }
        if asked or due:
            job["managerAdvisory"] = {
                "schema": "bim.rip-review-advisory/1",
                "id": digest([row["id"], fingerprint, action]), "next": action,
                "message": ACTIONS[action], "mode": "consultive_only",
                "requiresExplicitAuthority": True, "dispatch": False, "objectiveComplete": False,
            }
        jobs[name] = job
    advisories = [{"job": name, "new": job["managerAdvisoryDue"], **job["managerAdvisory"]}
                  for name, job in jobs.items() if "managerAdvisory" in job]
    return {
        "schema": "bim.rip-supervisor/11", "state": "observed_r11", "jobs": jobs,
        "registryProjection": json.loads(json.dumps(registry, allow_nan=False)),
        "managerAdvisories": advisories, "dispatches": 0, "productionDispatches": 0,
        "sourceChanges": 0, "globalComplete": False, "observationSha": digest(observation),
    }
