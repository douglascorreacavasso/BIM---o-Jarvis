# Base de conhecimento — Templates Reutilizáveis (.dotx)

> Quando o mesmo documento vai ser gerado várias vezes com campos que mudam
> (proposta comercial, recibo, ficha de cadastro, certificado) — o ganho aqui é
> criar **uma vez** e reusar, não recriar o documento do zero a cada pedido.

## Quando recomendar este formato

- Usuário diz "preciso gerar isso toda semana/mês com dados diferentes",
  "modelo que eu reaproveito", "ficha/proposta padrão da empresa".
- Se for documento único, sem reuso esperado, gere direto em `.docx` normal — não
  force template pra caso de uso único.

## Diferença entre `.docx` e `.dotx`

`.dotx` é um **molde**: quando o usuário abre um `.dotx` no Word, ele
automaticamente cria um novo `.docx` baseado nele (não edita o molde por
acidente). `python-docx` consegue ler/escrever `.dotx` quase da mesma forma que
`.docx` — a diferença é só a extensão e o `content type` interno do arquivo
zip.

```python
from docx import Document

# Criar um template
doc = Document()
doc.add_heading('Proposta Comercial', level=0)
doc.add_paragraph('Cliente: {{NOME_CLIENTE}}')
doc.add_paragraph('Serviço: {{DESCRICAO_SERVICO}}')
doc.add_paragraph('Valor: R$ {{VALOR}}')
doc.add_paragraph('Validade da proposta: {{DIAS_VALIDADE}} dias')

# Salvar como .dotx exige trocar o content-type, não é só renomear a extensão.
# A forma confiável com python-docx é salvar como .docx normal e, se o Word
# precisar reconhecer como template de verdade, orientar o usuário a usar
# "Salvar Como > Modelo do Word (.dotx)" direto no Word após abrir o arquivo.
doc.save('template_proposta.docx')
```

Aviso importante pro usuário: **`python-docx` não tem suporte nativo robusto
pra gravar o content-type exato de `.dotx`** — o caminho mais confiável é gerar
o `.docx` com os campos de marcação (`{{CAMPO}}`) e instruir o usuário a abrir
no Word e usar "Salvar Como → Modelo do Word (.dotx)" uma vez. Depois disso, o
arquivo `.dotx` salvo pelo próprio Word funciona como molde normalmente.

## Substituição de campos (gerar documento final a partir do template)

```python
from docx import Document

def preencher_template(caminho_template, caminho_saida, valores: dict):
    doc = Document(caminho_template)
    for paragrafo in doc.paragraphs:
        for campo, valor in valores.items():
            marcador = f'{{{{{campo}}}}}'
            if marcador in paragrafo.text:
                # substitui run por run preserva formatação existente melhor
                # que substituir paragrafo.text inteiro
                for run in paragrafo.runs:
                    if marcador in run.text:
                        run.text = run.text.replace(marcador, valor)
    # também checar dentro de tabelas, se o template tiver
    for tabela in doc.tables:
        for linha in tabela.rows:
            for celula in linha.cells:
                for campo, valor in valores.items():
                    marcador = f'{{{{{campo}}}}}'
                    if marcador in celula.text:
                        celula.text = celula.text.replace(marcador, valor)
    doc.save(caminho_saida)

preencher_template('template_proposta.docx', 'proposta_cliente_x.docx', {
    'NOME_CLIENTE': 'Empresa XYZ',
    'DESCRICAO_SERVICO': 'Consultoria em automação de processos',
    'VALOR': '5.000,00',
    'DIAS_VALIDADE': '15',
})
```

## Quando usar Mail Merge nativo do Word em vez de script

Se o usuário tem uma planilha com **muitas linhas** (ex. 200 certificados de
participantes de evento) e quer gerar 200 documentos de uma vez, ainda dá pra
fazer com `python-docx` em loop — mas é exatamente o caso de uso clássico da
**Mala Direta nativa do Word** (Correspondências > Iniciar Mala Direta),
ligando o `.docx` modelo a uma planilha Excel. Vale mencionar essa alternativa
quando o volume é alto e o usuário não precisa de lógica condicional complexa
no preenchimento — é mais rápido pro usuário não-técnico do que manter um
script.

## Armadilhas comuns que vale avisar

- Marcador de campo dividido entre dois `run` (ex. `{{NOME` num run e
  `_CLIENTE}}` em outro, por causa de autocorreção do Word) — a substituição
  por regex simples falha silenciosamente. Sempre teste o template gerado antes
  de assumir que a substituição vai funcionar perfeitamente em qualquer
  `.docx` editado manualmente depois.
- Esquecer de checar cabeçalho/rodapé (`doc.sections[0].header` /
  `.footer`) — campos de template ali não são pegos pelo loop de
  `doc.paragraphs` comum, precisam de tratamento separado.
- Confundir "Modelo do Word" (.dotx, estrutura reutilizável) com simplesmente
  "documento que eu vou copiar e colar por cima" (.docx comum reaproveitado
  manualmente) — pergunte o volume de reuso esperado antes de montar um sistema
  de template completo pra um caso só.
