"""Synthetic native checkpoint fixtures; real CLI reads/writes only a temp directory."""
import hashlib
import json
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from bim_retomada import STEPS, analisar, recomendar, registrar
CLI=pathlib.Path(__file__).with_name("bim_retomada.py")
def fixture(k,status="travada",tool="memoria"):
    return dict(id=f"20261222_{k:06d}_local",status=status,passo=15,ultima_mudanca=12,
                ultimo_teste_ok=13,executados=[dict(arquivo="exemplo.py",codigo=0,passo=13)],
                janela=[dict(ferramenta=tool,ok=False,argumentos={"caminho":"/não-emitir"},resultado={"erro":"não-emitir"})],
                objetivo="não-emitir",feito=[],plano=[],fatos=[],escritos=["exemplo.py"])

def preferido(status,tool):
    # Test rubric only: true follow-up varies with BOTH interruption and tool family.
    return STEPS[1] if (status=="limite") != (tool=="memoria") else STEPS[0]

class RetomadaTest(unittest.TestCase):
    def test_holdout_projetos_interrupcoes(self):
        db=sqlite3.connect(":memory:")
        count=0
        training={f"projeto_treino_{i}" for i in range(4)}
        evaluation={f"projeto_reserva_{i}" for i in range(6)}
        self.assertFalse(training&evaluation)
        contexts=[(s,t) for s in ("travada","limite") for t in ("memoria","executar")]
        for group in sorted(training):
            for s,t in contexts:
                for _ in range(3):
                    doc=fixture(count+1,s,t)
                    for a in STEPS:
                        self.assertTrue(registrar(doc,db,group,a,int(a==preferido(s,t))))
                        count+=1
        baseline=heuristic=learned=reverse_base=reverse_learned=0
        for i,group in enumerate(sorted(evaluation)):
            for j,(s,t) in enumerate(contexts):
                doc=fixture(9000+i*100+j*11,s,t)
                result=recomendar(doc,db,group)
                self.assertFalse(result["executa"])
                expected=preferido(s,t)
                baseline+=result["baseline"]==expected
                heuristic+=(STEPS[1] if t=="memoria" else STEPS[0])==expected
                learned+=result["sugestao"]==expected
                reverse_base+=result["baseline"]!=expected
                reverse_learned+=result["sugestao"]!=expected
        self.assertEqual((count,baseline,heuristic,learned,reverse_base,reverse_learned),(96,12,12,24,12,0))
        print(json.dumps(dict(treino=count,reserva=24,baseline=baseline,heuristica=heuristic,consultor=learned,
                              inversao=dict(baseline=reverse_base,consultor=reverse_learned))))

    def test_regras_nao_aprendidas(self):
        for state in ("andando","concluida","desconhecida"):
            self.assertIsNone(recomendar(fixture(1,state))["sugestao"])
        doc=fixture(2);doc["ultimo_teste_ok"]=11
        self.assertEqual(recomendar(doc)["sugestao"],STEPS[1])
        doc["passo"]=True
        self.assertIsNone(recomendar(doc)["sugestao"])
        db=sqlite3.connect(":memory:")
        for i in range(4):
            registrar(fixture(i+10),db,"mesmo_projeto",STEPS[1],1)
        self.assertEqual(recomendar(fixture(3),db,"mesmo_projeto")["modo"],"sem_suporte_independente")

    def test_cli_persistencia_dedup_e_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            raiz=pathlib.Path(d)/"tarefas";doc=fixture(1);tid=doc["id"]
            pasta=raiz/tid;pasta.mkdir(parents=True)
            path=pasta/"tarefa.json";path.write_text(json.dumps(doc),encoding="utf-8")
            sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
            before=sha(path)
            def call(*args,task=tid,accepted=True):
                r=subprocess.run([sys.executable,str(CLI),"--raiz",str(raiz),"--tarefa",task,*args],
                                 text=True,capture_output=True,check=False)
                self.assertEqual(r.returncode,0 if accepted else 2,r.stderr)
                self.assertNotIn("não-emitir",r.stdout)
                return json.loads(r.stdout) if accepted else None
            flags=["--memoria",str(pathlib.Path(d)/"bim-retomada-v1.sqlite3"),"--grupo","lote_a"]
            self.assertEqual(call(*flags)["modo"],"auditoria_manual")
            self.assertFalse(pathlib.Path(flags[1]).exists())
            self.assertTrue(call(*flags,"--feedback",STEPS[0],"--util","1")["registrado"])
            flags[-1]="outro_nome"
            self.assertFalse(call(*flags,"--feedback",STEPS[0],"--util","0")["registrado"])
            with sqlite3.connect(flags[1]) as db:
                self.assertEqual(db.execute("SELECT grupo,util FROM revisoes_bim_v1").fetchall(),[("lote_a",1)])
            self.assertEqual(call(*flags)["modo"],"sem_suporte_independente")
            self.assertEqual(call()["modo"],"auditoria_manual")
            self.assertEqual(before,sha(path))
            call(task="../externo",accepted=False)
            self.assertEqual(sorted(p.name for p in pasta.iterdir()),["tarefa.json"])
            if sys.platform!="win32":
                outro=raiz/"20261222_000003_local";outro.mkdir()
                (outro/"tarefa.json").symlink_to(path)
                call(task=outro.name,accepted=False)

if __name__=="__main__":unittest.main()
