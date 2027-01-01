"""Read-only, owner-authorized reference resolution. No network client or publisher."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import stat
from collections import OrderedDict
from dataclasses import dataclass, fields
from pathlib import Path, PurePosixPath
from typing import Awaitable, Callable, Mapping

SHA = re.compile(r"^[a-f0-9]{64}$")
COMMIT = re.compile(r"^[a-f0-9]{40}$")
REPO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,79}$")
REF = re.compile(r"^refs/(?:heads|tags)/[A-Za-z0-9][A-Za-z0-9_.\/-]{0,180}$")
LICENSES = {"CC0-1.0", "CC-BY-4.0", "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "GPL-3.0-only", "LGPL-3.0-only", "MPL-2.0", "LicenseRef-Owner"}
PROTECTED = re.compile(r"(?:^|[./_-])(?:nerae[l]?|pmc|credential[s]?|secret[s]?|token[s]?|password[s]?|private|personal|customer[s]?|profile[s]?|data[s]?|dados|learning|weights|historico|experiencias)(?:$|[./_-])", re.I)
MAX_REFERENCE_BYTES = 16 * 1024 * 1024


def valid_path(value: str) -> bool:
    if not isinstance(value, str) or not value or len(value) > 512 or "\\" in value or ":" in value or "\0" in value:
        return False
    if value.startswith("/") or any(p in ("", ".", "..") for p in value.split("/")):
        return False
    return not bool(PROTECTED.search(value)) and all(not p.endswith((".", " ")) and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", p.split(".")[0], re.I) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_. -]*", p) for p in value.split("/"))


@dataclass(frozen=True)
class Reference:
    program: str
    reference_id: str
    repository: str
    ref: str
    commit: str
    path: str
    sha256: str
    size: int
    license: str
    visibility: str
    rights: str
    local_path: str

    @property
    def binding(self) -> tuple[str, ...]:
        return (self.program, self.reference_id, self.repository, self.ref, self.commit, self.path, self.local_path, str(self.size), self.license, self.visibility, self.rights, self.sha256)

    def validate(self) -> str | None:
        if not all(isinstance(x, str) for x in (self.program, self.reference_id, self.repository, self.ref, self.commit, self.path, self.sha256, self.license, self.visibility, self.rights, self.local_path)):
            return "invalid_manifest"
        if not ID.fullmatch(self.program) or not ID.fullmatch(self.reference_id) or not REPO.fullmatch(self.repository) or not REF.fullmatch(self.ref) or ".." in self.ref or "//" in self.ref or self.ref.endswith(("/", ".", ".lock")):
            return "invalid_identity"
        if not COMMIT.fullmatch(self.commit) or not SHA.fullmatch(self.sha256) or type(self.size) is not int or not 0 <= self.size <= MAX_REFERENCE_BYTES:
            return "invalid_pin"
        if not valid_path(self.path) or not valid_path(self.local_path) or PROTECTED.search(self.program) or PROTECTED.search(self.reference_id):
            return "protected_or_invalid_path"
        if self.visibility != "public":
            return "visibility_hold"
        if self.rights not in ("owner_authored", "licensed") or self.license not in LICENSES:
            return "rights_unverified"
        if (self.rights == "owner_authored") != (self.license == "LicenseRef-Owner"):
            return "rights_conflict"
        return None


def parse_manifest(raw: bytes) -> list[Reference]:
    if type(raw) is not bytes or len(raw) > 4 * 1024 * 1024:
        raise ValueError("manifest_size")
    def duplicate(pairs):
        obj = {}
        for k,v in pairs:
            if k in obj: raise ValueError("duplicate_json_key")
            obj[k]=v
        return obj
    obj=json.loads(raw, object_pairs_hook=duplicate)
    if not isinstance(obj,dict) or set(obj)!={"schema","references"} or obj["schema"]!="bim.references/1" or not isinstance(obj["references"],list) or len(obj["references"])>4096:
        raise ValueError("manifest_schema")
    result=[]
    keys={field.name for field in fields(Reference)}
    for row in obj["references"]:
        if not isinstance(row,dict) or set(row)!=keys: raise ValueError("manifest_entry_schema")
        entry=Reference(**row)
        if not isinstance(entry.program,str) or not isinstance(entry.reference_id,str): raise ValueError("manifest_identity")
        result.append(entry)
    return result


@dataclass(frozen=True)
class Authority:
    """Trusted, separately supplied grants; never parsed from a manifest."""
    local_roots: Mapping[str, Path]
    local_bindings: frozenset[tuple[str, ...]]
    remote_bindings: frozenset[tuple[str, ...]]


@dataclass(frozen=True)
class PinnedBlob:
    repository: str
    ref: str
    commit: str
    path: str
    data: bytes


Provider = Callable[[Reference, int], Awaitable[PinnedBlob]]


@dataclass(frozen=True)
class Receipt:
    state: str
    reason: str
    reference_id: str
    program: str
    digest: str | None = None
    size: int | None = None
    source: str | None = None
    data: bytes | None = None

    def public(self) -> dict:
        return {"schema": "bim.reference-consultation/1", "state": self.state, "reason": self.reason,
                "referenceId": self.reference_id, "program": self.program, "sha256": self.digest,
                "bytes": self.size, "source": self.source, "readOnly": True, "objectiveComplete": False,
                "executionConfirmed": False, "sourceChanges": 0, "publishes": 0, "deletions": 0}


def is_link(path: Path) -> bool:
    s = path.lstat()
    return stat.S_ISLNK(s.st_mode) or bool(getattr(s, "st_file_attributes", 0) & 0x400)


def inspect_local(root: Path, entry: Reference) -> tuple[str, bytes | None]:
    """Missing is distinct from conflict. Never follows symlinks/reparse points."""
    try:
        if not root.is_absolute() or not root.is_dir() or is_link(root) or root.resolve(strict=True) != root:
            return "local_root_invalid", None
        p = root
        for part in PurePosixPath(entry.local_path).parts:
            p = p / part
            try:
                if is_link(p):
                    return "local_path_unsafe", None
            except FileNotFoundError:
                return "local_missing", None
        if not p.is_file() or not p.resolve(strict=True).is_relative_to(root):
            return "local_path_unsafe", None
        before = p.stat()
        if before.st_size != entry.size:
            return "local_conflict", None
        with p.open("rb") as stream:
            body = stream.read(entry.size + 1)
        after = p.stat()
        if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) or is_link(p) or p.resolve(strict=True) != p or not p.resolve(strict=True).is_relative_to(root):
            return "local_changed", None
        if len(body) != entry.size or hashlib.sha256(body).hexdigest() != entry.sha256:
            return "local_conflict", None
        return "local_verified", body
    except OSError:
        return "local_unavailable", None


class ReferenceResolver:
    """Async, bounded in-memory cache. No file writes, deletes, or network implementation.

    Cache is content-addressed with a separate verified revision binding per object.
    A new revision sharing the digest does not inherit an old revision's authority.
    """
    def __init__(self, entries: list[Reference], authority: Authority, provider: Provider | None,
                 *, max_bytes: int = 8 * 1024 * 1024, max_entries: int = 256, concurrency: int = 2,
                 timeout: float = 10.0):
        if type(max_bytes) is not int or not 0 <= max_bytes <= 64 * 1024 * 1024 or type(max_entries) is not int or not 1 <= max_entries <= 1024 or type(concurrency) is not int or not 1 <= concurrency <= 8 or not 0 < timeout <= 30 or len(entries) > 4096:
            raise ValueError("invalid limits")
        self.entries: dict[tuple[str, str], Reference] = {}
        self.ambiguous: set[tuple[str, str]] = set()
        for entry in entries:
            key = (entry.program, entry.reference_id)
            if key in self.entries:
                self.ambiguous.add(key)
            self.entries[key] = entry
        self.authority = authority
        self.provider = provider
        self.max_bytes, self.max_entries, self.timeout = max_bytes, max_entries, timeout
        self._cache: OrderedDict[str, bytes] = OrderedDict()
        self._bindings: set[tuple[str, ...]] = set()
        self._inflight: dict[tuple[str, ...], asyncio.Task[Receipt]] = {}
        self._semaphore = asyncio.Semaphore(concurrency)
        self._lock = asyncio.Lock()
        self.cache_bytes = 0

    @staticmethod
    def hold(program: str, reference_id: str, reason: str) -> Receipt:
        return Receipt("hold", reason, reference_id if ID.fullmatch(reference_id or "") else "invalid", program if ID.fullmatch(program or "") else "invalid")

    @staticmethod
    def verified(entry: Reference, source: str, body: bytes) -> Receipt:
        return Receipt("verified", "digest_and_binding_verified", entry.reference_id, entry.program, entry.sha256, entry.size, source, body)

    async def resolve(self, program: str, reference_id: str, *, online: bool = False) -> Receipt:
        if not isinstance(program, str) or not isinstance(reference_id, str) or not ID.fullmatch(program) or not ID.fullmatch(reference_id):
            return self.hold("", "", "invalid_request")
        key = (program, reference_id)
        if key in self.ambiguous:
            return self.hold(program, reference_id, "ambiguous_manifest")
        entry = self.entries.get(key)
        if entry is None:
            return self.hold(program, reference_id, "manifest_missing")
        invalid = entry.validate()
        if invalid:
            return self.hold(program, reference_id, invalid)
        if entry.binding not in self.authority.local_bindings:
            return self.hold(program, reference_id, "local_authority_required")
        root = self.authority.local_roots.get(program)
        if root is None:
            return self.hold(program, reference_id, "local_root_missing")
        state, body = await asyncio.to_thread(inspect_local, root, entry)
        if state == "local_verified" and body is not None:
            return self.verified(entry, "local", body)
        if state != "local_missing":
            return self.hold(program, reference_id, state)
        if entry.binding not in self.authority.remote_bindings:
            return self.hold(program, reference_id, "remote_authority_required")
        async with self._lock:
            cache = self._cache.get(entry.sha256)
            if entry.binding in self._bindings and cache is not None:
                if len(cache) == entry.size and hashlib.sha256(cache).hexdigest() == entry.sha256:
                    self._cache.move_to_end(entry.sha256)
                    return self.verified(entry, "cache", cache)
                self._evict(entry.sha256)
                return self.hold(program, reference_id, "cache_corrupt")
            if not online:
                return self.hold(program, reference_id, "offline_missing")
            if self.provider is None:
                return self.hold(program, reference_id, "provider_unavailable")
            if entry.size > self.max_bytes:
                return self.hold(program, reference_id, "byte_budget")
            task = self._inflight.get(entry.binding)
            if task is None:
                if len(self._inflight) >= self.max_entries:
                    return self.hold(program, reference_id, "request_budget")
                task = asyncio.create_task(self._fetch(entry))
                self._inflight[entry.binding] = task
        return await asyncio.shield(task)

    def _evict(self, digest: str) -> None:
        body = self._cache.pop(digest, None)
        if body is not None:
            self.cache_bytes = sum(len(value) for value in self._cache.values())
        self._bindings = {b for b in self._bindings if b[-1] != digest}

    async def _fetch(self, entry: Reference) -> Receipt:
        try:
            async with self._semaphore:
                value = await asyncio.wait_for(self.provider(entry, entry.size), self.timeout)  # type: ignore[misc]
            if not isinstance(value, PinnedBlob) or (value.repository, value.ref, value.commit, value.path) != (entry.repository, entry.ref, entry.commit, entry.path):
                return self.hold(entry.program, entry.reference_id, "revision_mismatch")
            body = value.data
            if type(body) is not bytes or len(body) != entry.size or hashlib.sha256(body).hexdigest() != entry.sha256:
                return self.hold(entry.program, entry.reference_id, "remote_digest_mismatch")
            async with self._lock:
                existing = self._cache.get(entry.sha256)
                if existing is not None and existing != body:
                    self._evict(entry.sha256)
                    return self.hold(entry.program, entry.reference_id, "cache_corrupt")
                if existing is None:
                    while self._cache and (self.cache_bytes + len(body) > self.max_bytes or len(self._cache) >= self.max_entries):
                        self._evict(next(iter(self._cache)))
                    self._cache[entry.sha256] = body
                    self.cache_bytes += len(body)
                self._cache.move_to_end(entry.sha256)
                # Bound revision metadata independently of content dedup.
                if len(self._bindings) >= self.max_entries and entry.binding not in self._bindings:
                    old_digest = next(iter(self._cache))
                    if old_digest != entry.sha256:
                        self._evict(old_digest)
                    else:
                        return self.verified(entry, "remote", body)
                self._bindings.add(entry.binding)
            return self.verified(entry, "remote", body)
        except (OSError, TimeoutError):
            return self.hold(entry.program, entry.reference_id, "provider_offline_or_timeout")
        except Exception:
            # Never expose provider-supplied messages or credentials.
            return self.hold(entry.program, entry.reference_id, "provider_error")
        finally:
            async with self._lock:
                self._inflight.pop(entry.binding, None)


async def observe_plan(plan: Mapping, resolver: ReferenceResolver, requests: list[tuple[str, str]], *, online: bool = False) -> dict:
    """BIM's advisory planner seam. Leaves native authority/phase/decision intact."""
    result = dict(plan)
    receipts = await asyncio.gather(*(resolver.resolve(p, r, online=online) for p, r in requests[:32]))
    result["referenceConsultation"] = {"schema": "bim.reference-plan/1", "receipts": [r.public() for r in receipts],
                                       "objectiveComplete": False, "sourceChanges": 0, "dispatches": 0,
                                       "grantsCreated": 0, "truncated": len(requests) > 32}
    return result
