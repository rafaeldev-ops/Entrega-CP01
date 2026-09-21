"""
Exercicio 5 - Transacao com rollback
FIAP - Coding for Security

Transferencia entre contas: debita de uma, credita em outra. Se qualquer etapa
falhar, a transacao inteira e desfeita e nenhum saldo muda.

ARMADILHA CENTRAL DESTE EXERCICIO:
    UPDATE contas SET saldo = saldo + 100 WHERE id = 99
NAO levanta excecao quando a conta 99 nao existe -- ele simplesmente afeta
0 linhas e segue em frente. Um try/except ingenuo nunca dispara, o commit
acontece, e o dinheiro sai da origem e desaparece. Por isso o codigo abaixo
checa cur.rowcount explicitamente e levanta a excecao ele mesmo.
"""

from db import conectar_mysql

CONTAS = [(1, "Alice", 1000), (2, "Bob", 500)]

DDL = """
CREATE TABLE contas (
    id      INT PRIMARY KEY,
    titular VARCHAR(50)    NOT NULL,
    saldo   DECIMAL(10, 2) NOT NULL
) ENGINE=InnoDB
"""


def preparar(cur, conn):
    # ENGINE=InnoDB e obrigatorio: MyISAM ignora rollback silenciosamente.
    cur.execute("DROP TABLE IF EXISTS contas")
    cur.execute(DDL)
    cur.executemany(
        "INSERT INTO contas (id, titular, saldo) VALUES (%s, %s, %s)", CONTAS
    )
    conn.commit()
    print("Tabela 'contas' criada (InnoDB) com os saldos iniciais.")
    mostrar_saldos(cur, "Saldos iniciais")


def saldo_de(cur, conta_id):
    """Le o saldo direto do banco -- nunca de uma variavel em memoria."""
    cur.execute("SELECT saldo FROM contas WHERE id = %s", (conta_id,))
    linha = cur.fetchone()
    return float(linha[0]) if linha else None


def mostrar_saldos(cur, titulo):
    cur.execute("SELECT titular, saldo FROM contas ORDER BY id")
    saldos = ", ".join(f"{t}={float(s):.0f}" for t, s in cur.fetchall())
    print(f"  {titulo}: {saldos}")


def transferir(conn, cur, origem, destino, valor):
    """Retorna True se comitou, False se fez rollback."""
    try:
        # 1) Debita da origem. Checa se a conta existe E se tem saldo.
        cur.execute(
            "UPDATE contas SET saldo = saldo - %s WHERE id = %s AND saldo >= %s",
            (valor, origem, valor),
        )
        if cur.rowcount == 0:
            raise ValueError(
                f"conta origem {origem} inexistente ou sem saldo suficiente"
            )

        # 2) Credita no destino. AQUI ESTA A ARMADILHA: sem esta checagem de
        #    rowcount, uma conta destino inexistente passaria despercebida.
        cur.execute(
            "UPDATE contas SET saldo = saldo + %s WHERE id = %s", (valor, destino)
        )
        if cur.rowcount == 0:
            raise ValueError(f"conta destino {destino} inexistente")

        conn.commit()
        return True

    except Exception as e:
        # Qualquer falha -- conta inexistente, saldo insuficiente ou erro do
        # driver -- desfaz a transacao inteira, nunca parcialmente.
        conn.rollback()
        print(f"  Motivo da falha: {e}")
        return False


def main():
    conn = conectar_mysql()
    # mysql-connector ja vem com autocommit=False, mas deixamos explicito:
    # sem isso cada UPDATE se auto-comitaria e o rollback nao teria efeito.
    conn.autocommit = False
    cur = conn.cursor()

    preparar(cur, conn)

    # --- Transferencia 1: deve funcionar ---
    print("\n=== Transferencia 1: 200 de Alice (1) para Bob (2) ===")
    if transferir(conn, cur, origem=1, destino=2, valor=200):
        alice, bob = saldo_de(cur, 1), saldo_de(cur, 2)
        print(f"Transferencia 1 OK. Alice={alice:.0f}, Bob={bob:.0f}")

    # --- Transferencia 2: conta destino nao existe, deve dar rollback ---
    print("\n=== Transferencia 2: 100 de Alice (1) para a conta 99 ===")
    alice_antes = saldo_de(cur, 1)
    if not transferir(conn, cur, origem=1, destino=99, valor=100):
        alice_depois = saldo_de(cur, 1)   # relido do banco APOS o rollback
        print(f"Transferencia 2 FALHOU (conta destino inexistente). "
              f"Rollback. Alice={alice_depois:.0f}")

        # Prova objetiva de que o rollback funcionou.
        if alice_antes == alice_depois:
            print(f"  [PROVA] Saldo da Alice inalterado: "
                  f"{alice_antes:.0f} antes == {alice_depois:.0f} depois.")
        else:
            print(f"  [FALHA] O saldo mudou de {alice_antes:.0f} para "
                  f"{alice_depois:.0f} -- o rollback NAO funcionou!")

    print()
    mostrar_saldos(cur, "Saldos finais")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
