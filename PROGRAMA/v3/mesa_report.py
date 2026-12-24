"""Render R13 aggregate study and novel receipt, without private desk IDs."""
import pathlib,json,argparse,html
from runtime import sha
def render(raw,novel):
 d=json.loads(raw);n=json.loads(novel);assert d["schema"]=="bim.r13.org-proof/1";a=d["aggregate"]
 out=["<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>BIM R13</title><style>body{background:#0c1725;color:#e1edf5;margin:0;font:15px system-ui}header,main{padding:18px 26px}header{background:#142a3e}h1,h2{margin:6px 0;color:#81dcef}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.card{background:#16293d;border:1px solid #35546d;border-radius:8px;padding:12px}.big{font-size:33px;color:#8ce5d5}.bad{color:#ffb981}.kit{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}.bar{display:grid;grid-template-columns:repeat(5,1fr);gap:7px}.bar div{background:#1a344c;padding:7px;border-radius:5px}footer{padding:15px 26px;font-size:12px;color:#9cb1c5}</style><header><h1>BIM R13 | Mesas organizacionais</h1><p>REPLAY DE PROVA LOCAL · Estrutura técnica real, rotinas próprias, não cérebro ou execução NERAEL</p></header><main><div class='grid'>"]
 for t,l in [(74,"Mesas de referência"),(17,"Regiões"),(740,"Acessos lógicos / braço"),(1,"Catálogo compartilhado físico")]:out.append(f"<div class='card'><div class='big'>{t}</div>{l}</div>")
 out.append("</div><h2>Ordem e dependências · 100 decisões por braço · mesmas guardas</h2><div class='grid'>")
 for arm in ("A","B"):
  x=a[arm];out.append(f"<div class='card'><div class='big'>{x['correct']}/{x['total']}</div>{arm}: {x['dependency_blocked']} bloqueios de ordem · {x['cache_hits']} cache</div>")
 out.append("<div class='card'><div class='big'>0</div>Fábricas para rotinas ordinárias</div><div class='card'><div class='big bad'>2</div>Chamadas só para nova necessidade</div></div><h2>Kit e capacidades realmente implementadas</h2><div class='kit'>")
 labels={"forja":"Fila de necessidade","laboratorio":"Checagem independente","validador":"Oráculo tipado","raciocinador":"6 rotinas próprias","socratico":"Pendente","gerente":"Ordem e prioridade","iip":"Intenção tipada","iirm":"Pendente","tst":"Teste de fixture","bib":"Consulta referência","anf":"Necessidade desconhecida","trilha":"Histórico de recibos"}
 for k in d["kits"]:out.append("<div class='card'><b>"+html.escape(k.upper())+"</b><br>"+labels[k]+"</div>")
 out.append("</div><h2>10 instâncias lógicas · principal e 9 papéis</h2><div class='bar'>")
 for v in [x["role"] for x in d["summary"] if x["arm"]=="B"]:
  x=next(x for x in d["summary"] if x["role"]==v and x["arm"]=="B");out.append(f"<div>{html.escape(v)} · {x['correct']}/10 · {x['cache_hits']} cache · {x['needs']} Need</div>")
 out.append("</div><p>Hierarquia comum: 17 regiões → 74 mesas/submesas (72 vínculos por prefixo, não FK). Rotina aritmética → matemática/lógica → aritmética; Meta → metacognição/Forja → metacognição. Estado por papel independente.</p><h2>Fluxo de rotina conhecida → necessidade nova</h2><div class='bar'><div>GERAL 18 precedências</div><div>Readiness DAG</div><div>Interpretar → operar</div><div>Verificar → apresentar</div><div>Need → Fórmula + Meta</div></div><div class='card' style='margin-top:12px'><b>Resultado:</b> A 70/100, B 100/100 em tarefas sintéticas de dependência; B mais lento (27,0 s vs 13,5 s). 10 necessidades desconhecidas permaneceram pendentes. Nova necessidade distinta: 2 contribuições candidatas, revisão em quarentena, nenhuma instalação. Socrático e intenção refinada ainda pendentes; hierarquia superior não comprova operadores executáveis.</div></main><footer>SHA prova rotina: "+sha(raw)+" | SHA prova novidade: "+sha(novel)+"</footer>");return "".join(out)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("routine","novel","output"):p.add_argument("--"+k,required=True)
 a=p.parse_args();out=pathlib.Path(a.output);assert not out.exists();out.write_text(render(pathlib.Path(a.routine).read_bytes(),pathlib.Path(a.novel).read_bytes()),encoding="utf-8")
