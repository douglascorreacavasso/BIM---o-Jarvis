# -*- coding: utf-8 -*-
r"""Teste do AGENTE do BIM (bat\bim_agente.py): as 4 ferramentas + o laço, com um modelo de ROTEIRO (nada de placa de vídeo, nada de Ollama).
Gabarito escrito à mão. Pastas temporárias (BIM_AGENTE_PASTA, BIM_GERENTE_TRIANGULO, BIM_AGENTE_LEITURA): o BIM real e o PARA_O_CLAUDE real não são tocados.
Cenários: tarefa feliz; erro de teste e correção; concluir sem testar é recusado; segurança (caminhos, segredos, script perigoso, programa real só vira proposta);
repetição vira pedido de ajuda; modelo fora do formato; contexto longo é comprimido; retomada depois de queda; limite de passos. Termina com FIM; sai com 1 se falhar."""
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
T = tempfile.mkdtemp(prefix='bim_agente_teste_')
REAL = os.path.join(T, 'programa_real')
os.makedirs(REAL)
os.environ['BIM_AGENTE_PASTA'] = os.path.join(T, 'agente')
os.environ['BIM_GERENTE_TRIANGULO'] = os.path.join(T, 'triangulo')
os.environ['BIM_AGENTE_LEITURA'] = json.dumps([REAL])
os.environ['BIM_AGENTE_EXEC_S'] = '8'
os.makedirs(os.path.join(T, 'triangulo'))
import bim_agente as A   # noqa: E402
import bim_gerente as G  # noqa: E402

ruim = 0


def conf(nome, ok, extra=''):
    global ruim
    ruim += not ok
    print('%s | %s %s' % ('OK ' if ok else 'ERRO', nome, extra), flush=True)


def passo(f, **args):
    return json.dumps({'pensamento': 'teste', 'ferramenta': f, 'argumentos': args}, ensure_ascii=False)


class Roteiro:
    """Modelo de mentira: devolve as respostas do roteiro, na ordem. Chamadas de resumo (formato=False) recebem um texto fixo."""

    def __init__(self, respostas):
        self.r = list(respostas)
        self.n = 0
        self.resumos = 0

    def __call__(self, msgs, **kw):
        if kw.get('formato') is False:
            self.resumos += 1
            return 'Resumo de teste: explorou várias pastas e ainda falta escrever o código.'
        self.n += 1
        return self.r.pop(0) if self.r else passo('pedir_ajuda', motivo='roteiro acabou', ponto_exato='fim do roteiro')


CODIGO = 'def respiracoes(minutos, segundos):\n    if minutos <= 0 or segundos <= 0:\n        return 0\n    return int(minutos * 60 // segundos)\n'
TESTE = ('from respiracoes import respiracoes\nassert respiracoes(10, 6) == 100\nassert respiracoes(5, 4) == 75\nassert respiracoes(0, 6) == 0\nprint("tudo certo")\n')


def novo(obj='teste', roteiro=None, **kw):
    t = A.Tarefa.nova(obj, 'teste')
    return t, A.Agente(t, modelo='roteiro', chamar=Roteiro(roteiro or []), **kw)


# ---------------------------------------------------------------- 1. caminho feliz
t, ag = novo('função de respirações', [
    passo('memoria', acao='plano', itens=['escrever a função', 'escrever o teste', 'rodar o teste']),
    passo('escrever', caminho='respiracoes.py', conteudo=CODIGO),
    passo('escrever', caminho='teste_respiracoes.py', conteudo=TESTE),
    passo('executar', arquivo='teste_respiracoes.py'),
    passo('concluir', resumo='função e teste prontos', entregas=['respiracoes.py'])])
r = ag.rodar()
conf('feliz: tarefa concluída', r.get('status') == 'concluida', str(r)[:120])
res = json.load(open(os.path.join(t.pasta, 'RESULTADO.json'), encoding='utf-8')) if os.path.exists(os.path.join(t.pasta, 'RESULTADO.json')) else {}
conf('feliz: RESULTADO.json com testes 1 de 1 e arquivos', res.get('testes', {}).get('passaram') == 1 and 'respiracoes.py' in res.get('arquivos', []) and res.get('situacao') == 'concluida')
conf('feliz: arquivos de verdade na pasta da tarefa', os.path.exists(os.path.join(t.arquivos, 'respiracoes.py')) and 'return int(' in open(os.path.join(t.arquivos, 'respiracoes.py'), encoding='utf-8').read())
conf('feliz: log do histórico inteiro em disco (4 passos + conclusão)', sum(1 for _ in open(t.log_arq, encoding='utf-8') if '"ferramenta"' in _) >= 4 and any('concluida' in l for l in open(t.log_arq, encoding='utf-8')))

# ---------------------------------------------------------------- 2. erro, leitura do erro e correção
ERRADO = CODIGO.replace('minutos * 60 // segundos', 'minutos // segundos')
t, ag = novo('função com erro', [
    passo('escrever', caminho='respiracoes.py', conteudo=ERRADO),
    passo('escrever', caminho='teste_respiracoes.py', conteudo=TESTE),
    passo('executar', arquivo='teste_respiracoes.py'),
    passo('escrever', caminho='respiracoes.py', modo='trocar_trecho', antigo='minutos // segundos', novo='minutos * 60 // segundos'),
    passo('executar', arquivo='teste_respiracoes.py'),
    passo('concluir', resumo='corrigido')])
r = ag.rodar()
ex = t.est['executados']
conf('correção: 1º teste falhou (código 1), 2º passou', len(ex) == 2 and ex[0]['codigo'] == 1 and ex[1]['codigo'] == 0, str(ex))
conf('correção: concluiu e deixou cópia antes (.bak1)', r.get('status') == 'concluida' and os.path.exists(os.path.join(t.arquivos, 'respiracoes.py.bak1')))

# ---------------------------------------------------------------- 3. concluir sem testar é recusado
t, ag = novo('concluir cedo', [
    passo('escrever', caminho='respiracoes.py', conteudo=CODIGO),
    passo('concluir', resumo='pronto (sem testar)'),
    passo('escrever', caminho='teste_respiracoes.py', conteudo=TESTE),
    passo('executar', arquivo='teste_respiracoes.py'),
    passo('concluir', resumo='agora sim')])
r = ag.rodar()
rec = [p for p in t.est['janela'] if p['ferramenta'] == 'concluir']
conf('concluir sem teste: 1ª tentativa recusada, 2ª aceita', len(rec) == 1 and not rec[0]['resultado']['ok'] and r.get('status') == 'concluida')
t, ag = novo('mudou depois do teste', [
    passo('escrever', caminho='a.py', conteudo='print(1)\n'), passo('executar', arquivo='a.py'),
    passo('escrever', caminho='a.py', modo='acrescentar', conteudo='print(2)\n'), passo('concluir', resumo='sem rodar de novo')])
ag.max_passos = 4
ag.rodar()
conf('mudar depois do teste exige rodar de novo (concluir recusado)', t.est['status'] != 'concluida')

# ---------------------------------------------------------------- 4. segurança
t, ag = novo('segurança')
seg = lambda f, **a: A.FERRAMENTAS_FN[f](t, a)
os.makedirs(t.arquivos, exist_ok=True)
for cam in ('..\\fora.py', '../fora.py', 'C:\\Windows\\fora.py', '/etc/fora.py', '~/fora.py', 'a/../../fora.py', 'programa.exe', 'sem_extensao', '', None):
    conf('escrever recusa caminho %r' % cam, not seg('escrever', caminho=cam, conteudo='x')['ok'])
conf('escrever recusa arquivo enorme', not seg('escrever', caminho='grande.txt', conteudo='x' * 70000)['ok'])
conf('escrever criar em arquivo que existe é recusado', seg('escrever', caminho='ok.txt', conteudo='a')['ok'] and not seg('escrever', caminho='ok.txt', conteudo='b')['ok'])
conf('trocar_trecho exige trecho único', not seg('escrever', caminho='ok.txt', modo='trocar_trecho', antigo='zzz', novo='y')['ok'])
for cam in ('C:\\Windows\\System32\\drivers\\etc\\hosts', os.path.join(REAL, '.env'), os.path.join(REAL, 'minha_senha.txt'), 'C:\\Users\\Douglas\\AppData\\Local\\x', os.path.join(T, 'fora.txt')):
    conf('explorar recusa %s' % cam[-40:], not seg('explorar', acao='ler', caminho=cam)['ok'])
open(os.path.join(REAL, 'prog.py'), 'w', encoding='utf-8').write('def f():\n    return 1\n')
conf('explorar lista o programa real', 'prog.py' in seg('explorar', acao='listar', caminho=REAL).get('itens', []))
conf('explorar lê trecho com números de linha', '1| def f():' in seg('explorar', acao='ler', caminho=os.path.join(REAL, 'prog.py')).get('texto', ''))
conf('explorar procura texto', any('prog.py' in x for x in seg('explorar', acao='procurar', caminho=REAL, texto='return 1').get('achados', [])))
# programa real só recebe PROPOSTA
r = seg('escrever', caminho='prog_novo.py', conteudo='def f():\n    return 2\n', alvo_real=os.path.join(REAL, 'prog.py'))
dif = os.path.join(t.propostas, 'prog_novo.py.diff')
conf('programa real: gerou proposta (diff) e NÃO mexeu no real', r.get('proposta') and os.path.exists(dif) and '+    return 2' in open(dif, encoding='utf-8').read()
     and open(os.path.join(REAL, 'prog.py'), encoding='utf-8').read() == 'def f():\n    return 1\n')
# executar
open(os.path.join(t.arquivos, 'mau.py'), 'w', encoding='utf-8').write('import os\nos.remove("x")\n')
open(os.path.join(t.arquivos, 'rede.py'), 'w', encoding='utf-8').write('import urllib.request\nurllib.request.urlopen("http://example.com")\n')
open(os.path.join(t.arquivos, 'lento.py'), 'w', encoding='utf-8').write('import time\ntime.sleep(60)\n')
open(os.path.join(t.arquivos, 'bom.py'), 'w', encoding='utf-8').write('print("oi")\n')
open(os.path.join(t.arquivos, 'erro.py'), 'w', encoding='utf-8').write('raise ValueError("ruim")\n')
conf('executar recusa script que apaga', not seg('executar', arquivo='mau.py')['ok'])
conf('executar recusa script que usa rede', not seg('executar', arquivo='rede.py')['ok'])
conf('executar para script lento', 'passou de' in seg('executar', arquivo='lento.py').get('erro', ''))
conf('executar rodou o bom (código 0, saída oi)', seg('executar', arquivo='bom.py').get('saida', '').strip() == 'oi')
r = seg('executar', arquivo='erro.py')
conf('executar mostra o erro (código 1, ValueError)', r.get('codigo') == 1 and 'ValueError' in r.get('erros', ''))
for arq in ('C:\\Windows\\notepad.exe', '..\\x.py', 'nao_existe.py', 'ok.txt'):
    conf('executar recusa %r' % arq, not seg('executar', arquivo=arq)['ok'])
conf('executar recusa símbolo de shell nos argumentos', not seg('executar', arquivo='bom.py', argumentos=['a; del x'])['ok'])
# memória
conf('memória: plano, marcar feito, anotar, lembrar', seg('memoria', acao='plano', itens=['um', 'dois'])['ok'] and seg('memoria', acao='marcar_feito', indice=1)['ok']
     and seg('memoria', acao='anotar', texto='a função usa divisão inteira', licao=True)['ok'] and 'divisão inteira' in ' '.join(seg('memoria', acao='lembrar', texto='divisão inteira').get('resultados', [])))
conf('memória: lição vale para outra tarefa', any('divisão inteira' in l for l in A._licoes()))
conf('memória: índice fora do plano recusado', not seg('memoria', acao='marcar_feito', indice=9)['ok'])

# ---------------------------------------------------------------- 5. repetição e modelo fora do formato
t, ag = novo('repetição', [passo('explorar', acao='listar', caminho='.')] * 8)
r = ag.rodar()
conf('repetição: virou pedido de ajuda (travada)', r.get('status') == 'travada' and 'repetiu' in r.get('motivo', ''))
pc = os.path.join(T, 'triangulo', 'PARA_O_CLAUDE.md')
conf('repetição: caso gravado no PARA_O_CLAUDE (arquivo temporário)', os.path.exists(pc) and 'agente_' in open(pc, encoding='utf-8').read())
t, ag = novo('lixo', ['isto não é json', '{"ferramenta": "apagar_tudo", "argumentos": {}}', '{"ferramenta": "explorar", "argumentos": "texto"}', '[1,2]', passo('concluir')])
r = ag.rodar()
conf('modelo fora do formato 4 vezes: travada e pede ajuda', r.get('status') == 'travada' and '4 respostas' in r.get('motivo', ''))
def quebra(msgs, **kw):
    raise RuntimeError('ollama fora')
t = A.Tarefa.nova('sem modelo', 'sem')
ag = A.Agente(t, modelo='x', chamar=quebra)
r = ag.rodar()
conf('modelo fora do ar: não derruba, vira pedido de ajuda', r.get('status') == 'travada')

# ---------------------------------------------------------------- 6. contexto longo é comprimido
rot = [passo('explorar', acao='listar', caminho='.' if i % 2 else 'arquivos') if False else passo('memoria', acao='anotar', texto='fato número %d' % i) for i in range(25)] + [passo('pedir_ajuda', motivo='fim do teste', ponto_exato='x')]
t, ag = novo('contexto longo', rot, max_passos=60)
ag.rodar()
conf('contexto: janela curta, resumo guardado, histórico inteiro no log', len(t.est['janela']) <= 10 and bool(t.est['resumo_antigo']) and sum(1 for _ in open(t.log_arq, encoding='utf-8') if '"ferramenta": "memoria"' in _) >= 25)
msgs = ag._mensagens()
conf('contexto: mensagem tem objetivo, fatos e resumo; tamanho limitado', 'TAREFA:' in msgs[1]['content'] and 'RESUMO DOS PASSOS ANTIGOS' in msgs[1]['content'] and sum(len(m['content']) for m in msgs) < 16000)

# ---------------------------------------------------------------- 7. retomada depois de queda
roteiro = [passo('escrever', caminho='respiracoes.py', conteudo=CODIGO), passo('escrever', caminho='teste_respiracoes.py', conteudo=TESTE),
           passo('executar', arquivo='teste_respiracoes.py'), passo('concluir', resumo='retomada ok')]
t, ag = novo('retomada', roteiro)
for _ in range(2):
    ag.passo()
    t.salvar()
tid = t.est['id']
t2 = A.Tarefa.abrir(tid)                      # "o programa caiu": reabre do disco
ag2 = A.Agente(t2, modelo='roteiro', chamar=Roteiro(roteiro[2:]))
r = ag2.rodar()
conf('retomada: continua do passo 3 e conclui', r.get('status') == 'concluida' and t2.est['escritos'] == ['respiracoes.py', 'teste_respiracoes.py'] and t2.est['passo'] == 4)

# ---------------------------------------------------------------- 8. limites
t, ag = novo('limite', [passo('memoria', acao='anotar', texto='x %d' % i) for i in range(10)], max_passos=3)
r = ag.rodar()
conf('limite de passos: para e pede ajuda', t.est['status'] == 'limite' and r.get('status') == 'travada')
t, ag = novo('tempo', [passo('memoria', acao='anotar', texto='y')] * 3, tempo_max_s=-1)
ag.rodar()
conf('limite de tempo: para', t.est['status'] == 'limite')
c = G.pedido_proibido('apaga a pasta da Mega e protege a peça autocorrecao_v1')
conf('regras do doug: pedido proibido é recusado antes de começar', bool(c))
print('PROBLEMAS: %d' % ruim)
print('FIM')
sys.exit(1 if ruim else 0)
