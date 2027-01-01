import unittest, random, json, tempfile, pathlib, threading, sys, types, importlib.util, hashlib
from datetime import datetime, timezone
from unittest.mock import patch
from mining_progress_watchdog import ProgressWatchdog, resource_sample, resource_open, receipt_time, observe_process
T=1798810500.0
P=42684

def utc(t):return datetime.fromtimestamp(t,timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
def res(cpu=20,ram=10,disk=100):return {"cpu_pct":cpu,"ram_gib":ram,"e_free_gib":disk}
def wr(cpu=20,ram=10,disk=100):return {"cpu":cpu,"ram_gib":ram,"e_free_gib":disk}
def rec(t,state="processing",pending=50,extracted=20,dup=10,hold=0,worker_cpu=20,trigger=80,dirs=10):
    d={"pid":P,"utc":utc(t),"state":state,"resources":wr(worker_cpu),"directory_progress":[["complete",dirs]],"file_status":[["pending",pending,pending*100],["extracted",extracted,extracted*100],["duplicate_extracted_reference",dup,dup*100],["content_hold",hold,hold*100]]}
    d["extra"]={"trigger":wr(trigger),"resume_after_seconds":30} if state=="waiting_resources" else None
    return d
def proc(cpu=1,io=5,created=T-100,status="running",pid=P):
    return {"pid":pid,"created":created,"status":status,"cpu_seconds":cpu,"read_count":io,"write_count":io,"read_bytes":io*10,"write_bytes":io*10}
def obs(w,i,d=None,r=None,p=None):
    return w.observe(d if d is not None else rec(T+30*i),r if r is not None else res(),p if p is not None else proc(),T+30*i)
def series(n,fn,w=None):
    w=w or ProgressWatchdog()
    return [fn(w,i) for i in range(n)]

class WatchdogTests(unittest.TestCase):
    def assertObserve(self,a):
        self.assertEqual(a["actual_action"],"none");self.assertFalse(a["approved_for_restart"])
        self.assertEqual(a["schema"],"bim-mining-progress-watchdog/1")

    def test_process_adapter_exact_identity_and_pid_reuse(self):
        import psutil
        from contextlib import nullcontext
        from types import SimpleNamespace
        path=pathlib.Path("/tmp/fixture/python.exe").resolve()
        worker=path.parent/"lote50_minerar.py"
        class PMock:
            def __init__(self,created=T-100,script=worker):self.created=created;self.script=script
            def oneshot(self):return nullcontext()
            def create_time(self):return self.created
            def cmdline(self):return [str(path),"-B",str(self.script)]
            def exe(self):return str(path)
            def cpu_times(self):return SimpleNamespace(user=1.25,system=.75)
            def status(self):return "running"
            def io_counters(self):return SimpleNamespace(read_count=2,write_count=3,read_bytes=5,write_bytes=7)
        with patch.object(psutil,"Process",return_value=PMock()):
            x=observe_process(P,path,worker)
            self.assertEqual(x["cpu_seconds"],2);self.assertEqual(x["read_bytes"],5)
        with patch.object(psutil,"Process",return_value=PMock(script=path.parent/"other.py")):
            self.assertIsNone(observe_process(P,path,worker))
        with patch.object(psutil,"Process",side_effect=[PMock(),PMock(created=T-99)]):
            self.assertIsNone(observe_process(P,path,worker))

    def test_guard_boundary(self):
        self.assertTrue(resource_open(resource_sample(res(55,6.5,30),"cpu_pct")))
        for r in (res(55.01),res(20,6.49),res(20,10,29.99)):
            self.assertFalse(resource_open(resource_sample(r,"cpu_pct")))
        for r in (res(float("nan")),res(True),res(20,10**1000),res(-1)):
            self.assertIsNone(resource_sample(r,"cpu_pct"))

    def test_waiting_actual_trigger_beats_free_samples(self):
        rows=series(8,lambda w,i:obs(w,i,rec(T+30*i,"waiting_resources",worker_cpu=20,trigger=83.2),res(20),proc(io=5+i)))
        self.assertTrue(all(x["state"]=="waiting_resource_guard" for x in rows))
        self.assertFalse(rows[-1]["guards"]["worker_trigger_open"]);self.assertTrue(rows[-1]["guards"]["supervisor_open"])
        self.assertObserve(rows[-1])

    def test_ram_disk_guard(self):
        for r in (res(30,6.49),res(30,10,29.9)):
            a=obs(ProgressWatchdog(),0,r=r)
            self.assertEqual(a["state"],"resource_pressure")

    def test_worker_rechecks_when_pressure_ends(self):
        w=ProgressWatchdog();self.assertEqual(obs(w,0,rec(T,"waiting_resources",trigger=80),res(89))["state"],"waiting_resource_guard")
        self.assertEqual(obs(w,1,rec(T+30,"processing",pending=49,extracted=21))["state"],"progress_observed")

    def test_unchanged_without_evidence(self):
        w=ProgressWatchdog();a=obs(w,0);self.assertEqual(a["state"],"observing");self.assertObserve(a)
        a=obs(w,1);self.assertEqual(a["state"],"observing")
        self.assertEqual(a["open_window_s"],30)

    def test_healthy_progress(self):
        rows=series(8,lambda w,i:obs(w,i,rec(T+30*i,pending=50-i,extracted=20+i),p=proc(io=i)))
        self.assertTrue(all(x["state"]=="progress_observed" for x in rows[1:]))
        self.assertEqual(rows[-1]["progress_kind"],"extraction_or_reference_advanced")

    def test_pending_to_hold_not_extraction(self):
        w=ProgressWatchdog();obs(w,0)
        a=obs(w,1,rec(T+30,pending=49,hold=1))
        self.assertEqual(a["state"],"progress_observed");self.assertEqual(a["progress_kind"],"queue_reclassified")

    def test_inventory_pending_increases(self):
        w=ProgressWatchdog();obs(w,0,rec(T,"inventory_in_progress"))
        a=obs(w,1,rec(T+30,"inventory_in_progress",pending=53,dirs=11))
        self.assertEqual(a["progress_kind"],"inventory_advanced")

    def test_counter_regression_review(self):
        w=ProgressWatchdog();obs(w,0)
        a=obs(w,1,rec(T+30,pending=49,extracted=19))
        self.assertEqual(a["state"],"counter_regression");self.assertEqual(a["recommended_action"],"review")

    def test_fresh_no_progress_idle(self):
        rows=series(4,lambda w,i:obs(w,i))
        self.assertEqual(rows[-1]["state"],"review_no_progress");self.assertEqual(rows[-1]["distinct_receipts"],4)
        self.assertEqual(rows[-1]["open_window_s"],90);self.assertObserve(rows[-1])

    def test_duplicate_reads_cannot_accelerate(self):
        w=ProgressWatchdog();rows=[w.observe(rec(T),res(),proc(),T+2*i) for i in range(20)]
        self.assertFalse(any(x["recommended_action"]=="review" for x in rows));self.assertLessEqual(rows[-1]["observations"],3)

    def test_guard_interrupts_streak(self):
        w=ProgressWatchdog()
        a=series(8,lambda w,i:obs(w,i,r=res(65 if i in (2,5) else 20)),w)
        self.assertFalse(any(x["state"]=="review_no_progress" for x in a))

    def test_long_gap_resets_window(self):
        w=ProgressWatchdog();obs(w,0);obs(w,1)
        a=obs(w,9);self.assertEqual(a["open_window_s"],0);self.assertEqual(a["state"],"observing")

    def test_backward_clock_resets_window(self):
        w=ProgressWatchdog();obs(w,0);obs(w,1)
        a=obs(w,0);self.assertEqual(a["open_window_s"],0)

    def test_waiting_reports_open_is_contradiction(self):
        a=series(4,lambda w,i:obs(w,i,rec(T+30*i,"waiting_resources",trigger=20),p=proc(io=i+1)))[-1]
        self.assertEqual(a["state"],"review_waiting_open");self.assertObserve(a)

    def test_waiting_missing_trigger_ambiguous(self):
        def f(w,i):
            d=rec(T+30*i,"waiting_resources");d["extra"]=None
            return obs(w,i,d)
        self.assertEqual(series(8,f)[-1]["state"],"worker_trigger_missing")

    def test_worker_second_sample_disagreement(self):
        a=obs(ProgressWatchdog(),0,rec(T,"waiting_resources",worker_cpu=85,trigger=20))
        self.assertEqual(a["state"],"worker_resource_disagreement")

    def test_stale_without_activity(self):
        a=series(7,lambda w,i:obs(w,i,rec(T)))[-1]
        self.assertEqual(a["state"],"review_stale_idle");self.assertEqual(a["receipt_age_s"],180);self.assertObserve(a)

    def test_stale_with_activity_not_hung(self):
        a=series(8,lambda w,i:obs(w,i,rec(T),p=proc(cpu=1+i,io=5+i)))[-1]
        self.assertEqual(a["state"],"stale_with_activity");self.assertEqual(a["recommended_action"],"observe")

    def test_stale_active_extended_review_without_claiming_idle(self):
        a=series(11,lambda w,i:obs(w,i,rec(T),p=proc(cpu=1+i,io=5+i)))[-1]
        self.assertEqual(a["state"],"review_stale_active");self.assertObserve(a)

    def test_active_processing_long_no_advance_review(self):
        a=series(7,lambda w,i:obs(w,i,p=proc(cpu=1+i,io=5+i)))[-1]
        self.assertEqual(a["state"],"review_active_no_progress");self.assertObserve(a)

    def test_incomplete_counters_unknown_not_idle(self):
        def p(i):
            x=proc();x.pop("read_count");return x
        a=series(8,lambda w,i:obs(w,i,p=p(i)))[-1]
        self.assertEqual(a["state"],"review_telemetry");self.assertNotEqual(a["activity"],"idle")

    def test_cpu_is_activity_even_io_unavailable(self):
        def p(i):
            x=proc(cpu=i+1);x.pop("read_count");return x
        a=series(4,lambda w,i:obs(w,i,p=p(i)))[-1]
        self.assertEqual(a["state"],"active_without_progress")

    def test_pid_reuse_or_worker_restart(self):
        w=ProgressWatchdog();obs(w,0);obs(w,1);obs(w,2)
        a=obs(w,3,p=proc(created=T+80));self.assertEqual(a["state"],"observing");self.assertEqual(a["open_window_s"],0)
        w=ProgressWatchdog()
        a=obs(w,3,rec(T),p=proc(created=T+80));self.assertEqual(a["state"],"receipt_predates_process")

    def test_unknown_identity_reset(self):
        w=ProgressWatchdog();obs(w,0);obs(w,1)
        a=w.observe(rec(T+60),res(),None,T+60)
        self.assertEqual(a["state"],"process_telemetry_unavailable")
        a=obs(w,3);self.assertEqual(a["open_window_s"],0)

    def test_os_reports_suspended(self):
        a=obs(ProgressWatchdog(),0,p=proc(status="stopped"))
        self.assertEqual(a["state"],"process_blocked_reported");self.assertObserve(a)

    def test_checkpoint_and_terminal_distinct(self):
        for state,out in (("inventory_checkpoint","checkpoint_reported"),("processing_checkpoint","checkpoint_reported"),("extraction_pass_terminal","terminal_reported")):
            a=obs(ProgressWatchdog(),0,rec(T,state));self.assertEqual(a["state"],out);self.assertObserve(a)

    def test_invalid_or_future_timestamp(self):
        for v in ("bad",utc(T+100),None):
            d=rec(T);d["utc"]=v
            self.assertEqual(obs(ProgressWatchdog(),0,d)["state"],"receipt_time_invalid")

    def test_duplicate_state_or_negative_count(self):
        for arr in ([["pending",-1,0]],[["pending",1,2],["pending",1,2]],[["pending",10**100,0]]):
            d=rec(T);d["file_status"]=arr
            self.assertEqual(obs(ProgressWatchdog(),0,d)["state"],"counter_invalid")

    def test_same_receipt_timestamp_cannot_mutate(self):
        w=ProgressWatchdog();obs(w,0)
        self.assertEqual(obs(w,1,rec(T,pending=49,extracted=21))["state"],"receipt_conflict")

    def test_new_evidence_breaks_review_episode(self):
        w=ProgressWatchdog();series(4,lambda w,i:obs(w,i),w)
        a=obs(w,4,rec(T+120,pending=49,extracted=21));self.assertEqual(a["state"],"progress_observed")

    def test_fuzz_observational_invariant(self):
        rng=random.Random(20270101)
        for _ in range(1000):
            w=ProgressWatchdog()
            n=rng.randrange(1,9);t=T;previous_cpu=1
            for i in range(n):
                t+=rng.choice((0,5,30,40,180));cpu=rng.choice((20,55,80))
                d=rec(t-rng.choice((0,0,30,180)),rng.choice(("processing","waiting_resources","inventory_checkpoint","extraction_pass_terminal")),pending=rng.randrange(40,51),extracted=rng.randrange(20,30),trigger=rng.choice((20,55,80)),worker_cpu=rng.choice((20,70)))
                previous_cpu+=rng.randrange(0,2);p=proc(cpu=previous_cpu,io=rng.randrange(5,15))
                a=w.observe(d,res(cpu),p,t);self.assertObserve(a)
                if a["state"]=="review_no_progress":self.assertGreaterEqual(a["distinct_receipts"],4)
                if a["state"]=="review_stale_idle":self.assertGreaterEqual(a["open_window_s"],180)

# A small runtime adapter tests exact supervisor code without a Windows process,
# external service, or original Store data. No production entrypoint claimed.
runtime=types.ModuleType("runtime")
runtime.Store=object
runtime.Refused=type("Refused",(Exception,),{})
runtime.canonical=lambda v:json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
runtime.sha=lambda x:hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
sys.modules["runtime"]=runtime
import supervisor_motriz as candidate

class StoreFixture:
    def __init__(self,root):self.root=root; self.log=[];self.saved=[]
    def audit(self,*a):self.log.append(a)
    def put_checkpoint(self,*a):self.saved.append(json.loads(json.dumps(a[1])))

class SF:
    def __init__(self,supervisor=candidate):
        self.tmp=tempfile.TemporaryDirectory(prefix="bim-watchdog-fixture-")
        self.path=pathlib.Path(self.tmp.name).resolve();self.root=self.path/"stage";self.root.mkdir()
        self.worker=self.path/"lote50_minerar.py";self.worker.write_text("# fixture only")
        self.python=self.path/"python.exe";self.python.write_bytes(b"fixture")
        self.lock=self.path/"LOTE50.lock";self.lock.write_bytes(b"0")
        self.origin=self.path/"source";self.origin.mkdir();self.status=self.path/"LOTE50-STATUS.json"
        self.time=T;self.res=res();self.process=proc();self.alive=True;self.lock_free=True
        self.launches=[];self.lock_probes=0
        self.s=supervisor.Supervisor.__new__(supervisor.Supervisor)
        s=self.s;s.s=StoreFixture(self.root);s.root=self.root;s.recipe={"worker":self.worker,"python":self.python,"worker_hash":supervisor.hashfile(self.worker),"python_hash":supervisor.hashfile(self.python),"status":self.status,"lock":self.lock,"origin":self.origin}
        s.resource=lambda _:self.res;s.clock=lambda:self.time;s.boot=lambda:7
        s.state={"schema":supervisor.SCHEMA,"enabled":True,"mining":{},"motriz":{},"notices":[],"boot_id":7,"state":"starting","resources":self.res}
        s.guard=threading.RLock();s.last_public=None;s.url=None
        s.match_pid=lambda pid,exe,script: self.alive if pid==P else False
        s.lock_probe=self.probe;s.launch=self.launch;s.motriz_tick=lambda allowed:{"phase":"waiting_native_version"}
        if supervisor is candidate:s.mining_watchdog=ProgressWatchdog();s.process_sample=lambda *args:self.process
        self.put()
    def probe(self,*a):self.lock_probes+=1;return self.lock_free
    def launch(self,*a):self.launches.append(a);return 1234
    def put(self,d=None):
        x=d if d is not None else rec(self.time)
        x.update(source=str(self.origin),source_changes=0,training_claim=False)
        self.status.write_text(json.dumps(x),encoding="utf-8")
    def tick(self,i=None,d=None):
        if i is not None:self.time=T+30*i;self.put(d)
        return self.s.tick()
    def close(self):self.tmp.cleanup()

def original_module():
    path=pathlib.Path(__file__).resolve().parents[1]/"baseline"/"supervisor_motriz.py"
    spec=importlib.util.spec_from_file_location("original_bim_mining_supervisor",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

class SupervisorIntegration(unittest.TestCase):
    def test_no_duplicate_even_when_review_held(self):
        f=SF()
        try:
            a=[f.tick(i) for i in range(5)]
            self.assertEqual(a[3]["mining"]["phase"],"held")
            self.assertEqual(a[3]["mining"]["watchdog"]["state"],"review_no_progress")
            self.assertEqual(a[3]["mining"]["worker_state"],"processing")
            self.assertEqual(f.launches,[]);self.assertEqual(f.lock_probes,0)
            self.assertEqual(len(a[4]["notices"]),1)
            on_disk=json.loads((f.root/"status.json").read_text())
            self.assertEqual(on_disk["mining"]["watchdog"],a[4]["mining"]["watchdog"])
        finally:f.close()

    def test_semantic_persist_not_every_telemetry_tick(self):
        f=SF()
        try:
            f.tick(0);n=len(f.s.s.saved);f.tick(1);f.tick(2)
            self.assertEqual(len(f.s.s.saved),n)
            f.tick(3);self.assertGreater(len(f.s.s.saved),n)
            n=len(f.s.s.saved);f.tick(4);self.assertEqual(len(f.s.s.saved),n)
        finally:f.close()

    def test_recovery_evidence_returns_running_and_new_episode(self):
        f=SF()
        try:
            for i in range(4):f.tick(i)
            a=f.tick(4,rec(T+120,pending=49,extracted=21))
            self.assertEqual(a["mining"]["phase"],"running")
            for i in range(5,9):a=f.tick(i,rec(T+30*i,pending=49,extracted=21))
            self.assertEqual(a["mining"]["watchdog"]["state"],"review_no_progress")
            self.assertEqual(len(a["notices"]),2);self.assertEqual(f.launches,[])
        finally:f.close()

    def test_real_worker_guard_beats_supervisor(self):
        f=SF()
        try:
            a=f.tick(0,rec(T,"waiting_resources",trigger=90,worker_cpu=20))
            self.assertEqual(a["mining"]["phase"],"waiting_resources")
            self.assertEqual(a["mining"]["watchdog"]["state"],"waiting_resource_guard")
            self.assertFalse(f.launches)
        finally:f.close()

    def test_scope_and_identity_fail_closed(self):
        f=SF()
        try:
            x=rec(T);x.update(source="",source_changes=0,training_claim=False)
            f.status.write_text(json.dumps(x))
            a=f.tick();self.assertEqual(a["mining"]["phase"],"held")
            self.assertEqual(a["mining"]["watchdog"]["state"],"scope_refused")
            self.assertFalse(f.launches)
            f.put();f.s.match_pid=lambda *args:None
            a=f.tick();self.assertEqual(a["mining"]["watchdog"]["state"],"identity_inaccessible")
            self.assertFalse(f.launches)
        finally:f.close()

    def test_review_notice_audit_error_nonfatal(self):
        f=SF()
        try:
            def err(*a):raise OSError("fixture ledger unavailable")
            f.s.s.audit=err
            a=[f.tick(i) for i in range(4)][-1]
            self.assertTrue(a["enabled"]);self.assertEqual(a["mining"]["watchdog"]["notice_audit"],"uncertain")
            self.assertFalse(f.launches)
        finally:f.close()

    def test_sample_error_is_nonfatal(self):
        f=SF()
        try:
            def err(*a):raise PermissionError()
            f.s.process_sample=err
            a=f.tick();self.assertTrue(a["enabled"])
            self.assertEqual(a["mining"]["watchdog"]["state"],"process_telemetry_unavailable")
            self.assertFalse(f.launches)
        finally:f.close()

    def test_regression_existing_checkpoint_launch_policy(self):
        original=original_module()
        # For dead workers, compare exact phase and number of calls, preserving existing gates.
        for case in ("guard","lock","terminal","checkpoint","resume","paused","changed_hash"):
            results=[]
            for mod in (original,candidate):
                f=SF(mod);f.alive=False
                try:
                    if case=="guard":f.res=res(75)
                    if case=="lock":f.lock_free=False
                    if case=="terminal":f.put(rec(T,"extraction_pass_terminal"))
                    if case=="checkpoint":f.put(rec(T,"processing_checkpoint"))
                    if case=="paused":f.s.state["enabled"]=False
                    if case=="changed_hash":f.worker.write_text("# changed")
                    a=f.tick();results.append((a["mining"]["phase"],len(f.launches),f.lock_probes))
                finally:f.close()
            self.assertEqual(results[0],results[1],case)

    def test_checkpoint_live_no_lock_probe_no_launch(self):
        f=SF()
        try:
            a=f.tick(0,rec(T,"processing_checkpoint"))
            self.assertEqual(a["mining"]["watchdog"]["state"],"checkpoint_reported")
            self.assertEqual(f.launches,[]);self.assertEqual(f.lock_probes,0)
        finally:f.close()

if __name__=="__main__":unittest.main(verbosity=2)
