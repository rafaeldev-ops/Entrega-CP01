"""
Exercicio 9 - Metricas honestas em dataset desbalanceado
FIAP - Coding for Security

Mostra por que reportar apenas acuracia em deteccao de ataques e enganoso.
"""

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

y_true = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1]   # 8 normais, 2 ataques
y_pred = [0, 0, 0, 0, 0, 0, 0, 0, 0, 1]   # o modelo perdeu 1 ataque


def main():
    matriz = confusion_matrix(y_true, y_pred)
    tn, fp, fn, tp = matriz.ravel()

    acuracia = accuracy_score(y_true, y_pred)
    precisao = precision_score(y_true, y_pred)
    recall = recall_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred)

    print(f"Matriz: [[{tn},{fp}],[{fn},{tp}]]")
    print(f"Acuracia: {acuracia:.2f} | Precisao: {precisao:.2f} | "
          f"Recall: {recall:.2f} | F1: {f1:.2f}")

    print("\nLeitura da matriz de confusao:")
    print(f"  Verdadeiro Negativo (normal, acertou)  = {tn}")
    print(f"  Falso Positivo      (alarme falso)     = {fp}")
    print(f"  Falso Negativo      (ATAQUE PERDIDO)   = {fn}  <-- o que importa")
    print(f"  Verdadeiro Positivo (ataque detectado) = {tp}")

    # Baseline burro: um modelo que preve "tudo normal" sempre.
    baseline = accuracy_score(y_true, [0] * len(y_true))
    print(f"\nBaseline 'prever tudo normal': acuracia = {baseline:.2f}")
    print(f"Modelo avaliado:                acuracia = {acuracia:.2f}")
    print(f"Ganho real sobre o baseline: apenas {acuracia - baseline:.2f}")

    # POR QUE A ACURACIA SOZINHA ENGANA AQUI:
    # A base tem 80% de trafego normal. Um modelo que simplesmente nunca dispara
    # alarme ja acerta 0.80 sem detectar ataque nenhum. Os 0.90 do modelo parecem
    # bons, mas o RECALL de 0.50 revela o que a acuracia esconde: METADE dos
    # ataques passou direto. Em seguranca o falso negativo e o erro caro -- um
    # alarme falso custa tempo do analista, um ataque perdido custa o incidente.
    # Por isso se reporta recall e F1, nunca acuracia isolada.


if __name__ == "__main__":
    main()
