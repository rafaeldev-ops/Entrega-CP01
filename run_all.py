"""
Executa os dez exercicios em sequencia e mostra um resumo.
FIAP - Coding for Security

    python run_all.py           roda tudo e imprime a saida de cada exercicio
    python run_all.py --resumo  roda tudo e imprime so o placar final
"""

import subprocess
import sys
from pathlib import Path

PASTA = Path(__file__).parent

EXERCICIOS = [
    ("ex01_ativos.py", "CRUD SQL com ENUM e UNIQUE"),
    ("ex02_vulns.py", "CRUD PyMongo"),
    ("ex03_topips.py", "Agregacao: top 3 IPs"),
    ("ex04_sqli.py", "SQL Injection: inseguro vs. parametrizado"),
    ("ex05_transacao.py", "Transacao com rollback"),
    ("ex06_indice.py", "Indice e desempenho"),
    ("ex07_classificador.py", "RandomForest: trafego malicioso"),
    ("ex08_anomalias.py", "IsolationForest: anomalias"),
    ("ex09_metricas.py", "Metricas em base desbalanceada"),
    ("ex10_siem.py", "Pipeline SIEM: log -> MongoDB -> ML"),
]


def main():
    resumo = "--resumo" in sys.argv
    resultados = []

    for arquivo, descricao in EXERCICIOS:
        titulo = f" {arquivo} - {descricao} "
        print(f"\n{titulo:=^72}\n")

        proc = subprocess.run(
            [sys.executable, str(PASTA / arquivo)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        ok = proc.returncode == 0
        resultados.append((arquivo, ok))

        if not resumo:
            print(proc.stdout.rstrip())
        if not ok:
            print(f"[FALHOU] codigo de saida {proc.returncode}")
            if proc.stderr:
                print(proc.stderr.rstrip())

    print(f"\n{' RESUMO ':=^72}\n")
    for arquivo, ok in resultados:
        print(f"  {'OK   ' if ok else 'FALHA'}  {arquivo}")

    falhas = sum(1 for _, ok in resultados if not ok)
    print(f"\n{len(resultados) - falhas}/{len(resultados)} exercicios "
          f"executados com sucesso.")
    # Codigo de saida diferente de zero se algo falhou -- util em CI.
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
