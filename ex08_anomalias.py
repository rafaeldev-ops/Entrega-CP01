"""
Exercicio 8 - Deteccao de anomalias em metricas de acesso
FIAP - Coding for Security

Usa IsolationForest (aprendizado NAO supervisionado) para sinalizar
comportamentos anomalos. Diferente do Ex. 7, aqui nao existem rotulos:
o modelo isola pontos que se afastam do padrao.
"""

import numpy as np
from sklearn.ensemble import IsolationForest

# [requisicoes_min, conexoes_simultaneas]
trafego = np.array([
    [100, 5], [120, 6], [110, 5], [105, 4],
    [50000, 500], [109, 5], [111, 6], [45000, 450],
])


def main():
    # contamination=0.25 -> espera-se que 25% das amostras sejam anomalias.
    # 8 amostras x 0.25 = exatamente 2 anomalias.
    modelo = IsolationForest(contamination=0.25, random_state=42)
    resultado = modelo.fit_predict(trafego)  # -1 = anomalia, 1 = normal

    # Score de anomalia: quanto MAIS NEGATIVO, mais isolada esta a amostra.
    scores = modelo.score_samples(trafego)

    anomalias = []
    for i, (amostra, marca, score) in enumerate(zip(trafego, resultado, scores)):
        valores = f"[{amostra[0]}, {amostra[1]}]"
        if marca == -1:
            print(f"Amostra {i}: {valores} -> ANOMALIA   (score {score:.3f})")
            anomalias.append(i)
        else:
            print(f"Amostra {i}: {valores} -> Normal     (score {score:.3f})")

    print(f"\nTotal de anomalias: {len(anomalias)} de {len(trafego)} amostras")
    print(f"Indices sinalizados: {anomalias}")

    # Leitura de seguranca: 50000 req/min com 500 conexoes simultaneas, contra uma
    # linha de base de ~110 req/min e ~5 conexoes, e o padrao tipico de DDoS ou de
    # um script automatizado. O modelo nao sabe o que e um ataque -- ele so aponta
    # o que destoa; a classificacao final continua sendo do analista.


if __name__ == "__main__":
    main()
