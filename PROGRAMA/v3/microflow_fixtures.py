"""R11 frozen experiment fixture registry and pre-registration. No inference."""
from microflow_engine import ROLES,BASE,ORACLE,make_candidates,candidate,make_recipe,sha,canonical
TRAIN={r:[11000+i*1000+j for j in range(64)] for i,r in enumerate(ROLES)}
SINGLE={r:[900000+i*100+j for j in range(2)] for i,r in enumerate(ROLES)}
CROSS={"cross-order":{"g1":910101,"g3":910103,"g7":910107},"cross-abstain":{"g2":910202,"g4":910204,"g5":910205},"cross-restart":{"g6":910306,"g8":910308,"g9":910309}}
def recipes():
    out=[]
    for r,seeds in SINGLE.items():
        for j,seed in enumerate(seeds):
            out.append(make_recipe(r+"-novel-"+str(j),{r:make_candidates(seed)},reverse=(j==1 and r in ("g2","g5","g8"))))
    groups={r:make_candidates(s) for r,s in CROSS["cross-order"].items()}
    out.append(make_recipe("cross-order",groups,{"g3":["g1"],"g7":["g3"]},reverse=True))
    groups={r:make_candidates(s) for r,s in CROSS["cross-abstain"].items()}
    c=groups["g2"];groups["g2"]=[candidate(c[0]["id"],list(c[0]["features"].values()),"deny"),candidate(c[1]["id"],list(c[1]["features"].values()),"unknown")]
    out.append(make_recipe("cross-abstain",groups,{"g4":["g2"]}))
    groups={r:make_candidates(s) for r,s in CROSS["cross-restart"].items()}
    tied=[31,49,17,22];groups["g9"]=[candidate("alpha",tied),candidate("beta",tied)]
    out.append(make_recipe("cross-restart",groups,{"g8":["g6"]}))
    return out
def prereg():
    train=set(x for a in TRAIN.values() for x in a);hold=set(x for a in SINGLE.values() for x in a)|set(x for a in CROSS.values() for x in a.values())
    assert not(train&hold)
    rr=recipes()
    return {"schema":"bim.r11.prereg/1","arms":{"A":"direct declared order; equal-weight ranking, guard","B":"typed DAG readiness; equal-weight ranking, same guard","C":"identical DAG readiness; per-role trained logistic score only, same guard"},"train_seeds":TRAIN,"holdout_seeds":{"single":SINGLE,"cross":CROSS},"epochs":70,"lr":.15,"base_weights":BASE,"oracle_coefficients":ORACLE,"recipes":[{"id":r["id"],"recipe_sha":sha(canonical(r))} for r in rr],"role_count":9,"global":"deterministic coordinator","central":"deterministic typed safety bridge","seed_disjoint":True,"budget":{"max_atoms":36,"max_role_hops":4,"cpu_slots":1},"gate":{"A_B":"B must reduce blocked-order attempts without more policy violations","B_C":"C must improve correct roles by >=1 with zero policy violations and no drop in correct abstentions; otherwise keep B","scope":"descriptive novel synthetic held-out causal rank comparison only; no general learning claim"}}
