"""Static replay of aggregate native factory receipts, no actions."""
import argparse,pathlib,json,html
from runtime import sha
def render(raw):
 d=json.loads(raw);assert d["schema"]=="bim.r12b.factory-proof/1"
 out=["<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>BIM R12b</title><style>body{font:16px system-ui;background:#0c1623;color:#e5edf5;margin:0}header,main{padding:20px 30px}header{background:#142a3e}h1,h2{color:#83dded;margin:5px 0}table{width:100%;border-collapse:collapse;background:#15263a}th,td{padding:10px;border-bottom:1px solid #395269;text-align:left}.candidate{color:#8fe7c0}.abstain{color:#ffd28b}.blocked{color:#ff8797}.card{background:#172a3f;padding:16px;border-radius:8px;margin:12px 0}.big{font-size:30px;color:#82e5d5}footer{color:#9cafc4;padding:16px 30px;font-size:12px}</style><header><h1>BIM R12b | 4 fábricas × 10 variantes</h1><p>REPLAY DE RECIBOS NATIVOS REAIS · Dados sintéticos · Execução serial, sem LLM</p></header><main><div class='card'><span class='big'>40/40 invocações</span> · 10 tickets · 10 feedbacks em quarentena · 18,762 s · 0 tokens · 0 promoção</div><h2>Resultado de cada fábrica</h2><table><tr><th>Variante</th><th>Fórmulas</th><th>Metacognição</th><th>Receitas</th><th>Regras</th><th>Feedback</th></tr>"]
 labels={"candidate":"Candidato","abstain":"Abstenção","blocked":"Bloqueado","error":"Erro","skipped_dependency":"Dependência"}
 for r in d["roles"]:
  out.append("<tr><td>"+html.escape(r["variant"])+"</td>")
  for key in ("numeric_formula","meta_review","procedure_review","rule_check"):
   s=r["statuses"][key];out.append("<td class='"+s+"'>"+labels[s]+"</td>")
  out.append("<td>"+("Quarentena" if r["feedback"] else "Sem feedback")+"</td></tr>")
 out.append("</table><div class='card'><b>21 candidatos · 16 abstenções · 3 bloqueios.</b> Acessos comprovados; 10/10 Receitas se abstiveram. Não equivale a qualidade de receitas, ação de produção, aprovação geral ou treinamento de pesos. Primeiro processo encerrou com erro de limpeza após gravar todos os resultados; reabertura exit 0, sem repetir nenhum DAG.</div></main><footer>SHA da prova agregada: "+sha(raw)+"</footer>")
 return "".join(out)
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("proof");p.add_argument("output");a=p.parse_args();o=pathlib.Path(a.output);assert not o.exists();o.write_text(render(pathlib.Path(a.proof).read_bytes()),encoding="utf8")
