"""
Exercicio 7 - Classificador de trafego (normal x malicioso)
FIAP - Coding for Security

Treina um RandomForestClassifier para distinguir trafego normal de malicioso
a partir de tres features: [bytes, porta, duracao].
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

# Features: [bytes, porta, duracao]
X = np.array([
    [500, 80, 0.1], [1200, 80, 0.5], [64, 22, 0.02], [64000, 4444, 10.0],
    [45000, 8080, 15.0], [60000, 31337, 20.0], [800, 443, 0.3],
    [300, 53, 0.05], [55000, 9999, 18.0], [200, 25, 0.2],
])
y = np.array([0, 0, 0, 1, 1, 1, 0, 0, 1, 0])  # 0 = normal, 1 = malicioso

CASO_NOVO = [[58000, 4444, 16.0]]


def main():
    # random_state fixo nos DOIS pontos (split e modelo): sem isso o resultado
    # muda a cada execucao e o trabalho deixa de ser reproduzivel.
    X_treino, X_teste, y_treino, y_teste = train_test_split(
        X, y, test_size=0.3, random_state=42
    )

    modelo = RandomForestClassifier(random_state=42)
    modelo.fit(X_treino, y_treino)

    acuracia = modelo.score(X_teste, y_teste)
    print(f"Amostras: {len(X)} total -> {len(X_treino)} treino, {len(X_teste)} teste")
    print(f"Acuracia no teste: {acuracia:.2f}")

    predicao = modelo.predict(CASO_NOVO)[0]
    rotulo = "Malicioso (1)" if predicao == 1 else "Normal (0)"
    print(f"Caso novo {CASO_NOVO[0]} -> {rotulo}")

    # Importancia das features: mostra em que o modelo se apoiou para decidir.
    nomes = ["bytes", "porta", "duracao"]
    print("\nImportancia das features:")
    for nome, peso in zip(nomes, modelo.feature_importances_):
        print(f"  {nome:10s} {peso:.3f}")

    # NOTA HONESTA: 10 amostras, das quais apenas 3 vao para teste. Uma acuracia
    # de 1.00 aqui significa "acertou 3 de 3", o que nao prova generalizacao.
    # Em producao isso exigiria milhares de fluxos reais e validacao cruzada.


if __name__ == "__main__":
    main()
