import asyncio, hashlib, json, pathlib, tempfile, unittest
from dataclasses import asdict, replace
from reference_resolver import Authority, PinnedBlob, Reference, ReferenceResolver, observe_plan, parse_manifest
BODY=b"synthetic own reference"
B=Reference("sample-program","doc","example-owner/example-repo","refs/heads/main","a"*40,"docs/demo.md",hashlib.sha256(BODY).hexdigest(),len(BODY),"LicenseRef-Owner","public","owner_authored","docs/demo.md")
class Tests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name).resolve(strict=True);self.calls=[]
    async def asyncTearDown(self):self.temp.cleanup()
    def authority(self,entries,local=True,remote=True):
        b=frozenset(e.binding for e in entries);return Authority({B.program:self.root},b if local else frozenset(),b if remote else frozenset())
    async def provider(self,e,limit):
        self.calls.append(limit);return PinnedBlob(e.repository,e.ref,e.commit,e.path,BODY)
    def resolver(self,entries=None,provider=None,local=True,remote=True,**opts):
        entries=entries or [B];return ReferenceResolver(entries,self.authority(entries,local,remote),provider or self.provider,**opts)
    def write(self,body=BODY):
        p=self.root/"docs/demo.md";p.parent.mkdir(exist_ok=True);p.write_bytes(body);return p
    async def test_local(self):
        self.write();x=await self.resolver().resolve(B.program,B.reference_id,online=True);self.assertEqual((x.source,x.data),("local",BODY));self.assertFalse(self.calls)
    async def test_local_conflict(self):
        self.write(b"x");x=await self.resolver().resolve(B.program,B.reference_id,online=True);self.assertEqual(x.reason,"local_conflict");self.assertFalse(self.calls)
    async def test_offline_missing(self):
        self.assertEqual((await self.resolver().resolve(B.program,B.reference_id)).reason,"offline_missing")
    async def test_cache(self):
        r=self.resolver();self.assertEqual((await r.resolve(B.program,B.reference_id,online=True)).source,"remote");self.assertEqual((await r.resolve(B.program,B.reference_id)).source,"cache");self.assertEqual(len(self.calls),1)
    async def test_no_local_grant(self):
        self.write();self.assertEqual((await self.resolver(local=False).resolve(B.program,B.reference_id,online=True)).reason,"local_authority_required");self.assertFalse(self.calls)
    async def test_no_remote_grant(self):
        self.assertEqual((await self.resolver(remote=False).resolve(B.program,B.reference_id,online=True)).reason,"remote_authority_required");self.assertFalse(self.calls)
    async def test_no_provider(self):
        r=ReferenceResolver([B],self.authority([B]),None);self.assertEqual((await r.resolve(B.program,B.reference_id,online=True)).reason,"provider_unavailable")
    async def test_changed_pin(self):
        async def f(e,l):return PinnedBlob(e.repository,e.ref,"b"*40,e.path,BODY)
        self.assertEqual((await self.resolver(provider=f).resolve(B.program,B.reference_id,online=True)).reason,"revision_mismatch")
    async def test_bad_digest(self):
        async def f(e,l):return PinnedBlob(e.repository,e.ref,e.commit,e.path,b"x"*len(BODY))
        self.assertEqual((await self.resolver(provider=f).resolve(B.program,B.reference_id,online=True)).reason,"remote_digest_mismatch")
    async def test_bad_cache(self):
        r=self.resolver();await r.resolve(B.program,B.reference_id,online=True);r._cache[B.sha256]=b"x"*len(BODY);self.assertEqual((await r.resolve(B.program,B.reference_id)).reason,"cache_corrupt");self.assertEqual(r.cache_bytes,0)
    async def test_pin_cache_not_inherited(self):
        newer=replace(B,reference_id="newer",commit="b"*40);r=self.resolver([B,newer]);await r.resolve(B.program,B.reference_id,online=True);self.assertEqual((await r.resolve(newer.program,newer.reference_id)).reason,"offline_missing");self.assertEqual((await r.resolve(newer.program,newer.reference_id,online=True)).source,"remote");self.assertEqual(r.cache_bytes,len(BODY))
    async def test_network_offline(self):
        async def f(e,l):raise OSError("private error")
        self.assertEqual((await self.resolver(provider=f).resolve(B.program,B.reference_id,online=True)).reason,"provider_offline_or_timeout")
    async def test_timeout(self):
        async def f(e,l):await asyncio.sleep(.2)
        self.assertEqual((await self.resolver(provider=f,timeout=.01).resolve(B.program,B.reference_id,online=True)).reason,"provider_offline_or_timeout")
    async def test_dedup(self):
        async def f(e,l):self.calls.append(l);await asyncio.sleep(.03);return PinnedBlob(e.repository,e.ref,e.commit,e.path,BODY)
        r=self.resolver(provider=f);x=await asyncio.gather(*(r.resolve(B.program,B.reference_id,online=True) for _ in range(20)));self.assertTrue(all(i.state=="verified" for i in x));self.assertEqual(len(self.calls),1)
    async def test_budget(self):
        r=self.resolver(max_bytes=len(BODY)-1);self.assertEqual((await r.resolve(B.program,B.reference_id,online=True)).reason,"byte_budget");self.assertFalse(self.calls)
    async def test_lru(self):
        body=b"other";n=replace(B,reference_id="second",path="docs/second.md",local_path="docs/second.md",sha256=hashlib.sha256(body).hexdigest(),size=len(body))
        async def f(e,l):return PinnedBlob(e.repository,e.ref,e.commit,e.path,body if e==n else BODY)
        r=self.resolver([B,n],provider=f,max_bytes=len(BODY));await r.resolve(B.program,B.reference_id,online=True);await r.resolve(n.program,n.reference_id,online=True);self.assertEqual((await r.resolve(B.program,B.reference_id)).reason,"offline_missing");self.assertEqual((await r.resolve(n.program,n.reference_id)).source,"cache");self.assertEqual(r.cache_bytes,len(body))
    async def test_unknown_private_protected(self):
        for e in [replace(B,visibility="private"),replace(B,license="unknown"),replace(B,path="docs/private/demo.md"),replace(B,local_path="../demo.md"),replace(B,rights="unknown"),replace(B,commit="main")]:
            self.assertEqual((await self.resolver([e]).resolve(e.program,e.reference_id,online=True)).state,"hold")
        self.assertFalse(self.calls)
    async def test_ambiguous(self):
        r=self.resolver([B,replace(B,commit="b"*40)]);self.assertEqual((await r.resolve(B.program,B.reference_id,online=True)).reason,"ambiguous_manifest")
    async def test_manifest_missing(self):
        self.assertEqual((await self.resolver().resolve(B.program,"missing",online=True)).reason,"manifest_missing")
    async def test_symlink(self):
        outside=self.root/"real.md";outside.write_bytes(BODY);p=self.root/"docs";p.mkdir()
        try:(p/"demo.md").symlink_to(outside)
        except OSError:self.skipTest("symlink privilege unavailable")
        self.assertEqual((await self.resolver().resolve(B.program,B.reference_id,online=True)).reason,"local_path_unsafe")
    async def test_planner(self):
        self.write();plan={"phase":"waiting","nativeAuthority":False,"decision":"hold"};out=await observe_plan(plan,self.resolver(),[(B.program,B.reference_id)]);self.assertEqual({k:out[k] for k in plan},plan);self.assertNotIn("referenceConsultation",plan);rc=out["referenceConsultation"];self.assertFalse(rc["objectiveComplete"]);self.assertEqual((rc["dispatches"],rc["grantsCreated"],rc["sourceChanges"]),(0,0,0));self.assertNotIn("data",rc["receipts"][0])
    async def test_grant_binds_rights_and_local_path(self):
        changed=replace(B,local_path="docs/alternate.md",rights="licensed",license="CC0-1.0")
        r=ReferenceResolver([changed],self.authority([B]),self.provider)
        self.assertEqual((await r.resolve(changed.program,changed.reference_id,online=True)).reason,"local_authority_required")
        self.assertFalse(self.calls)
    async def test_cache_corrupt_size_accounting(self):
        r=self.resolver();await r.resolve(B.program,B.reference_id,online=True);r._cache[B.sha256]=b"oversized corrupt byte buffer";self.assertEqual((await r.resolve(B.program,B.reference_id)).reason,"cache_corrupt");self.assertEqual(r.cache_bytes,0)
    async def test_invalid_windows_device_path(self):
        e=replace(B,local_path="docs/CON.txt");self.assertEqual((await self.resolver([e]).resolve(e.program,e.reference_id,online=True)).reason,"protected_or_invalid_path")
    def test_manifest(self):
        raw=json.dumps({"schema":"bim.references/1","references":[asdict(B)]}).encode();self.assertEqual(parse_manifest(raw),[B])
        for bad in [b'{"schema":"bim.references/1","schema":"bim.references/1","references":[]}',json.dumps({"schema":"bim.references/1","references":[dict(asdict(B),grant=True)]}).encode()]:
            with self.assertRaises(ValueError):parse_manifest(bad)
if __name__=="__main__":unittest.main()
