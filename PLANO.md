# Plano de Implementação — 10 Exercícios de BD + ML (Segurança)

> Plano em fases, executável em sessões independentes. Cada fase é auto-contida:
> tem o que implementar, a verificação que prova que funcionou, e as armadilhas a evitar.

---

## Fase 0 — Descoberta do Ambiente (CONCLUÍDA)

Verificado diretamente nesta máquina em 2026-09-20. **Não re-descobrir; partir daqui.**

| Componente | Estado real |
|---|---|
| Python | 3.14.5 (`python` e `py` funcionam; `python3` NÃO — é o alias da Microsoft Store) |
| numpy | 2.5.3 ✅ já instalado |
| joblib / cloudpickle | 1.6.0 / 3.1.2 ✅ já instalados |
| pymongo | ❌ ausente → `pymongo-4.18.1-cp314` disponível |
| mysql-connector-python | ❌ ausente → `mysql_connector_python-26.7.0-cp314` disponível |
| scikit-learn | ❌ ausente → `scikit-learn-1.9.1` + `scipy-1.18.1-cp314` disponíveis |
| MySQL server | ❌ não instalado (sem XAMPP, sem Program Files\MySQL, nada em :3306) |
| MongoDB server | ❌ não instalado (nada em :27017) |
| Docker Desktop | instalado em `C:\Program Files\Docker\Docker\`, **daemon parado** |

### Decisão de infraestrutura

Docker é o único caminho viável para MySQL + MongoDB reais.

**Substitutos foram rejeitados, com motivo:**
- SQLite no lugar do MySQL → **não tem `ENUM`** (Ex. 1 exige) e o controle
  transacional não demonstra InnoDB (Ex. 5 exige). Reprova nos critérios.
- `mongomock` no lugar do MongoDB → não executa `$group`/`$sort` reais nem
  `create_index` com `explain()`. Ex. 3 e 6 perderiam o sentido.

### APIs permitidas (verificadas, não presumidas)

```
mysql.connector.connect(host=, port=, user=, password=, database=)
  conn.autocommit            # bool — mysql-connector default já é False
  conn.commit() / conn.rollback()
  cursor.execute(sql, params_tuple)    # params via %s  — NUNCA f-string
  cursor.executemany(sql, list_of_tuples)
  cursor.rowcount            # int — linhas afetadas
  cursor.fetchall() / fetchone()
mysql.connector.Error / .IntegrityError     # errno 1062 = ER_DUP_ENTRY
mysql.connector.errorcode.ER_DUP_ENTRY

pymongo.MongoClient(uri, serverSelectionTimeoutMS=)
  col.insert_many(docs)      -> .inserted_ids
  col.find(filtro)           -> cursor
  col.update_one(f, {"$set": {...}})  -> .modified_count
  col.delete_one(f)          -> .deleted_count
  col.count_documents(f)     -> int
  col.aggregate(pipeline)    -> cursor
  col.create_index("ip")     -> nome do índice (str)
  col.find(f).explain()      -> dict com winningPlan
pymongo.errors.ServerSelectionTimeoutError   # falha de conexão

sklearn.model_selection.train_test_split(X, y, test_size=, random_state=)
sklearn.ensemble.RandomForestClassifier(random_state=)  .fit/.predict/.score
sklearn.ensemble.IsolationForest(contamination=, random_state=)  .fit_predict  # -1 = anomalia
sklearn.metrics.{accuracy_score, precision_score, recall_score, f1_score, confusion_matrix}
sklearn.tree.DecisionTreeClassifier(random_state=)
```

### Anti-padrões globais (NÃO fazer em nenhuma fase)

- ❌ `python3` no Windows — usar `python` ou `py`
- ❌ f-string / concatenação em SQL, **exceto** na função deliberadamente insegura do Ex. 4
- ❌ Laço Python para contar/agrupar onde cabe `$group` (Ex. 3, 6, 10 são avaliados nisso)
- ❌ Omitir `random_state` — os critérios exigem reprodutibilidade
- ❌ Inventar parâmetro que não está na lista acima
- ❌ Acentos nos valores de `ENUM` — os dados usam `media`, não `média`

---

## Fase 1 — Infraestrutura

**Implementar**

1. Subir o daemon do Docker Desktop (ação do usuário — é app de GUI).
2. Containers de laboratório, portas não-padrão para não colidir com nada:
   ```bash
   docker run -d --name lab-mysql -e MYSQL_ROOT_PASSWORD=labpass \
     -e MYSQL_DATABASE=labsec -p 3307:3306 mysql:8
   docker run -d --name lab-mongo -p 27018:27017 mongo:7
   ```
3. `python -m pip install pymongo mysql-connector-python scikit-learn`
4. `db.py` — helpers de conexão com tratamento de erro (critério de correção):
   - `conectar_mysql()` → captura `mysql.connector.Error`, mensagem clara, `sys.exit(1)`
   - `conectar_mongo()` → `serverSelectionTimeoutMS=3000` + `client.admin.command("ping")`
     dentro de try/except `ServerSelectionTimeoutError`

**Verificação**
- [ ] `docker ps` lista `lab-mysql` e `lab-mongo` como `Up`
- [ ] `python -c "import pymongo, mysql.connector, sklearn; print('ok')"` imprime `ok`
- [ ] `python db.py` conecta nos dois e imprime as versões dos servidores
- [ ] Derrubar o mongo (`docker stop lab-mongo`), rodar `db.py`, confirmar mensagem
      de erro amigável em vez de traceback — depois `docker start lab-mongo`

**Armadilhas**
- MySQL 8 leva ~20–30 s para aceitar conexões depois do `docker run`. Não concluir
  "falhou" no primeiro erro — esperar e repetir.
- Usar **3307** e **27018** nas strings de conexão, não as portas padrão.

---

## Fase 2 — Ex. 1 e Ex. 5 (MySQL: modelagem, CRUD, transação)

Arquivos: `ex01_ativos.py`, `ex05_transacao.py`

### Ex. 1 — CRUD em `ativos`

```sql
CREATE TABLE IF NOT EXISTS ativos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nome VARCHAR(50) NOT NULL,
  ip VARCHAR(45) NOT NULL UNIQUE,
  tipo VARCHAR(30) NOT NULL,
  criticidade ENUM('baixa','media','alta') NOT NULL,
  status VARCHAR(20) NOT NULL
) ENGINE=InnoDB;
```

Operações: `executemany` dos 3 registros → `SELECT` com `WHERE tipo=%s` →
`UPDATE ... WHERE nome=%s` imprimindo `cursor.rowcount` →
`INSERT` de IP duplicado dentro de `try/except IntegrityError` →
`DELETE ... WHERE nome=%s`.

**Verificação**
- [ ] Listagem de `servidor` → `SRV-WEB01 | 192.168.1.10 | alta | ativo`
- [ ] UPDATE de SW-CORE01 → imprime exatamente `1 registro atualizado`
- [ ] INSERT duplicado → mensagem tratada, `e.errno == 1062`, **sem traceback**
- [ ] Script roda duas vezes seguidas sem quebrar (`DROP TABLE IF EXISTS` no início)

### Ex. 5 — Transferência com rollback

**⚠️ Esta é a armadilha principal do trabalho inteiro.**
`UPDATE contas SET saldo=saldo+100 WHERE id=99` **não levanta exceção** — apenas
afeta 0 linhas. Um `try/except` ingênuo comita a transferência com o dinheiro
saindo da Alice e sumindo. O código *precisa* checar explicitamente:

```python
cur.execute("UPDATE contas SET saldo = saldo + %s WHERE id = %s", (valor, destino))
if cur.rowcount == 0:
    raise ValueError(f"conta destino {destino} inexistente")
```

Estrutura: `conn.autocommit = False`; débito → crédito → checagem de `rowcount`
→ `conn.commit()`; no `except`: `conn.rollback()` e mensagem.

**Verificação**
- [ ] Transferência 1 (200, Alice→Bob) → `Alice=800, Bob=700`
- [ ] Transferência 2 (100, Alice→99) → falha, rollback, **Alice continua 800**
- [ ] Saldo relido do banco *depois* do rollback (não de variável em memória)
- [ ] Tabela `contas` é InnoDB — `SHOW TABLE STATUS` confirma (MyISAM ignora rollback silenciosamente)

---

## Fase 3 — Ex. 4 (SQL Injection: insegura vs. parametrizada)

Arquivo: `ex04_sqli.py` — ⚠️ laboratório local apenas.

Tabela `usuarios(id, nome, email)` com os 3 registros.

- `buscar_inseguro(nome)` → `f"SELECT * FROM usuarios WHERE nome = '{nome}'"`.
  Com `' OR '1'='1` a query vira `WHERE nome = '' OR '1'='1'` → tautologia → 3 linhas.
- `buscar_seguro(nome)` → `cursor.execute("... WHERE nome = %s", (nome,))`.
  O driver envia a entrada como **valor**, nunca como SQL → 0 linhas.

**Verificação**
- [ ] `[INSEGURO] entrada=' OR '1'='1  -> 3 usuários (VAZAMENTO)`
- [ ] `[SEGURO]   entrada=' OR '1'='1  -> 0 usuários (defesa OK)`
- [ ] Ambas retornam 1 usuário para a entrada legítima `admin` (prova que a
      segura não está apenas quebrada)
- [ ] Comentário no código explicando *por que* o `%s` defende (separação
      código/dado no protocolo), não só *que* defende

**Armadilhas**
- `%s` do mysql-connector **não é** formatação de string do Python. Passar a
  tupla como 2º argumento do `execute`, jamais `% params`.
- Não usar `multi=True`: o objetivo é demonstrar a tautologia, não empilhar comandos.

---

## Fase 4 — Ex. 2, 3 e 6 (MongoDB)

Arquivos: `ex02_vulns.py`, `ex03_topips.py`, `ex06_indice.py`

### Ex. 2 — CRUD em `vulnerabilidades`
`insert_many` → `find({"severidade": "Alta"})` → `update_one` com `$set` imprimindo
`modified_count` → `delete_one({"cve_id": ...})` → `count_documents({"corrigida": False})`.

- [ ] Busca Alta → `CVE-2024-001: SQL Injection`
- [ ] Update → `1 documento modificado`
- [ ] Count final `corrigida=False` → `1`
- [ ] `drop()` da coleção no início (idempotência)

### Ex. 3 — Top 3 IPs com mais FAIL
Usar exatamente o pipeline da dica: `$match` → `$group` → `$sort` → `$limit`.

- [ ] `185.220.101.1 -> 4`, `91.240.118.172 -> 2`, `45.33.32.156 -> 1`
- [ ] Zero laços Python de contagem — tudo no pipeline (critério explícito)

### Ex. 6 — Índice e desempenho
1000 eventos gerados em laço ciclando **4 IPs** (1000 / 4 = 250, que é o número
esperado na saída) → `insert_many` → `create_index("ip")` → consulta + `count_documents`.

- [ ] `1000 eventos inseridos.` / `Índice criado em 'ip'.` / `Eventos do IP 185.220.101.1: 250`
- [ ] Comentário de 2 linhas: sem índice = COLLSCAN O(n); com índice B-tree = ~O(log n)
- [ ] **Extra que vale nota:** `explain()` antes e depois, mostrando
      `COLLSCAN` → `IXSCAN` como prova objetiva

---

## Fase 5 — Ex. 7, 8 e 9 (Machine Learning)

Arquivos: `ex07_classificador.py`, `ex08_anomalias.py`, `ex09_metricas.py`

### Ex. 7 — RandomForest
`train_test_split(X, y, test_size=0.3, random_state=42)`, `RandomForestClassifier(random_state=42)`.

- [ ] Imprime a acurácia no teste
- [ ] `[58000, 4444, 16.0]` → `Malicioso (1)`
- [ ] ⚠️ Só 10 amostras → 3 no teste. A saída esperada diz "ex. 1.00", ou seja,
      é ilustrativa. **Reportar o valor real medido**, não forçar 1.00.
      Se der < 1.00, comentar que o conjunto é pequeno demais para generalizar.

### Ex. 8 — IsolationForest
`IsolationForest(contamination=0.25, random_state=42)`, `fit_predict`, `-1` = anomalia.

- [ ] Amostras 4 e 7 marcadas ANOMALIA; as outras 6 Normal
- [ ] `contamination=0.25` × 8 amostras = exatamente 2 anomalias — se cair em
      índices diferentes dos esperados, **investigar, não maquiar** o resultado

### Ex. 9 — Métricas honestas
Cálculo determinístico, sem treino. Valores conferidos à mão:
TN=8, FP=0, FN=1, TP=1 → acurácia 0.90, precisão 1.00, recall 0.50, F1 0.667.

- [ ] Matriz `[[8,0],[1,1]]`
- [ ] `Acurácia: 0.90 | Precisão: 1.00 | Recall: 0.50 | F1: 0.67`
- [ ] Comentário: com 80% de classe normal, prever "tudo normal" já daria 0.80.
      A acurácia de 0.90 esconde que **metade dos ataques passou**.

---

## Fase 6 — Ex. 10 (Desafio: pipeline SIEM)

Arquivo: `ex10_siem.py`

**⚠️ DEPENDÊNCIA EXTERNA — resolver antes de começar.**
O enunciado diz "use o arquivo da GS" (auth.log do 1º semestre). Esse arquivo
**não está nesta máquina**. Duas saídas:
- (a) o usuário fornece o `auth.log` original; ou
- (b) gerar um `auth.log` sintético de 23 linhas que bata com as contagens
  declaradas: 10 FAIL de `185.220.101.1` + 5 FAIL de `91.240.118.172` +
  3 FAIL de `45.33.32.156` = 18 FAIL, mais 5 linhas OK = 23 linhas.
  Formato: `TIMESTAMP TIPO usuario=NOME ip=IP`.

Etapas: parse por regex → `insert_many` → agregação `$match FAIL` + `$group` por
IP → dataset `[[qtd_fails]]` com rótulo `1` se `>= 5` → treinar → prever IP com 8 falhas.

- [ ] `Eventos inseridos no MongoDB: 23`
- [ ] Agregação: `185.220.101.1 -> 10`, `91.240.118.172 -> 5`, `45.33.32.156 -> 3`
- [ ] IP com 8 falhas → `Suspeito (1)`
- [ ] Parse robusto: linha malformada é ignorada com aviso, não derruba o script

**Armadilha de modelagem:** com apenas 3 IPs o treino tem 3 amostras — degenerado.
O `...` do enunciado sugere mais linhas. Gerar IPs adicionais para um dataset
honesto, e usar `DecisionTreeClassifier(random_state=42)`, que aprende o corte
em 5 de forma legível. Comentar que o modelo está apenas reaprendendo uma regra
de limiar conhecida — é didático, não é ML de verdade.

---

## Fase 7 — Verificação Final

1. `python ex01_ativos.py` … `ex10_siem.py`, um a um, a partir de bancos zerados.
2. Conferir **cada** saída contra o bloco "Saída esperada" do enunciado.
3. Varreduras anti-padrão:
   ```bash
   grep -rn "f\"SELECT\|f'SELECT\|+ entrada\|% (nome" ex*.py   # só ex04 pode aparecer
   grep -rLn "random_state" ex07*.py ex08*.py ex10*.py         # nenhum pode faltar
   grep -rn "for .* in .*find(" ex03*.py ex06*.py ex10*.py     # contagem manual = perde ponto
   ```
4. Checklist dos critérios: queries parametrizadas ✓, tratamento de erro de
   conexão ✓, `random_state` fixo ✓, agregação em vez de laço ✓.
5. `README.md` com como subir os containers e rodar tudo.

---

## Ordem de execução

```
Fase 1 (infra)
  ├── Fase 2 (MySQL: Ex 1, 5) ──┐
  ├── Fase 3 (SQLi: Ex 4) ──────┤
  ├── Fase 4 (Mongo: Ex 2,3,6) ─┼── Fase 6 (Ex 10) ── Fase 7 (verificação)
  └── Fase 5 (ML: Ex 7,8,9) ────┘
```

Fases 2–5 são independentes entre si. A Fase 5 não precisa de banco nenhum —
pode rodar mesmo com o Docker parado.
