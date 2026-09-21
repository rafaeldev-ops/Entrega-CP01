"""
Exercicio 6 - Indice e desempenho no MongoDB
FIAP - Coding for Security

Gera 1000 eventos, cria um indice em 'ip' e mostra o efeito na consulta.
"""

from db import conectar_mongo

IPS = ["185.220.101.1", "91.240.118.172", "45.33.32.156", "192.168.1.10"]
TOTAL = 1000
IP_CONSULTA = "185.220.101.1"


def plano_usado(col, filtro):
    """Extrai do explain() qual estrategia o MongoDB escolheu."""
    plano = col.find(filtro).explain()["queryPlanner"]["winningPlan"]
    # O plano vem aninhado; desce ate encontrar o estagio folha.
    while "inputStage" in plano:
        plano = plano["inputStage"]
    return plano["stage"]   # COLLSCAN = varre tudo | IXSCAN = usa indice


def main():
    db = conectar_mongo()
    col = db["eventos_massa"]
    col.drop()

    # Gera os eventos ciclando a lista de IPs: 1000 / 4 = 250 por IP.
    eventos = []
    for i in range(TOTAL):
        eventos.append({
            "evento_id": i,
            "tipo": "FAIL" if i % 3 == 0 else "OK",
            "ip": IPS[i % len(IPS)],
        })
    col.insert_many(eventos)
    print(f"{col.count_documents({})} eventos inseridos.")

    filtro = {"ip": IP_CONSULTA}

    # Antes do indice: o MongoDB nao tem atalho, varre a colecao inteira.
    antes = plano_usado(col, filtro)

    col.create_index("ip")
    print("Indice criado em 'ip'.")

    depois = plano_usado(col, filtro)

    qtd = col.count_documents(filtro)
    print(f"Eventos do IP {IP_CONSULTA}: {qtd}")

    print(f"\n-- Prova objetiva via explain() --")
    print(f"  Plano SEM indice: {antes}   (varredura completa)")
    print(f"  Plano COM indice: {depois}     (busca indexada)")

    # Comentario: sem indice a busca e O(n) -- o MongoDB le os 1000 documentos e
    # testa o campo 'ip' em cada um. Com indice B-tree o custo cai para ~O(log n),
    # porque ele navega direto ate a faixa de chaves certa sem tocar no resto.


if __name__ == "__main__":
    main()
