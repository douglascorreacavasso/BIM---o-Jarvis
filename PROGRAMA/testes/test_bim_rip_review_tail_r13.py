import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "motor"))
import bim_rip_review_tail_r13 as r13


def observation():
    rows, registry = {}, []
    for index in range(6):
        key = "local-" + str(index + 1) * 64
        req = "synthetic-" + str(index)
        proof = str(index + 1) * 64
        name = "Synthetic" + str(index)
        registered = index < 4
        row = {
            "id": key, "registered": registered, "registration": {"eventSha": proof},
            "objectiveComplete": False, "legacyApproval": False,
            "authority": "none_currently_verified", "sourceChanges": 0,
            "phase": "native_clarification_required" if registered else "evidence_unverified",
            "next": "resolve_native_clarification" if registered else "reconcile_native_identity_read_only",
            "revision": 1 if registered else None, "requestId": req if registered else None,
            "objectives": [{"requestId": req, "executionConfirmed": False}] if registered else [],
        }
        rows[name] = row
        if registered:
            registry.append({
                "id": "rip-" + key[6:38] + "-development", "nativeProjectId": key,
                "source": "rip_native_registration_projection", "managedReadOnly": True,
                "authority": "none_currently_verified", "objectiveComplete": False,
                "registrationDigest": proof, "requestIds": [req], "phase": row["phase"],
                "executionConfirmed": False,
            })
    return {
        "schema": "rip.native-supervision-observation/11", "verifiedNativeObservation": True,
        "dispatches": 0, "sourceChanges": 0, "authorityCreated": False, "globalComplete": False,
        "objectives": rows,
        "registryProjection": {
            "schema": "bim.native-rip-registry-projection/1", "registrationOnly": True,
            "grantsCreated": False, "jobs": registry,
        },
    }


def record(value):
    return json.dumps({"schema": "bim-proactivity-cycle/1", "rip_supervisor_r10": value}).encode() + b"\n"


class ReviewTailTests(unittest.TestCase):
    def setUp(self):
        self.obs = observation()
        self.first = r13.plan_review(self.obs)

    def test_large_log_reads_last_record_without_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "cycles.jsonl"
            raw = record(self.first) * 200
            self.assertGreater(len(raw), 400000)
            path.write_bytes(raw)
            self.assertEqual(r13.read_previous(path), self.first)
            self.assertEqual(path.read_bytes(), raw)

    def test_single_advisory_per_registered_fingerprint(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "cycles.jsonl"
            path.write_bytes(record(self.first) * 200)
            second = r13.plan_review(self.obs, r13.read_previous(path))
            self.assertEqual([j["sameCycles"] for j in second["jobs"].values()], [2] * 6)
            with path.open("ab") as file:
                file.write(record(second))
            third = r13.plan_review(self.obs, r13.read_previous(path))
            self.assertEqual([j["sameCycles"] for j in third["jobs"].values()], [3] * 6)
            self.assertEqual(len(third["managerAdvisories"]), 4)
            self.assertTrue(all(a["new"] and not a["dispatch"] and not a["objectiveComplete"]
                                for a in third["managerAdvisories"]))
            with path.open("ab") as file:
                file.write(record(third))
            fourth = r13.plan_review(self.obs, r13.read_previous(path))
            self.assertTrue(all(not a["new"] for a in fourth["managerAdvisories"]))
            self.assertEqual([a["id"] for a in fourth["managerAdvisories"]],
                             [a["id"] for a in third["managerAdvisories"]])
            self.assertEqual(fourth["productionDispatches"], 0)
            self.assertEqual(fourth["sourceChanges"], 0)
            self.assertFalse(fourth["globalComplete"])
            self.assertTrue(all(j["managedReadOnly"] for j in fourth["jobs"].values()))

    def test_new_evidence_resets_only_affected_task(self):
        second = r13.plan_review(self.obs, self.first)
        third = r13.plan_review(self.obs, second)
        changed = copy.deepcopy(self.obs)
        changed["objectives"]["Synthetic0"]["objectives"][0]["receiptCount"] = 2
        new = r13.plan_review(changed, third)
        self.assertEqual(new["jobs"]["Synthetic0"]["sameCycles"], 1)
        self.assertTrue(new["jobs"]["Synthetic0"]["newEvidence"])
        self.assertNotIn("managerAdvisory", new["jobs"]["Synthetic0"])
        self.assertEqual(len(new["managerAdvisories"]), 3)

    def test_incomplete_latest_not_old_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "cycles.jsonl"
            path.write_bytes(record(self.first) + b'{"incomplete":')
            self.assertIsNone(r13.read_previous(path))

    def test_invalid_latest_not_old_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "cycles.jsonl"
            path.write_bytes(record(self.first) + b"invalid-json\n")
            self.assertIsNone(r13.read_previous(path))

    def test_oversized_latest_not_old_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "cycles.jsonl"
            path.write_bytes(record(self.first) + b"x" * (r13.TAIL_LIMIT + 1) + b"\n")
            self.assertIsNone(r13.read_previous(path))

    def test_dispatch_and_authority_prior_rejected(self):
        for field, value in (("productionDispatches", 1), ("sourceChanges", 1), ("globalComplete", True)):
            bad = copy.deepcopy(self.first)
            bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                r13.plan_review(self.obs, bad)

    def test_counter_corruption_rejected(self):
        bad = copy.deepcopy(self.first)
        bad["jobs"]["Synthetic0"]["sameCycles"] = 99
        with self.assertRaises(ValueError):
            r13.plan_review(self.obs, bad)

    def test_observation_authority_or_grant_rejected(self):
        for field, value in (("authorityCreated", True), ("dispatches", 1), ("sourceChanges", True)):
            bad = copy.deepcopy(self.obs)
            bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                r13.plan_review(bad)
        bad = copy.deepcopy(self.obs)
        bad["registryProjection"]["grantsCreated"] = True
        with self.assertRaises(ValueError):
            r13.plan_review(bad)

    def test_inconsistent_identity_and_receipt_rejected(self):
        bad = copy.deepcopy(self.obs)
        bad["registryProjection"]["jobs"][0]["registrationDigest"] = "f" * 64
        with self.assertRaises(ValueError):
            r13.plan_review(bad)
        bad = copy.deepcopy(self.obs)
        bad["registryProjection"]["jobs"][0]["requestIds"] = ["different"]
        with self.assertRaises(ValueError):
            r13.plan_review(bad)

    def test_missing_projection_cannot_generate_advisory(self):
        obs = copy.deepcopy(self.obs)
        obs["registryProjection"]["jobs"].clear()
        v = r13.plan_review(obs)
        v = r13.plan_review(obs, v)
        v = r13.plan_review(obs, v)
        self.assertEqual(v["managerAdvisories"], [])
        self.assertEqual(v["productionDispatches"], 0)

    def test_unknown_action_becomes_read_only_reconcile(self):
        obs = copy.deepcopy(self.obs)
        obs["objectives"]["Synthetic0"]["next"] = "arbitrary untrusted command"
        v = r13.plan_review(obs)
        v = r13.plan_review(obs, v)
        v = r13.plan_review(obs, v)
        self.assertEqual(v["jobs"]["Synthetic0"]["managerAdvisory"]["next"],
                         "reconcile_native_identity_read_only")

    def test_nonexistent_log_not_created(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp).resolve() / "missing.jsonl"
            self.assertIsNone(r13.read_previous(path))
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
