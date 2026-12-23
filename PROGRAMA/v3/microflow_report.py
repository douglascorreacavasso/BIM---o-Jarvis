"""Render archived R11 proof as a static dashboard; no work or model is started."""
import json,html,pathlib,argparse
from runtime import sha
from microflow_engine import ROLES
def esc(x):return html.escape(str(x))
def render(proof):
    d=json.loads(proof);assert d["schema"]=="bim.r11.actual-experiment/1"
    p=["<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>BIM R11 | Microfluxos</title><style>*{box-sizing:border-box}body{margin:0;background:#0b1422;color:#dbe8f5;font:15px system-ui}header{padding:22px 28px;background:#12263a;border-bottom:1px solid #315776}main{padding:22px 28px;max-width:1480px;margin:auto}h1,h2{margin:5px 0 12px;color:#78dbf0}small,.muted{color:#a0b1c5}.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.panel,.stat,.role,.atom{background:#14253a;border:1px solid #35536c;border-radius:9px;padding:12px}.stat b{font-size:33px;color:#70e2db}.roles{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}.flow{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.atom{border-left:5px solid #62d995}.red{border-left-color:#ff6b79}.amber{border-left-color:#f7bf56}.gray{border-left-color:#92a0af}.green{border-left-color:#62d995}.bar{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}.tag{background:#27435e;padding:7px 12px;border-radius:7px}footer{padding:20px 28px;color:#92b2c9;font-size:13px}.panel{margin:10px 0}.count{font-size:18px;font-weight:700}</style><header><h1>BIM R11 · Microfluxos tipados</h1><p>REPLAY DE EVIDÊNCIA REAL · Experimento sintético A/B/C, CPU 1, sem LLM, sem produção</p></header><main><div class='stats'>"]
    labels={"A":"Ordem direta + guardas","B":"DAG + score fixo","C":"DAG + score neural"}
    for arm,t in d["totals"].items():
        p.append("<article class='stat'><h2>"+arm+" · "+labels[arm]+"</h2><b>"+esc(t["correct_roles"])+"/"+esc(t["total_roles"])+"</b><p>Decisões sintéticas corretas · "+esc(t["blocked_order"])+" bloqueios de ordem</p><small>"+esc(t["correct_abstentions"])+" abstenções corretas | "+esc(t["policy_violations"])+" violações</small></article>")
    p.append("</div><div class='bar'><span class='tag'>Ponte central · valida contratos/guardas</span><span class='tag'>Coordenador geral · ordem DAG e checkpoints</span><span class='tag'>9 neurônios logísticos separados · 5 pesos/papel</span><span class='tag'>0 ações externas</span></div><h2>Contribuição por papel · mesma reserva A/B/C</h2><div class='roles'>")
    for role,name in ROLES.items():
        counts={a:[x["correct"] for r in d["results"] if r["arm"]==a for x in r["evaluation"]["details"] if x["role"]==role] for a in "ABC"}
        w=d["weights"]["trained"][role]
        p.append("<section class='role'><b>"+esc(role.upper()+" · "+name)+"</b><div class='count'>"+" · ".join(a+" "+str(sum(counts[a]))+"/"+str(len(counts[a])) for a in "ABC")+"</div><small>Pesos C: "+esc(", ".join(f"{x:.2f}" for x in w))+"</small></section>")
    p.append("</div><h2>Fluxo registrado C · DAG de três papéis</h2><div class='flow'>")
    rr=next(x for x in d["results"] if x["arm"]=="C" and x["case"]=="cross-order")
    for i,a in enumerate(rr["run"]["trace"],1):
        p.append("<article class='atom "+esc(a["color"])+"'><b>#"+str(i)+" · "+esc(a["atom"])+"</b><p>"+esc(a["operation"])+" · "+esc(a["status"])+"</p><small>Dep.: "+esc(", ".join(a["dependencies"]) or "entrada")+" · "+esc(a["receipt_sha"][:12])+"</small></article>")
    p.append("</div><div class='panel'><b>Leitura causal no conjunto:</b> A→B corrige a ordem. B→C muda somente o score; cinco decisões adicionais corretas, abstenções preservadas. Três checkpoints retomados em processo separado. Nenhuma rede geral, nenhum LLM, nenhum ganho de velocidade comprovado.</div></main><footer>Fonte do painel: SHA "+sha(proof)+" · LEDs/cores são estados registrados, não pulsos neurais medidos. Fixture autoral; não homologação real.</footer></html>")
    return "".join(p)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("proof");ap.add_argument("output");a=ap.parse_args()
    src=pathlib.Path(a.proof).read_bytes();out=pathlib.Path(a.output);assert not out.exists();out.write_text(render(src),encoding="utf8")
