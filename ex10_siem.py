"""
Exercicio 10 (Desafio) - Mini-pipeline SIEM: log -> MongoDB -> ML
FIAP - Coding for Security

Integra os temas anteriores em um fluxo unico:
  1. le e normaliza o auth.log
  2. insere os eventos no MongoDB
  3. conta as falhas por IP via aggregation pipeline
  4. monta o dataset [qtd_fails] com rotulo suspeito (>= 5 falhas)
  5. treina um classificador e preve o rotulo de um IP novo

NOTA SOBRE O auth.log: o arquivo original da GS do 1o semestre nao estava
disponivel nesta maquina. O auth.log deste diretorio foi reconstruido para
bater exatamente com as contagens declaradas no enunciado (23 linhas;
185.220.101.1 = 10 FAILs, 91.240.118.172 = 5, 45.33.32.156 = 3). Para usar o
arquivo original basta substitui-lo -- o parser aceita o mesmo formato.
"""

import re
from datetime import datetime
from pathlib import Path

from sklearn.tree import DecisionTreeClassifier

from db import conectar_mongo

ARQUIVO = Path(__file__).parent / "auth.log"
LIMITE_SUSPEITO = 5        # >= 5 falhas -> IP suspeito
IP_NOVO_FALHAS = 8

# TIMESTAMP TIPO usuario=NOME ip=IP
PADRAO = re.compile(
    r"^(?P<data>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+"
    r"(?P<tipo>\w+)\s+"
    r"usuario=(?P<usuario>\S+)\s+"
    r"ip=(?P<ip>\S+)\s*$"
)

# Conta FAILs por IP, mas mantem na saida tambem os IPs que so tiveram OK
# (contagem 0) -- eles sao exemplos negativos validos para o treino.
PIPELINE_FALHAS = [
    {"$group": {
        "_id": "$ip",
        "fails": {"$sum": {"$cond": [{"$eq": ["$tipo", "FAIL"]}, 1, 0]}},
        "total": {"$sum": 1},
    }},
    {"$sort": {"fails": -1, "_id": 1}},
]


def ler_log(caminho):
    """Normaliza cada linha do log em um documento. Linha invalida vira aviso."""
    documentos = []
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, start=1):
            if not linha.strip():
                continue
            m = PADRAO.match(linha)
            if not m:
                print(f"  [aviso] linha {n} ignorada (formato inesperado): "
                      f"{linha.strip()!r}")
                continue
            d = m.groupdict()
            documentos.append({
                "timestamp": datetime.strptime(d["data"], "%Y-%m-%d %H:%M:%S"),
                "tipo": d["tipo"],
                "usuario": d["usuario"],
                "ip": d["ip"],
            })
    return documentos


def main():
    # --- 1. Ler e normalizar ---
    print("=== 1. Lendo auth.log ===")
    eventos = ler_log(ARQUIVO)
    print(f"{len(eventos)} linhas normalizadas.\n")

    # --- 2. Inserir no MongoDB ---
    print("=== 2. Inserindo no MongoDB ===")
    db = conectar_mongo()
    col = db["auth_eventos"]
    col.drop()
    col.insert_many(eventos)
    print(f"Eventos inseridos no MongoDB: {col.count_documents({})}\n")

    # --- 3. Agregacao: falhas por IP ---
    print("=== 3. Falhas por IP (aggregation pipeline) ===")
    agregado = list(col.aggregate(PIPELINE_FALHAS))
    for doc in agregado:
        suspeito = 1 if doc["fails"] >= LIMITE_SUSPEITO else 0
        print(f"{doc['_id']:16s} -> {doc['fails']:2d} FAILs  (suspeito={suspeito})")
    print()

    # --- 4. Montar o dataset ---
    print("=== 4. Dataset ===")
    X = [[doc["fails"]] for doc in agregado]
    y = [1 if doc["fails"] >= LIMITE_SUSPEITO else 0 for doc in agregado]
    print(f"Dataset de treino: {X}")
    print(f"Rotulos:           {y}\n")

    # --- 5. Treinar e prever ---
    print("=== 5. Classificacao ===")
    modelo = DecisionTreeClassifier(random_state=42)
    modelo.fit(X, y)

    predicao = modelo.predict([[IP_NOVO_FALHAS]])[0]
    rotulo = "Suspeito (1)" if predicao == 1 else "Normal (0)"
    print(f"Previsao para IP com {IP_NOVO_FALHAS} falhas -> {rotulo}")

    # LEITURA HONESTA DO RESULTADO:
    # Com poucos IPs o modelo esta apenas reaprendendo, a partir dos exemplos, a
    # regra de limiar que nos mesmos definimos (>= 5 falhas). O valor aqui e
    # didatico: mostra o fluxo completo log -> banco -> feature -> modelo. Um
    # detector real usaria janela de tempo, usuarios distintos tentados,
    # reputacao do IP e geolocalizacao -- nao uma contagem isolada, que um
    # atacante evade so distribuindo as tentativas entre varios enderecos.


if __name__ == "__main__":
    main()
