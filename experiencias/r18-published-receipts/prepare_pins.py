"""Hydrate immutable Git blob pins from local authorized clones; no network."""
import argparse,base64,hashlib,json,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--proof",required=True);a=p.parse_args()
root=pathlib.Path(a.root)
rows=json.loads(pathlib.Path(a.proof).read_text())["source_pins"]
for r in rows:
    repo=root/r["repo"]
    assert repo.is_dir(),repo
    b=subprocess.check_output(["git","-C",str(repo),"show",r["commit"]+":"+r["path"]])
    assert hashlib.sha256(b).hexdigest()==r["sha256"]
    assert hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==r["blob"]
    r["b64"]=base64.b64encode(b).decode()
print(json.dumps(rows,ensure_ascii=False,indent=2))
