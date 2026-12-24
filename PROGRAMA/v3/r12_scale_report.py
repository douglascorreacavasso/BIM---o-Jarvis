"""Static aggregate replay; no model execution, private identifiers or reference colors."""
import pathlib,json,html,argparse
from runtime import sha
def render(raw):
 d=json.loads(raw);assert d["schema"]=="bim.r12.scale-proof/1"
 a=d["aggregate"];c=d["counts"];r=d["variant_summaries"]
 out=["<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>BIM R12</title><style>body{background:#0d1725;color:#e0edf4;font:16px system-ui;margin:0}header,main{padding:20px 28px}header{background:#14283c}h1,h2{margin:5px 0;color:#7cdbef}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}.card{background:#16283c;border:1px solid #34566d;border-radius:9px;padding:14px}.big{font-size:40px;font-weight:bold;color:#7fe0d4}.bad{color:#ff9090}.muted{color:#a6b8c8}table{width:100%;border-collapse:collapse;margin:10px 0}th,td{text-align:left;padding:7px;border-bottom:1px solid #294358}footer{padding:16px 28px;color:#a6b8c8;font-size:12px}</style><header><h1>BIM R12 | Referência compartilhada e variantes</h1><p>REPLAY DE PROVA REAL · Estudo local isolado, objetivo sintético, zero LLM</p></header><main><div class='grid'>"]
 for number,title in [(c["active_n1"],"N1 exatos · 500/500 matemática"),(c["foundation_refs"],"Ingredientes separados"),(sum(c["higher_refs"].values()),"N2–10 · somente referência"),(len(r),"Variantes independentes")]:
  out.append(f"<div class='card'><div class='big'>{number}</div>{title}</div>")
 out.append("</div><h2 style='margin-top:18px'>Comparação congelada: REPROVADO ganho neural</h2><div class='grid'><div class='card'><div class='big'>%d/%d</div>Rank fixo</div><div class='card'><div class='big bad'>%d/%d</div>Rank neural</div><div class='card'><div class='big'>%.3fs</div>Sobreposição de janelas, 2 processos</div><div class='card'><div class='big'>0</div>Tokens / ações externas</div></div>"%(a["baseline"],a["holdout"],a["candidate"],a["holdout"],a["actual_overlap_s"]))
 out.append("<h2 style='margin-top:17px'>Cada papel: 64 treino · 8 holdout · pesos próprios · biblioteca única</h2><table><tr><th>Variante</th><th>Fixo</th><th>Neural</th><th>Resultado</th><th>Composições</th><th>Delta local</th></tr>")
 for v in r:
  b,n=v["baseline_correct"],v["candidate_correct"];status="Melhor" if n>b else ("Pior" if n<b else "Empate")
  out.append(f"<tr><td>{html.escape(v['variant'])}</td><td>{b}/8</td><td>{n}/8</td><td>{status}</td><td>{v['delta_counts']['compositions']}</td><td>{v['delta_bytes']:,} B</td></tr>")
 out.append("</table><div class='card'>14/14 verificações de infraestrutura · 80 novas misturas conferidas por cálculo independente · Biblioteca %s B + deltas %s B. N2–10 não executáveis; nenhum cérebro NERAEL copiado. Resultado não promove os pesos. A sobreposição mede a janela dos processos, não simultaneidade de CPU ativa.</div></main><footer>SHA da prova agregada: %s</footer>"%(f"{a['shared_db_bytes']:,}",f"{a['all_delta_bytes']:,}",sha(raw)))
 return "".join(out)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("proof");p.add_argument("output");a=p.parse_args();out=pathlib.Path(a.output);assert not out.exists();out.write_text(render(pathlib.Path(a.proof).read_bytes()),encoding="utf-8")
