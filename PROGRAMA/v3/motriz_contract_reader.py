"""Reader for explicit, pre-authorized native MOTRIZ motor.json declarations.

The trusted host supplies bytes ONLY from an allowlisted artifact, after
authorization, protected-path and provenance checks. No discovery or file IO.
No arbitrary code execution or interpretation of examples. A declaration is
a candidate insight, not proof of behavior, uniqueness or factory acceptance.
"""
import hashlib,json,re
from motriz_intake import IDEA_SCHEMA, _digest, _hashok, PROTECTED_PATH

MAX_BYTES=256_000
REQUIRED={"nome","versao","categoria","origem","autor","licenca","descricao",
          "entradas","saidas","parametros","dependencias","limites","exemplos"}
OPTIONAL={"estado_registro","perfil_serial","pais","tags","slug"}
ALLOWED_TYPES={"objeto","numero","inteiro","texto","booleano","lista","array","bool",
               "float","int","str","dict","json","any","qualquer","matriz","string"}
LABEL=re.compile(r"[A-Za-z0-9_.-]{1,80}\Z")


def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate JSON key")
        d[k]=v
    return d


def read_contract_insight(row, blob, *, authorize_artifact, verify_contract):
    """Return one typed idea or None. No source/artifact read from a path.

    authorize_artifact(row, digest) is a trusted, independently verified
    allowlist/provenance gate before parsing. verify_contract(row, digest,
    projection) checks the approved native declaration and returns the real
    contract receipt SHA; absent/proof missing -> None. It checks declaration,
    not behavior. Caller passes the result to adapt_one, whose independent
    idea verifier must verify the extraction receipt and declaration link.
    """
    if (not isinstance(row,dict) or type(row.get("category")) is not int or
            row.get("category") != 1 or row.get("state") != "extracted" or
            not isinstance(row.get("source"),str) or
            not row["source"].replace("\\","/").lower().endswith("/motor.json") or
            PROTECTED_PATH.search(row["source"]) or row.get("approved_for_delete") is not False or
            type(blob) is not bytes or not 0<len(blob)<=MAX_BYTES or
            type(row.get("bytes")) is not int or row["bytes"]!=len(blob) or
            not _hashok(row.get("sha256"))):
        return None
    raw_sha=hashlib.sha256(blob).hexdigest()
    if raw_sha!=row["sha256"]:
        return None
    try:
        if not callable(authorize_artifact) or authorize_artifact(row,raw_sha) is not True:
            return None
        d=json.loads(blob.decode("utf-8-sig"),object_pairs_hook=_unique)
        if not isinstance(d,dict) or not REQUIRED<=set(d)<=REQUIRED|OPTIONAL:
            return None
        if d.get("origem") not in ("proprio","publico"):
            return None
        if (not all(isinstance(d.get(k),str) and 0<len(d[k])<=4096 for k in
                    ("nome","versao","categoria","autor","licenca","descricao")) or
            not re.fullmatch(r"\d+\.\d+\.\d+",d["versao"]) or
            not isinstance(d["exemplos"],list) or len(d["exemplos"])>100 or
            not isinstance(d["limites"],dict)):
            return None
        # Known declaration only. Example data, author, licensing text, path
        # and source are excluded from the projection supplied below.
        typed={}
        for k in ("entradas","saidas"):
            items=d[k]
            if not isinstance(items,list) or not 1<=len(items)<=64:return None
            fields=[]
            for entry in items:
                if (not isinstance(entry,dict) or
                    not {"nome","tipo"}<=set(entry)<={"nome","tipo","obrigatorio"} or
                    not isinstance(entry["nome"],str) or not LABEL.fullmatch(entry["nome"]) or
                    not isinstance(entry["tipo"],str) or entry["tipo"].lower() not in ALLOWED_TYPES or
                    ("obrigatorio" in entry and type(entry["obrigatorio"]) is not bool)):
                    return None
                fields.append({"nome":entry["nome"].lower(),"tipo":entry["tipo"].lower(),
                               "obrigatorio":entry.get("obrigatorio")})
            if len({x["nome"] for x in fields})!=len(fields):return None
            typed[k]=fields
        if not isinstance(d["parametros"],list) or not isinstance(d["dependencias"],list):return None
        if "pais" in d and (not isinstance(d["pais"],list) or len(d["pais"])>16 or
                           any(not isinstance(x,str) or not LABEL.fullmatch(x) for x in d["pais"])):
            return None
        if "perfil_serial" in d and (not isinstance(d["perfil_serial"],str) or len(d["perfil_serial"])>256):
            return None
        projection={"categoria":d["categoria"],"descricao":d["descricao"],**typed,
                    "parametros":d["parametros"],"pais":d.get("pais",[]),
                    "perfil_serial":d.get("perfil_serial")}
        if not callable(verify_contract):return None
        proof_ref=verify_contract(row,raw_sha,projection)
        if not _hashok(proof_ref):return None
        source_receipt=_digest(row)
        sig=_digest(projection)
        receipt=_digest(["native-motor-declaration-observation/1",raw_sha,source_receipt,sig,proof_ref])
        return {"schema":IDEA_SCHEMA,"source_sha256":raw_sha,"source_receipt_sha256":source_receipt,
                "idea_receipt_sha256":receipt,"signature_sha256":sig,
                "contract_receipt_sha256":proof_ref}
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        return None
    except Exception:
        return None
