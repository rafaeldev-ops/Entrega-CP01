"""
Helpers de conexao com tratamento de erro.
FIAP - Coding for Security

Centraliza as credenciais e garante que uma falha de conexao produza uma
mensagem util em vez de um traceback -- criterio de correcao do trabalho.
"""

import os
import shutil
import subprocess
import sys

import mysql.connector
from mysql.connector import errorcode
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

# A configuracao vem de variaveis de ambiente, com as portas PADRAO como
# default -- assim o projeto roda sem ajuste nenhum em qualquer maquina.
# Quem ja tiver um MySQL ou MongoDB ocupando a porta padrao so exporta:
#     MYSQL_PORT=3307 MONGO_PORT=27018 python ex01_ativos.py
MYSQL_CFG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "labpass"),
    "database": os.getenv("MYSQL_DATABASE", "labsec"),
}
MONGO_HOST = os.getenv("MONGO_HOST", "127.0.0.1")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_URI = f"mongodb://{MONGO_HOST}:{MONGO_PORT}/"
MONGO_DB = os.getenv("MONGO_DATABASE", "labsec")

# Nome do container e comando de criacao, usados so para orientar o usuario
# quando a conexao falha.
CONTAINERS = {
    "mysql": (
        "lab-mysql",
        f"docker run -d --name lab-mysql -e MYSQL_ROOT_PASSWORD="
        f"{MYSQL_CFG['password']} -e MYSQL_DATABASE={MYSQL_CFG['database']} "
        f"-p {MYSQL_CFG['port']}:3306 mysql:8",
    ),
    "mongo": (
        "lab-mongo",
        f"docker run -d --name lab-mongo -p {MONGO_PORT}:27017 mongo:7",
    ),
}


def _docker(*args, timeout=10):
    """Roda um comando docker e devolve (ok, saida). Nunca levanta excecao."""
    try:
        proc = subprocess.run(
            ["docker", *args],
            capture_output=True, text=True, timeout=timeout,
        )
        return proc.returncode == 0, proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return False, ""


def _dica(servico):
    """Descobre POR QUE a conexao falhou e imprime a acao que resolve.

    Os tres casos comuns sao bem diferentes entre si e a mensagem generica
    'verifique o container' nao distingue nenhum deles:
      1. Docker Desktop fechado -> o daemon nao existe
      2. container existe mas parado -> docker start
      3. container nunca foi criado -> docker run
    """
    nome, comando_run = CONTAINERS[servico]

    if shutil.which("docker") is None:
        print("       Docker nao encontrado no PATH. Instale o Docker Desktop "
              "ou aponte as variaveis de ambiente para um servidor existente.")
        return

    # O daemon responde? 'docker info' falha quando o Docker Desktop esta fechado.
    if not _docker("info", "--format", "{{.ServerVersion}}")[0]:
        print("       O Docker Desktop nao esta rodando (o daemon nao responde).")
        print("       Abra o Docker Desktop, espere o icone estabilizar, e rode:")
        print(f"         docker start {nome}")
        return

    # Daemon de pe: o container existe? Esta parado?
    ok, saida = _docker("ps", "-a", "--filter", f"name=^{nome}$",
                        "--format", "{{.Names}} {{.State}}")
    if ok and saida:
        estado = saida.split()[-1]
        if estado == "running":
            print(f"       O container '{nome}' esta rodando, mas a porta nao "
                  f"respondeu. Se ele acabou de subir, espere alguns segundos "
                  f"(o MySQL leva ~25 s na primeira vez).")
        else:
            print(f"       O container '{nome}' existe mas esta parado. Rode:")
            print(f"         docker start {nome}")
        return

    print(f"       O container '{nome}' nao existe. Crie com:")
    print(f"         {comando_run}")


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
            _dica("mysql")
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
        _dica("mongo")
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
