"""
Exercicio 10 (Desafio) - Mini-pipeline SIEM: log -> MongoDB -> ML
FIAP - Coding for Security

Integra os temas anteriores em um fluxo unico:
  1. le e normaliza o auth.log
  2. insere os eventos no MongoDB
  3. conta as falhas por IP via aggregation pipeline
  4. monta o dataset [qtd_fails] com rotulo suspeito (>= 5 falhas)
  5. treina um classificador e preve o rotulo de um IP novo

NOTA SOBRE O auth.log: o enunciado manda usar o arquivo da GS do 1o semestre,
mas o formato descrito no enunciado (TIMESTAMP TIPO usuario=NOME ip=IP) nao e
o formato do arquivo real da GS, que e syslog/sshd. As contagens tambem
divergem. Por isso o parser aceita OS DOIS formatos e detecta qual e cada
linha -- assim o mesmo codigo roda com o auth.log deste diretorio (montado
para bater com o enunciado) e com o logs/auth.log original da GS.

Passe o caminho como argumento para usar outro arquivo:
    python ex10_siem.py caminho/para/auth.log
"""

import re
import sys
from datetime import datetime
from pathlib import Path

from sklearn.tree import DecisionTreeClassifier

from db import conectar_mongo

ARQUIVO = Path(__file__).parent / "auth.log"
LIMITE_SUSPEITO = 5        # >= 5 falhas -> IP suspeito
IP_NOVO_FALHAS = 8
ANO_PADRAO = 2025          # o formato syslog nao traz o ano

# Formato A (enunciado): 2025-02-20 08:15:01 FAIL usuario=admin ip=185.220.101.1
PADRAO_SIMPLES = re.compile(
    r"^(?P<data>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+"
    r"(?P<tipo>\w+)\s+"
    r"usuario=(?P<usuario>\S+)\s+"
    r"ip=(?P<ip>\S+)\s*$"
)

# Formato B (GS, syslog/sshd):
#   Jun  1 02:10:01 server sshd[1234]: Failed password for root from 185.220.101.1 port 54321 ssh2
#   Jun  1 02:11:00 server sshd[1236]: Accepted password for deploy from 192.168.1.10 port 22 ssh2
# O "invalid user" antes do nome e opcional.
PADRAO_SSHD = re.compile(
    r"^(?P<data>\w{3}\s+\d{1,2} \d{2}:\d{2}:\d{2})\s+"
    r"\S+\s+sshd\[\d+\]:\s+"
    r"(?P<resultado>Failed|Accepted)\s+\S+\s+for\s+"
    r"(?:invalid user\s+)?(?P<usuario>\S+)\s+"
    r"from\s+(?P<ip>\d{1,3}(?:\.\d{1,3}){3})\s+port\s+\d+"
)


def _parse_simples(m):
    d = m.groupdict()
    return {
        "timestamp": datetime.strptime(d["data"], "%Y-%m-%d %H:%M:%S"),
        "tipo": d["tipo"].upper(),
        "usuario": d["usuario"],
        "ip": d["ip"],
        "formato": "enunciado",
    }


def _parse_sshd(m):
    d = m.groupdict()
    # syslog nao tem ano; assume ANO_PADRAO so para montar o datetime.
    ts = datetime.strptime(f"{ANO_PADRAO} {d['data']}", "%Y %b %d %H:%M:%S")
    return {
        "timestamp": ts,
        # Normaliza o vocabulario do sshd para o do enunciado.
        "tipo": "FAIL" if d["resultado"] == "Failed" else "OK",
        "usuario": d["usuario"],
        "ip": d["ip"],
        "formato": "syslog/sshd",
    }


FORMATOS = ((PADRAO_SIMPLES, _parse_simples), (PADRAO_SSHD, _parse_sshd))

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
    """Normaliza cada linha do log em um documento, aceitando os dois formatos.

    Linha que nao casa com nenhum padrao vira aviso e e ignorada -- o pipeline
    nao pode quebrar por causa de uma linha fora do padrao (ex.: entradas de
    sudo no log da GS, que nao tem IP).
    """
    documentos = []
    ignoradas = 0
    # newline='' nao e preciso: o modo texto do Python ja normaliza CRLF, que e
    # justamente o final de linha do arquivo original da GS.
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, start=1):
            if not linha.strip():
                continue
            for padrao, parser in FORMATOS:
                m = padrao.match(linha.strip())
                if m:
                    documentos.append(parser(m))
                    break
            else:
                ignoradas += 1
                print(f"  [aviso] linha {n} ignorada (sem IP ou fora do "
                      f"padrao): {linha.strip()[:70]!r}")
    if documentos:
        formato = documentos[0]["formato"]
        print(f"  Formato detectado: {formato}")
    if ignoradas:
        print(f"  {ignoradas} linha(s) ignorada(s).")
    return documentos


def main():
    # Aceita um caminho alternativo na linha de comando, para rodar tambem
    # contra o logs/auth.log original da GS.
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else ARQUIVO
    if not caminho.exists():
        print(f"[ERRO] Arquivo nao encontrado: {caminho}")
        sys.exit(1)

    # --- 1. Ler e normalizar ---
    print(f"=== 1. Lendo {caminho.name} ===")
    eventos = ler_log(caminho)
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
