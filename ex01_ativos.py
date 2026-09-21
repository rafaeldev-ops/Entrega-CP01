"""
Exercicio 1 - Modelagem e CRUD SQL na tabela 'ativos'
FIAP - Coding for Security

Demonstra CREATE com ENUM e UNIQUE, INSERT, SELECT filtrado, UPDATE, DELETE
e o tratamento do erro de violacao de chave unica.
"""

from mysql.connector import errorcode, IntegrityError

from db import conectar_mysql

ATIVOS = [
    ("SRV-WEB01", "192.168.1.10", "servidor", "alta", "ativo"),
    ("PC-RH03", "192.168.1.45", "estacao", "baixa", "ativo"),
    ("SW-CORE01", "192.168.1.1", "switch", "media", "inativo"),
]

DDL = """
CREATE TABLE ativos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nome        VARCHAR(50)  NOT NULL,
    ip          VARCHAR(45)  NOT NULL UNIQUE,
    tipo        VARCHAR(30)  NOT NULL,
    criticidade ENUM('baixa','media','alta') NOT NULL,
    status      VARCHAR(20)  NOT NULL
) ENGINE=InnoDB
"""


def criar_tabela(cur):
    # DROP antes do CREATE deixa o script idempotente: roda quantas vezes quiser.
    cur.execute("DROP TABLE IF EXISTS ativos")
    cur.execute(DDL)
    print("Tabela 'ativos' criada (ENUM em criticidade, UNIQUE em ip).")


def inserir(cur, conn):
    sql = ("INSERT INTO ativos (nome, ip, tipo, criticidade, status) "
           "VALUES (%s, %s, %s, %s, %s)")
    cur.executemany(sql, ATIVOS)   # parametrizado, nunca concatenado
    conn.commit()
    print(f"{cur.rowcount} ativos inseridos.\n")


def listar_por_tipo(cur, tipo):
    print(f"-- Listar tipo='{tipo}' --")
    cur.execute(
        "SELECT nome, ip, criticidade, status FROM ativos WHERE tipo = %s",
        (tipo,),
    )
    for nome, ip, crit, status in cur.fetchall():
        print(f"{nome} | {ip} | {crit} | {status}")
    print()


def atualizar_status(cur, conn, nome, novo_status):
    print(f"-- UPDATE status de {nome} para '{novo_status}' --")
    cur.execute(
        "UPDATE ativos SET status = %s WHERE nome = %s",
        (novo_status, nome),
    )
    conn.commit()
    # rowcount informa quantas linhas o UPDATE realmente afetou.
    plural = "s" if cur.rowcount != 1 else ""
    print(f"{cur.rowcount} registro{plural} atualizado{plural}\n")


def inserir_ip_duplicado(cur, conn, ip):
    print(f"-- Tentando inserir IP duplicado ({ip}) --")
    try:
        cur.execute(
            "INSERT INTO ativos (nome, ip, tipo, criticidade, status) "
            "VALUES (%s, %s, %s, %s, %s)",
            ("SRV-CLONE", ip, "servidor", "alta", "ativo"),
        )
        conn.commit()
        print("[!] Insercao passou -- a constraint UNIQUE nao esta ativa.")
    except IntegrityError as e:
        # errno 1062 = ER_DUP_ENTRY: a constraint UNIQUE(ip) barrou o INSERT.
        if e.errno == errorcode.ER_DUP_ENTRY:
            print(f"Erro de UNIQUE tratado: o IP {ip} ja esta cadastrado.")
            print(f"  (MySQL errno={e.errno} - ER_DUP_ENTRY)")
        else:
            raise
        conn.rollback()
    print()


def remover(cur, conn, nome):
    print(f"-- DELETE do ativo {nome} --")
    cur.execute("DELETE FROM ativos WHERE nome = %s", (nome,))
    conn.commit()
    print(f"{cur.rowcount} registro removido.\n")


def main():
    conn = conectar_mysql()
    cur = conn.cursor()

    criar_tabela(cur)
    inserir(cur, conn)

    listar_por_tipo(cur, "servidor")
    atualizar_status(cur, conn, "SW-CORE01", "ativo")
    inserir_ip_duplicado(cur, conn, "192.168.1.10")
    remover(cur, conn, "PC-RH03")

    print("-- Estado final da tabela --")
    cur.execute("SELECT nome, ip, tipo, criticidade, status FROM ativos ORDER BY id")
    for linha in cur.fetchall():
        print(" | ".join(str(c) for c in linha))

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
