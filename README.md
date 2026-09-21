# Coding for Security — 10 Exercícios de Banco de Dados + ML

FIAP · Rafael · 2026-09-20

Dez exercícios integrando MySQL, MongoDB e scikit-learn aplicados a segurança.

---

## Como rodar

### 1. Subir os bancos (Docker)

```bash
docker run -d --name lab-mysql -e MYSQL_ROOT_PASSWORD=labpass -e MYSQL_DATABASE=labsec -p 3307:3306 mysql:8
```

```bash
docker run -d --name lab-mongo -p 27018:27017 mongo:7
```

> Portas **3307** e **27018** de propósito, para não colidir com instalações
> locais de MySQL (3306) ou MongoDB (27017). O MySQL leva ~25 s para aceitar
> conexões na primeira vez.

### 2. Instalar as dependências

```bash
python -m pip install pymongo mysql-connector-python scikit-learn numpy
```

### 3. Verificar a conexão

```bash
python db.py
```

### 4. Rodar os exercícios

```bash
python ex01_ativos.py
```

Todos os scripts são **idempotentes** — cada um zera a própria tabela/coleção no
início, então podem ser executados quantas vezes quiser, em qualquer ordem.

---

## Arquivos

| Arquivo | Exercício | O que demonstra |
|---|---|---|
| `db.py` | — | Conexões centralizadas com tratamento de erro |
| `ex01_ativos.py` | 1 | CRUD SQL, `ENUM`, `UNIQUE`, erro 1062 tratado |
| `ex02_vulns.py` | 2 | CRUD PyMongo nas quatro operações |
| `ex03_topips.py` | 3 | Aggregation pipeline: top 3 IPs com mais FAIL |
| `ex04_sqli.py` | 4 | SQL Injection: concatenado vs. parametrizado |
| `ex05_transacao.py` | 5 | Transação InnoDB com rollback comprovado |
| `ex06_indice.py` | 6 | Índice em `ip` + prova `COLLSCAN → IXSCAN` |
| `ex07_classificador.py` | 7 | RandomForest para tráfego normal × malicioso |
| `ex08_anomalias.py` | 8 | IsolationForest em métricas de acesso |
| `ex09_metricas.py` | 9 | Acurácia × precisão × recall × F1 |
| `ex10_siem.py` | 10 | Pipeline SIEM: log → MongoDB → agregação → ML |
| `auth.log` | 10 | 23 linhas de log de autenticação |
| `PLANO.md` | — | Plano de implementação em 7 fases |

---

## Duas observações honestas sobre os resultados

**1. O `auth.log` é reconstruído, não é o original da GS.**
O arquivo do 1º semestre não estava nesta máquina. O `auth.log` aqui foi montado
para bater exatamente com as contagens do enunciado — 23 linhas, `185.220.101.1`
com 10 FAILs, `91.240.118.172` com 5, `45.33.32.156` com 3. Para usar o original,
é só substituir o arquivo: o parser aceita o mesmo formato
`TIMESTAMP TIPO usuario=NOME ip=IP` e avisa sobre linhas malformadas em vez de
quebrar.

**2. Os datasets de ML são pequenos demais para significar alguma coisa.**
O Ex. 7 treina com 7 amostras e testa com 3 — a acurácia de 1.00 quer dizer
"acertou 3 de 3", não que o modelo generaliza. O Ex. 10 treina com 5 IPs para
reaprender uma regra de limiar (`>= 5 falhas`) que nós mesmos definimos. Ambos
estão corretos como exercício de *fluxo*, e os comentários no código dizem isso
explicitamente em vez de fingir o contrário.

---

## Boas práticas atendidas (critérios de correção)

- **Queries parametrizadas** — `%s` com tupla em todo lugar. A única concatenação
  do projeto está em `ex04_sqli.py:39`, deliberada e comentada como vulnerável.
- **Tratamento de erro de conexão** — `db.py` captura `mysql.connector.Error` e
  `ServerSelectionTimeoutError` e imprime mensagem acionável, nunca traceback.
- **`random_state` fixo** — nos Ex. 7, 8 e 10, tanto no split quanto no modelo.
- **Agregação em vez de laço** — Ex. 3, 6 e 10 contam no servidor com `$group`;
  nenhum laço Python de contagem no projeto.
- **Idempotência** — todo script recria seu próprio estado.

---

## ⚠️ Exercício 4 — apenas laboratório local

O `ex04_sqli.py` contém uma função deliberadamente vulnerável para demonstrar a
tautologia `' OR '1'='1`. Roda apenas contra o container local de laboratório,
com dados fictícios.
