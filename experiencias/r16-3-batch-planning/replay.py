"""Replay offline using supplied native source files, no network or filesystem writes.
Usage: python -B replay.py RUNTIME_PY MANAGER_HUB_PY TRIAGE_R162_PY TRIAGE_R163_PY TEST_R163_PY
Use runtime.py and manager_hub.py from ancestor 7319e390edffd18a744612181a2fca7001dbe8da.
Use triage_r162.py from R16.2 published source. Executes helpers without launching app.
"""
import ast,sys,types,json,hashlib,re,pathlib
p=dict(zip(("runtime","manager","base","cand","test"),[pathlib.Path(a).read_text(encoding="utf8") for a in sys.argv[1:]]))
def exact_symbols(modname,src,names):
    mod=types.ModuleType(modname);sys.modules[modname]=mod
    mod.__dict__.update(json=json,hashlib=hashlib,re=re)
    tree=ast.parse(src);nodes=[]
    for n in tree.body:
        if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names:nodes.append(n)
        elif isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets):nodes.append(n)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),modname,"exec"),mod.__dict__)
    return mod
runtime=exact_symbols("runtime",p["runtime"],{"canonical","sha","Refused"})
manager=types.ModuleType("manager_hub");sys.modules["manager_hub"]=manager
manager.__dict__.update(re=re,Refused=runtime.Refused)
mt=ast.parse(p["manager"]);nodes=[n for n in mt.body if isinstance(n,ast.FunctionDef) and n.name=="require" or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in {"ID","HEX"} for t in n.targets)]
exec(compile(ast.Module(body=nodes,type_ignores=[]),"manager_hub","exec"),manager.__dict__)
for name,src in [("triage_r162",p["base"]),("triage_r163",p["cand"])]:
    mod=types.ModuleType(name);sys.modules[name]=mod;exec(compile(src,name,"exec"),mod.__dict__)
exec(compile(p["test"],"test_r163.py","exec"),{"__name__":"__main__"})
