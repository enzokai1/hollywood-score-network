# Hollywood Score Network

Quem conecta os bastidores da música de Hollywood? Este projeto em Python analisa as parcerias entre produtores e compositores de 1964 a 1976. Cada vértice representa um profissional e cada aresta liga duas pessoas que trabalharam juntas.

Na base analisada, **102 profissionais formam 192 parcerias distintas**. O profissional de ID 63 lidera o ranking de grau, com 19 parceiros diretos.

![Rede de parcerias entre produtores e compositores de Hollywood](grafo_profissionais.png)

## Três perguntas sobre a rede

| Pergunta | Como o código responde |
| --- | --- |
| Quem tem mais parceiros diretos? | O grau conta os parceiros distintos de cada profissional. |
| Quem está a poucos passos dos demais? | Uma busca em largura calcula as distâncias mínimas. A centralidade de proximidade considera também a fração da rede que cada pessoa alcança. |
| Quem faz a ponte entre profissionais? | O algoritmo de Brandes calcula a centralidade de intermediação a partir dos caminhos mínimos que passam por cada pessoa. |

## Executar a análise

Na pasta do projeto, instale as dependências e gere os rankings em ordem decrescente.

```bash
python -m pip install rdata networkx matplotlib
python algoritmo.py --decrescente
```

Para consultar o grau de um profissional pelo ID, use `python algoritmo.py --buscar 1`. Para gerar a figura da rede a partir da base incluída, use `python algoritmo.py --plotar`.

[Relatório completo (PDF)](enzo_kai_relatorio.pdf) · [Apresentação de cinco minutos (PDF)](Apresentacao/enzo_kai_pitch_5min.pdf)
