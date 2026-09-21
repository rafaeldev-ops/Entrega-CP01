"""
Exercicio 3 - Agregacao: Top 3 IPs com mais eventos FAIL
FIAP - Coding for Security

A contagem e feita pelo aggregation pipeline do MongoDB, nao por laco Python.
O servidor agrega e devolve so o resultado -- com milhoes de eventos, trazer
tudo para a memoria do cliente para contar seria inviavel.
"""

from db import conectar_mongo

EVENTOS = [
    {"tipo": "FAIL", "ip": "185.220.101.1"}, {"tipo": "FAIL", "ip": "185.220.101.1"},
    {"tipo": "OK", "ip": "192.168.1.10"}, {"tipo": "FAIL", "ip": "91.240.118.172"},
    {"tipo": "FAIL", "ip": "185.220.101.1"}, {"tipo": "FAIL", "ip": "91.240.118.172"},
    {"tipo": "FAIL", "ip": "45.33.32.156"}, {"tipo": "FAIL", "ip": "185.220.101.1"},
]

PIPELINE = [
    {"$match": {"tipo": "FAIL"}},                       # 1. filtra so as falhas
    {"$group": {"_id": "$ip", "total": {"$sum": 1}}},   # 2. agrupa por IP e conta
    {"$sort": {"total": -1}},                           # 3. ordena decrescente
    {"$limit": 3},                                      # 4. pega o top 3
]


def main():
    db = conectar_mongo()
    col = db["eventos"]
    col.drop()

    col.insert_many(EVENTOS)
    print(f"{col.count_documents({})} eventos inseridos "
          f"({col.count_documents({'tipo': 'FAIL'})} do tipo FAIL).\n")

    print("-- Top 3 IPs com mais eventos FAIL --")
    for doc in col.aggregate(PIPELINE):
        print(f"{doc['_id']} -> {doc['total']}")


if __name__ == "__main__":
    main()
