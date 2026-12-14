# ASTRAL: Datas de Concursos
nome: astral_datas_concursos_767df6
linguagem: python
arquivo: astral_datas_concursos_767df6.py
pasta_alvo: E:\PROJETOS\ASTRAL
programa: ASTRAL
prioridade_foco: 9 (ordem do foco do doug de 28/11)
origem: continuação: ESTADO.md de ASTRAL
criado_por: BIM, gerente do desenvolvimento, 07/12/2026 07:26

Pedido do doug (palavras dele): "No ASTRAL, continuar o desenvolvimento: Faltam as datas dos concursos 2933–2955. (fonte: ESTADO.md de ASTRAL)"

Receber um intervalo de números de concurso (2933 a 2955). Devolver um dicionário mapeando cada número de concurso para sua respectiva data. Se a data não estiver disponível, deve retornar 'Data Indisponível'.

## Pronto quando
- Deve processar o intervalo de 2933 a 2955.
- Deve retornar um dicionário com todos os concursos no intervalo.
- Deve lidar com a ausência de dados para alguns concursos.

## Teste
- obter_datas(2933, 2955) deve conter a chave 2933 com uma data válida.
- obter_datas(2933, 2955) deve conter a chave 2955 com uma data válida.
- obter_datas(2933, 2955) deve conter a chave X com 'Data Indisponível' se o dado faltar.

## Interface
- astral_datas_concursos.py: obter_datas(inicio, fim) -> dict[int, str]
