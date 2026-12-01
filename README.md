# 💰 Controle Financeiro Pessoal

Aplicação de linha de comando em **Python** para controle de receitas e despesas pessoais, com persistência em **SQLite**.

## Funcionalidades

- Cadastro de receitas e despesas com data, categoria, descrição, valor e forma de pagamento
- Listagem por mês, por período ou por busca de texto
- Resumo mensal: receitas, despesas, saldo, taxa de economia e gastos por categoria e por forma de pagamento
- Evolução anual com saldo mês a mês e acumulado
- Orçamento mensal por categoria, com alertas ao atingir 80% e 100% do limite
- Edição e exclusão de lançamentos
- Exportação para CSV compatível com o Excel em português
- Valores no formato brasileiro (`1.234,56`)

## Tecnologias

- Python 3.8+ (apenas a biblioteca padrão)
- SQLite (`sqlite3`): consultas com `GROUP BY`, `LEFT JOIN`, `CASE WHEN` e `UPSERT`
- `csv` e `datetime`

## Como executar

```bash
git clone https://github.com/glauciasmoreira/controle-financeiro-pessoal.git
cd controle-financeiro-pessoal
python financas_pessoais.py
```

Na primeira execução, o programa cria o banco `financas.db` na mesma pasta.

## Estrutura do banco

| Tabela        | Campos                                                        |
|---------------|---------------------------------------------------------------|
| `lancamentos` | id, data, tipo (R/D), categoria, descricao, valor, pagamento |
| `orcamentos`  | categoria, limite                                             |

## Autora

**Gláucia Moreira**: estudante de Análise e Desenvolvimento de Sistemas (Estácio).
