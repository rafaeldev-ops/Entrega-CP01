"""
Exercicio 4 - Query parametrizada: defesa contra SQL Injection
FIAP - Coding for Security

[!] EXERCICIO DEFENSIVO - rodar APENAS no banco local de laboratorio.

Compara duas buscas por nome de usuario: uma concatenando a entrada na query
(vulneravel) e outra parametrizada (segura). A entrada ' OR '1'='1 mostra a
diferenca: a primeira vaza a tabela inteira, a segunda nao retorna nada.
"""

from db import conectar_mysql

USUARIOS = [("admin", "admin@x.com"), ("ana", "ana@x.com"), ("bruno", "bruno@x.com")]
ENTRADA_MALICIOSA = "' OR '1'='1"

DDL = """
CREATE TABLE usuarios (
    id    INT AUTO_INCREMENT PRIMARY KEY,
    nome  VARCHAR(50)  NOT NULL,
    email VARCHAR(100) NOT NULL
) ENGINE=InnoDB
"""


def preparar(cur, conn):
    cur.execute("DROP TABLE IF EXISTS usuarios")
    cur.execute(DDL)
    cur.executemany("INSERT INTO usuarios (nome, email) VALUES (%s, %s)", USUARIOS)
    conn.commit()
    print(f"Tabela 'usuarios' criada com {len(USUARIOS)} registros.\n")


def buscar_inseguro(cur, nome):
    """VULNERAVEL - a entrada do usuario vira parte do codigo SQL.

    NUNCA escreva assim em codigo real. Esta aqui so para demonstrar o ataque.
    """
    sql = f"SELECT nome, email FROM usuarios WHERE nome = '{nome}'"
    print(f"  SQL montado: {sql}")
    cur.execute(sql)
    return cur.fetchall()


def buscar_seguro(cur, nome):
    """SEGURO - a entrada viaja como VALOR, separada do codigo SQL."""
    sql = "SELECT nome, email FROM usuarios WHERE nome = %s"
    print(f"  SQL enviado: {sql}   [parametro: {nome!r}]")
    cur.execute(sql, (nome,))   # a tupla e o 2o argumento, nao um % na string
    return cur.fetchall()


def main():
    conn = conectar_mysql()
    cur = conn.cursor()
    preparar(cur, conn)

    print("=" * 62)
    print("ATAQUE: entrada = ' OR '1'='1")
    print("=" * 62)

    print(f"\n[INSEGURO] entrada={ENTRADA_MALICIOSA}")
    vazados = buscar_inseguro(cur, ENTRADA_MALICIOSA)
    print(f"  -> {len(vazados)} usuarios (VAZAMENTO)")
    for nome, email in vazados:
        print(f"     {nome} | {email}")

    print(f"\n[SEGURO]   entrada={ENTRADA_MALICIOSA}")
    seguros = buscar_seguro(cur, ENTRADA_MALICIOSA)
    print(f"  -> {len(seguros)} usuarios (defesa OK)")

    # Controle: prova que a versao segura nao esta apenas quebrada.
    print("\n" + "=" * 62)
    print("CONTROLE: entrada legitima = 'admin'")
    print("=" * 62)
    print("\n[SEGURO]   entrada=admin")
    legitimos = buscar_seguro(cur, "admin")
    print(f"  -> {len(legitimos)} usuario encontrado")
    for nome, email in legitimos:
        print(f"     {nome} | {email}")

    # POR QUE O %s DEFENDE:
    # Nao e formatacao de string. O driver envia o comando SQL e os valores em
    # campos separados do protocolo do MySQL. O servidor ja compilou o comando
    # antes de receber o dado, entao a entrada nunca pode virar sintaxe -- ela e
    # sempre tratada como literal. Na versao insegura a aspa simples da entrada
    # fecha a string do WHERE e o resto (OR '1'='1') e lido como codigo,
    # criando uma tautologia que casa com todas as linhas da tabela.

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
