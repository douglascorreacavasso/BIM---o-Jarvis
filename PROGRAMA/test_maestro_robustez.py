"""Regressões sem Ollama, GPU, rede ou memória real."""
import json
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
sys.path.insert(0, str(Path(__file__).resolve().parent / "bat"))
import bim_maestro as m


class MaestroRobustez(unittest.TestCase):
    def executar(self, *respostas):
        provedor = SimpleNamespace(
            status=lambda: {"ativo": "externo", "provedores": [
                {"ativo": True, "local": False, "modelo": "teste"}]},
            conversar=Mock(side_effect=respostas))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]):
            resultado = m.pensar("Pergunta", [None, {"quem": "invalido", "fala": "ignorar"},
                                           {"quem": "doug", "fala": "Histórico"}])
        return resultado, provedor.conversar

    def test_campos_malformados_nao_destroem_fala(self):
        r, chamada = self.executar(json.dumps({"falas": [
            {"fala": "Resposta útil.", "imagens": 42, "cartao": {"titulo": []}},
            {"fala": {"invalido": True}}]}))
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["falas"]), 1)
        self.assertEqual(r["falas"][0]["imagens"], [])
        self.assertEqual(r["falas"][0]["cartao"]["titulo"], "")
        self.assertEqual(chamada.call_count, 1)

    def test_vazio_e_recuperacao(self):
        r, chamada = self.executar(None, '{"falas":[]}', "Resposta recuperada.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["falas"][0]["fala"], "Resposta recuperada.")
        self.assertEqual(chamada.call_count, 3)

    def test_json_quebrado_nao_vira_fala(self):
        r, chamada = self.executar('{"campo":', "Resposta simples.")
        self.assertTrue(r["ok"])
        self.assertEqual(r["falas"][0]["fala"], "Resposta simples.")
        self.assertEqual(chamada.call_count, 2)

    def test_metricas_invalidas(self):
        for valor in (None, "123", True, -1, float("nan"), float("inf"), 10 ** 400):
            d = m._medidas_modelo({"eval_count": valor, "eval_duration": 100}, "ollama", "teste", time.monotonic())
            self.assertIsNone(d["tokens_saida"])
            self.assertIsNone(d["tokens_por_s"])
        d = m._medidas_modelo({"eval_count": 20, "eval_duration": 2_000_000_000}, "ollama", "teste", time.monotonic())
        self.assertEqual(d["tokens_por_s"], 10)
        self.assertIsNone(d["carregar_s"])

    def test_contexto_solicitado_nao_inventado(self):
        local = m._medidas_modelo({}, "ollama", "teste", time.monotonic())
        externo = m._medidas_modelo({}, "externo", "teste", time.monotonic())
        self.assertEqual(local["contexto_solicitado"], m.CONTEXTO_OLLAMA)
        self.assertIsNone(externo["contexto_solicitado"])
        self.assertIsNone(local["tokens_entrada"])

    def test_rota_externa_nao_usa_modelo_local(self):
        status = {"ativo": "gemini", "provedores": [{"ativo": True, "modelo": "externo-teste"}]}
        with patch.dict(sys.modules, {"bim_provedores": SimpleNamespace(status=lambda: status)}):
            self.assertEqual(m.selecionar_rota_modelo("local"), ("gemini", "externo-teste"))

    def test_rota_local_normal_e_profunda(self):
        status = {"ativo": "ollama", "provedores": [{"ativo": True, "modelo": "normal"}],
                  "modelos_locais": ["normal", "profundo"]}
        with patch.dict(sys.modules, {"bim_provedores": SimpleNamespace(status=lambda: status)}), patch.object(m, "_config", return_value="profundo"), patch.object(m, "modo", return_value="profundo"):
            self.assertEqual(m.selecionar_rota_modelo(), ("ollama", "profundo"))
            status["modelos_locais"] = ["normal"]
            self.assertEqual(m.selecionar_rota_modelo(), ("ollama", "normal"))
            self.assertEqual(m.selecionar_rota_modelo("explicitado"), ("ollama", "explicitado"))

    def test_rota_capturada_nao_rele_configuracao(self):
        provedor = SimpleNamespace(status=Mock(side_effect=AssertionError("não reler")),
                                   conversar=Mock(return_value='{"falas":[{"fala":"Resposta."}]}'))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]):
            r = m.pensar("Pergunta", rota_modelo=("gemini", "modelo-capturado"))
        self.assertTrue(r["ok"])
        self.assertEqual(r["medidas"]["modelo"], "gemini · modelo-capturado")
        self.assertEqual(provedor.conversar.call_args.kwargs["modelo"], "modelo-capturado")
        provedor.status.assert_not_called()

    def test_sem_modelo_nao_faz_chamada(self):
        with patch.dict(sys.modules, {"bim_provedores": SimpleNamespace()}):
            self.assertFalse(m.pensar("Pergunta", rota_modelo=("ollama", None))["ok"])

    def test_tentativas_compartilham_prazo(self):
        relogio = [100.0]
        prazos = []
        def gerar(*args, **kwargs):
            prazos.append(kwargs["timeout"])
            relogio[0] += 4
            return '{"falas":[]}' if len(prazos) < 3 else "Resposta recuperada."
        provedor = SimpleNamespace(conversar=Mock(side_effect=gerar))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]), patch.object(m.time, "monotonic", side_effect=lambda: relogio[0]):
            r = m.pensar("Pergunta", timeout=10, rota_modelo=("gemini", "teste"))
        self.assertEqual(prazos, [10, 6, 2])
        self.assertEqual(r["tentativas_modelo"], 3)
        self.assertTrue(r["ok"])

    def test_prazo_esgotado_nao_reenvia(self):
        relogio = [100.0]
        def gerar(*args, **kwargs):
            relogio[0] += 11
            return '{"falas":[]}'
        provedor = SimpleNamespace(conversar=Mock(side_effect=gerar))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]), patch.object(m.time, "monotonic", side_effect=lambda: relogio[0]):
            r = m.pensar("Pergunta", timeout=10, rota_modelo=("gemini", "teste"))
        self.assertFalse(r["ok"])
        self.assertIn("esgotado", r["erro"])
        self.assertEqual(provedor.conversar.call_count, 1)
        self.assertEqual(r["tentativas_modelo"], 1)

    def test_falha_da_recuperacao_e_informada(self):
        r, chamada = self.executar('{"campo":', TimeoutError("prazo"))
        self.assertFalse(r["ok"])
        self.assertIn("prazo", r["erro"])
        self.assertEqual(r["tentativas_modelo"], 2)

    def test_comandos_explicitos_de_modo(self):
        casos = {
            "modo profundo": "entrar", "entra no modo profundo": "entrar",
            "BIM, pensa fundo nisso": "entrar", "vai pro modo profundo": "entrar",
            "por favor, ative o modo profundo": "entrar",
            "sair do modo profundo": "sair", "sai do modo profundo": "sair",
            "desliga o modo profundo": "sair", "modo normal": "sair",
            "volta ao normal": "sair", "modo rápido, por favor": "sair",
            "em que modo você está?": "qual", "qual é o seu modo?": "qual",
            "de que modo eu faço um bolo?": None, "bom dia, BIM": None,
            "me lembra de comprar pão amanhã": None, "o oceano é profundo": None,
            "O que é modo profundo?": None, "Não entre no modo profundo": None,
            "Explique como sair do modo profundo": None,
            "Compare modo normal e modo profundo": None,
            "Se eu ativar o modo profundo, o que acontece?": None,
            "Escreva um manual: modo profundo": None,
            "Não quero modo normal": None,
        }
        for frase, esperado in casos.items():
            with self.subTest(frase=frase):
                self.assertEqual(m.comando_de_modo(frase), esperado)

    def test_pedido_associado_independe_de_quantidade_de_palavras(self):
        self.assertEqual(m.interpretar_modo("modo profundo: explique SQL"), ("entrar", True))
        self.assertEqual(m.interpretar_modo("BIM, entre no modo profundo; explique a diferença entre memória e contexto"), ("entrar", True))
        self.assertEqual(m.interpretar_modo("modo profundo"), ("entrar", False))
        self.assertEqual(m.interpretar_modo("O que é modo profundo: explique"), (None, False))
        self.assertEqual(m.interpretar_modo("modo normal: teste"), (None, False))

    def test_descricao_modo_nao_confunde_configuracao_e_disponibilidade(self):
        st = {"ativo": "ollama", "provedores": [{"ativo": True, "modelo": "normal"}],
              "modelos_locais": ["normal", "especial"]}
        with patch.object(m, "_config", return_value="especial"), patch.object(m, "_MODO", {"profundo": True}):
            d = m.descricao_modo(st)
            self.assertTrue(d["profundo_ativo"])
            self.assertEqual(d["modelo"], "especial")
            st["modelos_locais"] = ["normal"]
            d = m.descricao_modo(st)
            self.assertEqual(d["modo"], "profundo")
            self.assertEqual(d["modo_efetivo"], "normal")
            self.assertFalse(d["profundo_ativo"])
            self.assertNotIn("27B", d["rotulo"])

    def test_modo_profundo_nao_troca_provedor_externo(self):
        st = {"ativo": "gemini", "provedores": [{"ativo": True, "modelo": "externo"}]}
        with patch.dict(sys.modules, {"bim_provedores": SimpleNamespace(status=lambda: st)}), patch.object(m, "_MODO", {"profundo": False}):
            falas = m.trocar_modo("entrar")
            self.assertIn("externo", falas[0]["fala"])
            self.assertEqual(m.modo(), "normal")
            m.definir_modo(True)
            d = m.descricao_modo(st)
            self.assertEqual(d["provedor"], "gemini")
            self.assertEqual(d["modelo"], "externo")
            self.assertFalse(d["profundo_ativo"])

    def test_modo_profundo_com_modelo_configurado(self):
        st = {"ativo": "ollama", "provedores": [{"ativo": True, "modelo": "normal"}],
              "modelos_locais": ["normal", "especial"]}
        with patch.dict(sys.modules, {"bim_provedores": SimpleNamespace(status=lambda: st)}), patch.object(m, "_MODO", {"profundo": False}), patch.object(m, "_config", return_value="especial"):
            self.assertIn("ligado", m.trocar_modo("entrar")[0]["fala"])
            self.assertEqual(m.modo(), "profundo")
            m.trocar_modo("sair")
            self.assertEqual(m.modo(), "normal")

    def test_conteudo_ollama(self):
        for valor in (None, [], {"message": []}, {"message": {"content": 42}}):
            self.assertEqual(m._conteudo_ollama(valor), "")
        self.assertEqual(m._conteudo_ollama({"message": {"content": " OK "}}), "OK")


    def test_local_fallback_uses_installed_light_model(self):
        provedor=SimpleNamespace(_ollama_modelos=lambda:['primary','gemma3:4b','nomic-embed-text'])
        with patch.dict(sys.modules,{'bim_provedores':provedor}), patch.object(m,'sem_pensar',return_value={}), patch.object(m,'placa',return_value=[]), patch.object(m,'_gerar_local',side_effect=[m.RespostaLocalInvalida('truncada'),{'message':{'content':'{"falas":[{"fala":"Recuperado."}]}'}}]) as gerar:
            r=m.pensar('Pergunta',rota_modelo=('ollama','primary'))
        self.assertTrue(r['ok'])
        self.assertEqual(r['tentativas_modelo'],2)
        self.assertEqual([x['modelo'] for x in r['modelos_tentados']],['primary','gemma3:4b'])
        self.assertIn('gemma3:4b',r['medidas']['modelo'])
        self.assertEqual(gerar.call_args.args[0]['keep_alive'],'2m')

    def test_local_timeout_does_not_start_another_generation(self):
        provedor=SimpleNamespace(_ollama_modelos=Mock(return_value=['gemma3:4b']))
        with patch.dict(sys.modules,{'bim_provedores':provedor}), patch.object(m,'sem_pensar',return_value={}), patch.object(m,'placa',return_value=[]), patch.object(m,'_gerar_local',side_effect=TimeoutError('tempo esgotado')) as gerar:
            r=m.pensar('Pergunta',rota_modelo=('ollama','primary'))
        self.assertFalse(r['ok'])
        self.assertEqual(r['tentativas_modelo'],1)
        self.assertEqual(gerar.call_count,1)
        provedor._ollama_modelos.assert_not_called()

    def test_local_truncation_rejected_by_real_parser(self):
        from contextlib import nullcontext
        for payload in [{'message':{'content':'parcial'},'done_reason':'length'}, {'message':{'content':'parcial'},'done':False}, []]:
            resposta=Mock()
            resposta.read.return_value=json.dumps(payload).encode()
            resposta.__enter__=Mock(return_value=resposta)
            resposta.__exit__=Mock(return_value=False)
            with patch.object(m,'generation_slot',return_value=nullcontext()), patch.object(m.urllib.request,'urlopen',return_value=resposta):
                with self.assertRaises(m.RespostaLocalInvalida):
                    m._gerar_local({'model':'fixture'},m.time.monotonic()+10)

    def test_recuperacao_textual_preserva_contexto(self):
        provedor = SimpleNamespace(conversar=Mock(side_effect=['{"campo":', "Resposta recuperada."]))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "placa", return_value=[]):
            r = m.pensar("Pergunta", extra_sistema="CONTEUDO_DE_REFERENCIA_123",
                         rota_modelo=("gemini", "teste"))
        self.assertTrue(r["ok"])
        chamadas = provedor.conversar.call_args_list
        for chamada in chamadas:
            self.assertIn("CONTEUDO_DE_REFERENCIA_123", chamada.args[0][0]["content"])
            self.assertIn(m.SISTEMA, chamada.args[0][0]["content"])
        self.assertIn("texto simples", chamadas[-1].args[0][0]["content"])
        self.assertIn("tempo_maestro_s", r)

    def test_tempo_maestro_inclui_modelos_alternativos(self):
        relogio = [100.0]
        def gerar(*args, **kwargs):
            relogio[0] += 5
            if relogio[0] == 105:
                return {"ok": False, "recuperavel": True, "tentativas_modelo": 1, "erro": "falhou"}
            return {"ok": True, "tentativas_modelo": 1, "medidas": {"segundos": 5}}
        provedor = SimpleNamespace(_ollama_modelos=lambda: ["gemma3:4b"])
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "_pensar_modelo", side_effect=gerar), patch.object(m.time, "monotonic", side_effect=lambda: relogio[0]):
            r = m.pensar("Pergunta", rota_modelo=("ollama", "principal"))
        self.assertEqual(r["tempo_maestro_s"], 10)
        self.assertEqual(r["medidas"]["segundos"], 5)
        self.assertEqual(r["tentativas_modelo"], 2)

    def test_descoberta_alternativa_falha_sem_perder_diagnostico(self):
        provedor = SimpleNamespace(_ollama_modelos=Mock(side_effect=OSError("offline")))
        with patch.dict(sys.modules, {"bim_provedores": provedor}), patch.object(m, "_pensar_modelo", return_value={"ok":False,"recuperavel":True,"tentativas_modelo":1,"erro":"falha original"}) as pensar:
            r = m.pensar("Pergunta", rota_modelo=("ollama", "principal"))
        self.assertEqual(r["erro"], "falha original")
        self.assertEqual(pensar.call_count, 1)
        self.assertEqual(len(r["modelos_tentados"]), 1)

    def test_local_recovery_is_bounded(self):
        provedor=SimpleNamespace(_ollama_modelos=lambda:['gemma3:4b','llama3.1:8b','qwen2.5:latest','gemma4:latest'])
        with patch.dict(sys.modules,{'bim_provedores':provedor}), patch.object(m,'_pensar_modelo',return_value={'ok':False,'recuperavel':True,'tentativas_modelo':1,'erro':'fixture'}) as pensar:
            r=m.pensar('Pergunta',rota_modelo=('ollama','primary'))
        self.assertFalse(r['ok'])
        self.assertEqual(pensar.call_count,3)
        self.assertEqual(r['tentativas_modelo'],3)

if __name__ == "__main__":
    unittest.main()
