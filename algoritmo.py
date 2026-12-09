import argparse
from collections import deque
from fractions import Fraction
from pathlib import Path
from time import perf_counter

import rdata


def carregar_grafo(arquivo):
    rede = rdata.read_rda(arquivo)["movies.net"]
    # Os IDs no arquivo R começam em 1. Incluímos até quem não tem parceiros.
    grafo = {pessoa: set() for pessoa in range(1, len(rede["val"]) + 1)}

    for parceria in rede["mel"]:
        origem = int(parceria["outl"][0])
        destino = int(parceria["inl"][0])
        grafo[origem].add(destino)
        grafo[destino].add(origem)

    return grafo


def ordenar_ranking(ranking, decrescente):
    # Em caso de empate, exiba primeiro o menor ID nas duas ordens.
    return sorted(ranking, key=lambda item: (-item[1] if decrescente else item[1], item[0]))


def ranking_de_grau(grafo, decrescente=False):
    ranking = []
    for pessoa, parceiros in grafo.items():
        grau = len(parceiros)
        ranking.append((pessoa, grau))

    return ordenar_ranking(ranking, decrescente)


def distancias_por_bfs(grafo, origem):
    distancias = {origem: 0}
    fila = deque([origem])
    while fila:
        pessoa = fila.popleft()
        for parceiro in grafo[pessoa]:
            if parceiro not in distancias:
                distancias[parceiro] = distancias[pessoa] + 1
                fila.append(parceiro)
    return distancias


def ranking_de_closeness(grafo, decrescente=False):
    ranking = []
    for pessoa in grafo:
        distancias = distancias_por_bfs(grafo, pessoa)
        alcancaveis = len(distancias) - 1
        closeness = 0.0
        if alcancaveis:
            # Correção de Wasserman–Faust para redes desconectadas.
            proximidade = alcancaveis / sum(distancias.values())
            closeness = proximidade * (alcancaveis / (len(grafo) - 1))
        ranking.append((pessoa, closeness))
    return ordenar_ranking(ranking, decrescente)


def ranking_de_betweenness(grafo, decrescente=False):
    # Brandes: cada parceria representa um passo, como na closeness.
    pontuacao = dict.fromkeys(grafo, Fraction(0))
    for origem in grafo:
        distancias = distancias_por_bfs(grafo, origem)
        ordem = sorted(distancias, key=distancias.get)
        predecessores = {pessoa: [] for pessoa in ordem}
        caminhos = dict.fromkeys(ordem, 0)
        caminhos[origem] = 1

        # Conte os caminhos mínimos da origem, da camada mais próxima à mais distante.
        for pessoa in ordem:
            for parceiro in grafo[pessoa]:
                if distancias[parceiro] == distancias[pessoa] + 1:
                    predecessores[parceiro].append(pessoa)
                    caminhos[parceiro] += caminhos[pessoa]

        # De volta à origem, divida o crédito proporcionalmente ao número de caminhos.
        credito = dict.fromkeys(ordem, Fraction(0))
        for pessoa in reversed(ordem):
            for anterior in predecessores[pessoa]:
                fracao = Fraction(caminhos[anterior], caminhos[pessoa])
                credito[anterior] += fracao * (1 + credito[pessoa])
            if pessoa != origem:
                pontuacao[pessoa] += credito[pessoa]

    # Na rede não direcionada, cada par foi contado nas duas direções.
    ranking = [(pessoa, valor / 2) for pessoa, valor in pontuacao.items()]
    return ordenar_ranking(ranking, decrescente)


def medir_ranking(funcao, grafo, decrescente):
    inicio = perf_counter()
    ranking = funcao(grafo, decrescente=decrescente)
    tempo_ms = (perf_counter() - inicio) * 1000
    return ranking, tempo_ms


def plotar_grafo(grafo, destino):
    import networkx as nx
    from matplotlib.figure import Figure

    # Cada chave vira um vértice, mesmo quando o conjunto de parceiros está vazio.
    rede = nx.from_dict_of_lists(grafo)
    isolados = sorted(nx.isolates(rede))
    conectados = rede.subgraph(set(rede) - set(isolados))
    layout = nx.spring_layout(conectados, seed=17, iterations=250)
    # Encaixe os IDs em pontos próximos do layout para os círculos não se sobreporem.
    pontos_livres = {(coluna * 0.055, linha * 0.075)
                     for coluna in range(-19, 20) for linha in range(-14, 15)}
    posicoes = {}
    for pessoa, (x, y) in layout.items():
        ponto = min(pontos_livres, key=lambda p: (p[0] - x)**2 + (p[1] - y)**2)
        posicoes[pessoa] = ponto
        pontos_livres.remove(ponto)
    for indice, pessoa in enumerate(isolados):
        posicoes[pessoa] = (0.94, 0.95 - 0.10 * indice)

    figura = Figure(figsize=(14, 11), facecolor="white")
    eixo = figura.add_axes([0.035, 0.035, 0.93, 0.84])
    figura.text(0.045, 0.95, "Parcerias na música de Hollywood", fontsize=24, weight="bold")
    figura.text(0.045, 0.91, f"1964–1976   |   {len(rede)} profissionais   |   "
                f"{rede.number_of_edges()} parcerias", fontsize=13, color="#475569")
    nx.draw_networkx_edges(rede, posicoes, ax=eixo, edge_color="#94a3b8", width=0.95, alpha=0.68)

    # Na base movies.RData, os IDs de 1 a 62 são produtores e os demais são compositores.
    produtores = [pessoa for pessoa in rede if pessoa <= 62]
    compositores = [pessoa for pessoa in rede if pessoa > 62]
    for grupo, cor, papel in [(produtores, "#176785", "Produtores"),
                              (compositores, "#983f25", "Compositores")]:
        nx.draw_networkx_nodes(rede, posicoes, nodelist=grupo, node_color=cor,
                               node_size=260, edgecolors="white", linewidths=0.8,
                               label=papel, ax=eixo)
    nx.draw_networkx_labels(rede, posicoes, font_size=7, font_color="white", ax=eixo)
    eixo.legend(loc="upper right", bbox_to_anchor=(1, 1.09), ncol=2, frameon=False,
                markerscale=0.7)
    eixo.margins(0.035)
    eixo.set_axis_off()
    figura.savefig(destino, dpi=200)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--decrescente", action="store_true", help="Mostrar os maiores valores primeiro em cada ranking.")
    acao = parser.add_mutually_exclusive_group()
    acao.add_argument("--buscar", type=int, metavar="ID", help="Consultar um profissional pelo ID.")
    acao.add_argument("--plotar", action="store_true", help="Gerar a figura grafo_profissionais.png.")
    opcoes = parser.parse_args()
    arquivo = Path(__file__).with_name("movies.RData")
    grafo = carregar_grafo(arquivo)
    if opcoes.plotar:
        destino = arquivo.with_name("grafo_profissionais.png")
        plotar_grafo(grafo, destino)
        print(f"Figura salva em {destino}")
        raise SystemExit(0)
    if opcoes.buscar is not None:
        pessoa = opcoes.buscar
        if pessoa in grafo:
            print(f"Profissional {pessoa} encontrado. Grau: {len(grafo[pessoa])}.")
        else:
            print(f"Profissional {pessoa} não encontrado.")
        raise SystemExit(0)

    total_parcerias = sum(len(parceiros) for parceiros in grafo.values()) // 2
    print("Profissionais:", len(grafo))
    print("Parcerias:", total_parcerias)
    print("Parceiros do profissional 1:", sorted(grafo[1]))
    print("Grau do profissional 1:", len(grafo[1]))

    graus, tempo_grau = medir_ranking(ranking_de_grau, grafo, opcoes.decrescente)
    proximidades, tempo_closeness = medir_ranking(ranking_de_closeness, grafo, opcoes.decrescente)
    intermediacoes, tempo_betweenness = medir_ranking(ranking_de_betweenness, grafo, opcoes.decrescente)

    print("\nRanking de grau")
    print(" ID  Grau")
    for pessoa, grau in graus:
        print(f"{pessoa:3}  {grau:4}")

    print("\nRanking de closeness")
    print(" ID  Closeness")
    for pessoa, closeness in proximidades:
        print(f"{pessoa:3}  {closeness:.6f}")

    print("\nRanking de betweenness")
    print(" ID  Betweenness")
    for pessoa, valor in intermediacoes:
        print(f"{pessoa:3}  {float(valor):.6f}")

    print("\nTempo de execução por métrica (cálculo e ordenação)")
    print(f"Grau: {tempo_grau:.3f} ms")
    print(f"Closeness: {tempo_closeness:.3f} ms")
    print(f"Betweenness: {tempo_betweenness:.3f} ms")
