# Entrega CP01 — Coding for Security

**Aluno:** Rafael · **RM:** 571199 · **Turma:** 1TDCPF
**Disciplina:** Coding for Security — FIAP

Dez exercícios integrando MySQL, MongoDB e scikit-learn aplicados a segurança.

---

## Como rodar

### 1. Subir os bancos (Docker)

```bash
docker run -d --name lab-mysql -e MYSQL_ROOT_PASSWORD=labpass -e MYSQL_DATABASE=labsec -p 3306:3306 mysql:8
```

```bash
docker run -d --name lab-mongo -p 27017:27017 mongo:7
```

> O MySQL leva ~25 s para aceitar conexões na primeira vez.
>
> Se você **já tem** MySQL ou MongoDB ocupando as portas padrão, suba os
> containers em outras portas e informe pelo ambiente — nada no código precisa
> ser editado:
> ```bash
> MYSQL_PORT=3307 MONGO_PORT=27018 python run_all.py
> ```

### 2. Instalar as dependências

```bash
python -m pip install -r requirements.txt
```

### 3. Verificar a conexão

```bash
python db.py
```

### 4. Rodar

Todos de uma vez:

```bash
python run_all.py
```

Ou um exercício específico:

```bash
python ex01_ativos.py
```

Todos os scripts são **idempotentes** — cada um zera a própria tabela/coleção no
início, então podem ser executados quantas vezes quiser, em qualquer ordem.

---

## Arquivos

| Arquivo | Exercício | O que demonstra |
|---|---|---|
| `db.py` | — | Conexões centralizadas, configuráveis por ambiente |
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
| `run_all.py` | — | Executa os dez e imprime um placar |
| `auth.log` | 10 | Log de autenticação, 23 linhas |
| `PLANO.md` | — | Plano de implementação em 7 fases |

---

## Três observações honestas sobre os resultados

**1. O enunciado do Ex. 10 não bate com o arquivo real da GS.**

O exercício manda usar o `auth.log` da GS do 1º semestre, mas descreve um
formato e contagens que não são os do arquivo original:

| | Enunciado | Arquivo real da GS |
|---|---|---|
| Formato | `TIMESTAMP TIPO usuario=NOME ip=IP` | syslog/sshd (`Failed password for root from ...`) |
| `185.220.101.1` | 10 FAILs | 9 |
| `91.240.118.172` | 5 FAILs | 3 |
| `45.33.32.156` | 3 FAILs | 5 |

Note que os dois últimos estão **invertidos**. Em vez de escolher um lado, o
parser aceita os dois formatos e detecta qual é cada linha. O `auth.log` deste
repositório reproduz o enunciado; para rodar contra o original da GS:

```bash
python ex10_siem.py caminho/para/GS-Laboratorio-SIEM/logs/auth.log
```

Linhas sem IP (entradas de `sudo`, por exemplo) são ignoradas com aviso, em vez
de derrubar o pipeline.

**2. Os datasets de ML são pequenos demais para significar alguma coisa.**
O Ex. 7 treina com 7 amostras e testa com 3 — a acurácia de 1.00 quer dizer
"acertou 3 de 3", não que o modelo generaliza. O Ex. 10 treina com 5 IPs para
reaprender uma regra de limiar (`>= 5 falhas`) que nós mesmos definimos. Ambos
estão corretos como exercício de *fluxo*, e os comentários no código dizem isso
em vez de fingir o contrário.

**3. A acurácia do Ex. 9 é um caso clássico de métrica enganosa.**
Com 80% de tráfego normal, um modelo que nunca dispara alarme já acerta 0.80.
Os 0.90 do modelo avaliado parecem bons, mas o recall de 0.50 revela que metade
dos ataques passou direto.

---

## Boas práticas atendidas (critérios de correção)

- **Queries parametrizadas** — `%s` com tupla em todo lugar. A única concatenação
  do projeto está em `ex04_sqli.py`, deliberada e comentada como vulnerável.
- **Tratamento de erro de conexão** — `db.py` captura `mysql.connector.Error` e
  `ServerSelectionTimeoutError` e imprime mensagem acionável, nunca traceback.
- **`random_state` fixo** — nos Ex. 7, 8 e 10, tanto no split quanto no modelo.
- **Agregação em vez de laço** — Ex. 3, 6 e 10 contam no servidor com `$group`;
  nenhum laço Python de contagem no projeto.
- **Idempotência** — todo script recria seu próprio estado.
- **Configuração por ambiente** — nenhuma porta ou senha fixa no código.

---

## ⚠️ Exercício 4 — apenas laboratório local

O `ex04_sqli.py` contém uma função deliberadamente vulnerável para demonstrar a
tautologia `' OR '1'='1`. Roda apenas contra o container local de laboratório,
com dados fictícios.
