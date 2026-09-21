"""
Exercicio 2 - CRUD com PyMongo na colecao 'vulnerabilidades'
FIAP - Coding for Security

As quatro operacoes: insert, find, update e delete.
"""

from db import conectar_mongo

VULNS = [
    {"cve_id": "CVE-2024-001", "tipo": "SQL Injection", "severidade": "Alta", "corrigida": False},
    {"cve_id": "CVE-2024-002", "tipo": "XSS", "severidade": "Media", "corrigida": True},
    {"cve_id": "CVE-2024-003", "tipo": "Path Traversal", "severidade": "Critica", "corrigida": False},
]


def main():
    db = conectar_mongo()
    col = db["vulnerabilidades"]

    # drop deixa o script idempotente -- sem isso cada execucao duplicaria tudo.
    col.drop()

    # --- CREATE ---
    resultado = col.insert_many(VULNS)
    print(f"{len(resultado.inserted_ids)} vulnerabilidades inseridas.\n")

    # --- READ ---
    print("-- Buscar severidade='Alta' --")
    for doc in col.find({"severidade": "Alta"}):
        print(f"{doc['cve_id']}: {doc['tipo']}")
    print()

    # --- UPDATE ---
    print("-- Marcar CVE-2024-001 como corrigida --")
    upd = col.update_one(
        {"cve_id": "CVE-2024-001"},
        {"$set": {"corrigida": True}},   # $set altera so o campo indicado
    )
    print(f"{upd.modified_count} documento modificado\n")

    # --- Contagem de vulnerabilidades ainda abertas ---
    abertas = col.count_documents({"corrigida": False})
    print(f"Vulnerabilidades abertas (corrigida=False): {abertas}")
    for doc in col.find({"corrigida": False}):
        print(f"  {doc['cve_id']}: {doc['tipo']} ({doc['severidade']})")
    print()

    # --- DELETE ---
    print("-- Deletar CVE-2024-002 --")
    dele = col.delete_one({"cve_id": "CVE-2024-002"})
    print(f"{dele.deleted_count} documento removido\n")

    print(f"-- Estado final ({col.count_documents({})} documentos) --")
    for doc in col.find().sort("cve_id"):
        estado = "corrigida" if doc["corrigida"] else "ABERTA"
        print(f"{doc['cve_id']} | {doc['tipo']:15s} | {doc['severidade']:8s} | {estado}")


if __name__ == "__main__":
    main()
