"""
Helpers de conexao com tratamento de erro.
FIAP - Coding for Security

Centraliza as credenciais e garante que uma falha de conexao produza uma
mensagem util em vez de um traceback -- criterio de correcao do trabalho.
"""

import sys

import mysql.connector
from mysql.connector import errorcode
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

# Laboratorio local em Docker. Portas nao-padrao para nao colidir com
# instalacoes existentes de MySQL (3306) ou MongoDB (27017).
MYSQL_CFG = {
    "host": "127.0.0.1",
    "port": 3307,
    "user": "root",
    "password": "labpass",
    "database": "labsec",
}
MONGO_URI = "mongodb://127.0.0.1:27018/"
MONGO_DB = "labsec"


def conectar_mysql(database=True):
    """Conecta no MySQL. database=False conecta sem selecionar schema."""
    cfg = dict(MYSQL_CFG)
    if not database:
        cfg.pop("database")
    try:
        return mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:
        if e.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("[ERRO] Usuario ou senha do MySQL invalidos.")
        elif e.errno == errorcode.ER_BAD_DB_ERROR:
            print(f"[ERRO] Banco '{MYSQL_CFG['database']}' nao existe.")
        else:
            print(f"[ERRO] Nao foi possivel conectar ao MySQL em "
                  f"{MYSQL_CFG['host']}:{MYSQL_CFG['port']} -> {e}")
            print("       Verifique se o container esta de pe: docker ps")
        sys.exit(1)


def conectar_mongo():
    """Conecta no MongoDB e confirma o handshake com um ping."""
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        # MongoClient e preguicoso: so o ping prova que o servidor responde.
        client.admin.command("ping")
        return client[MONGO_DB]
    except ServerSelectionTimeoutError as e:
        # A pymongo despeja a topologia inteira numa linha so; corta o ruido e
        # mantem apenas a causa.
        causa = str(e).split(", Timeout:")[0].split(" (configured")[0]
        print(f"[ERRO] Nao foi possivel conectar ao MongoDB em {MONGO_URI}")
        print(f"       {causa}")
        print("       Verifique se o container esta de pe: docker ps")
        sys.exit(1)


if __name__ == "__main__":
    conn = conectar_mysql(database=False)
    cur = conn.cursor()
    cur.execute("SELECT VERSION()")
    print(f"MySQL   OK -> versao {cur.fetchone()[0]}")
    cur.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_CFG['database']}")
    print(f"MySQL   OK -> banco '{MYSQL_CFG['database']}' pronto")
    cur.close()
    conn.close()

    db = conectar_mongo()
    versao = db.client.server_info()["version"]
    print(f"MongoDB OK -> versao {versao}")
