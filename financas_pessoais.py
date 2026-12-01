"""
Controle Financeiro Pessoal
---------------------------
Programa de terminal para registrar receitas e despesas pessoais.
Os dados ficam salvos no arquivo "financas.db" (SQLite), na mesma pasta do programa.

Como usar:  python financas_pessoais.py
Requisitos: só Python 3.8+ (nenhuma biblioteca extra).
"""

import csv
import os
import sqlite3
from datetime import date, datetime

PASTA = os.path.dirname(os.path.abspath(__file__))
BANCO = os.path.join(PASTA, "financas.db")

CATEGORIAS_PADRAO = {
    "R": ["Salário", "Freelance", "Rendimentos", "Presente", "Outros"],
    "D": ["Moradia", "Alimentação", "Transporte", "Saúde", "Educação",
          "Lazer", "Contas (luz/água/internet)", "Filho", "Vestuário", "Outros"],
}

FORMAS_PAGAMENTO = ["Dinheiro", "Pix", "Débito", "Crédito", "Boleto", "Outro"]


# ---------------------------------------------------------------- banco
def conectar():
    con = sqlite3.connect(BANCO)
    con.row_factory = sqlite3.Row
    con.execute("""
        CREATE TABLE IF NOT EXISTS lancamentos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            data        TEXT NOT NULL,          -- AAAA-MM-DD
            tipo        TEXT NOT NULL CHECK (tipo IN ('R','D')),
            categoria   TEXT NOT NULL,
            descricao   TEXT,
            valor       REAL NOT NULL CHECK (valor > 0),
            pagamento   TEXT
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS orcamentos (
            categoria   TEXT PRIMARY KEY,
            limite      REAL NOT NULL CHECK (limite > 0)
        )""")
    con.commit()
    return con


# ---------------------------------------------------------------- utilidades
def moeda(v):
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {s}" if v < 0 else f"R$ {s}"


def ler_valor(msg, permitir_vazio=False):
    while True:
        txt = input(msg).strip().replace("R$", "").replace(" ", "")
        if not txt and permitir_vazio:
            return None
        # aceita 1.234,56 / 1234,56 / 1234.56
        if "," in txt:
            txt = txt.replace(".", "").replace(",", ".")
        try:
            v = float(txt)
            if v > 0:
                return round(v, 2)
        except ValueError:
            pass
        print("  Valor inválido. Exemplo: 150,90")


def ler_data(msg, permitir_vazio=True):
    hoje = date.today().strftime("%d/%m/%Y")
    while True:
        txt = input(f"{msg} [{hoje}]: ").strip()
        if not txt:
            return date.today().isoformat() if permitir_vazio else None
        for fmt in ("%d/%m/%Y", "%d/%m/%y", "%d/%m"):
            try:
                d = datetime.strptime(txt, fmt)
                if fmt == "%d/%m":
                    d = d.replace(year=date.today().year)
                return d.date().isoformat()
            except ValueError:
                continue
        print("  Data inválida. Use DD/MM/AAAA.")


def ler_mes(msg="Mês (MM/AAAA)"):
    atual = date.today().strftime("%m/%Y")
    while True:
        txt = input(f"{msg} [{atual}]: ").strip() or atual
        try:
            d = datetime.strptime(txt, "%m/%Y")
            return d.strftime("%Y-%m")
        except ValueError:
            print("  Use o formato MM/AAAA, ex.: 11/2026")


def escolher(opcoes, titulo):
    print(f"\n{titulo}")
    for i, op in enumerate(opcoes, 1):
        print(f"  {i}. {op}")
    while True:
        txt = input("Escolha o número (ou digite um nome novo): ").strip()
        if txt.isdigit() and 1 <= int(txt) <= len(opcoes):
            return opcoes[int(txt) - 1]
        if txt and not txt.isdigit():
            return txt.capitalize()
        print("  Opção inválida.")


def categorias(con, tipo):
    usadas = [r[0] for r in con.execute(
        "SELECT DISTINCT categoria FROM lancamentos WHERE tipo=? ORDER BY categoria", (tipo,))]
    lista = list(CATEGORIAS_PADRAO[tipo])
    for c in usadas:
        if c not in lista:
            lista.append(c)
    return lista


def data_br(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")


def pausa():
    input("\nPressione Enter para continuar...")


def imprimir_lancamentos(linhas):
    if not linhas:
        print("  Nenhum lançamento encontrado.")
        return
    print(f"\n{'ID':>4}  {'Data':10}  {'Tipo':7}  {'Categoria':22}  {'Descrição':24}  {'Valor':>14}")
    print("-" * 92)
    total = 0
    for r in linhas:
        sinal = 1 if r["tipo"] == "R" else -1
        total += sinal * r["valor"]
        tipo = "Receita" if r["tipo"] == "R" else "Despesa"
        print(f"{r['id']:>4}  {data_br(r['data'])}  {tipo:7}  {r['categoria'][:22]:22}  "
              f"{(r['descricao'] or '')[:24]:24}  {moeda(sinal * r['valor']):>14}")
    print("-" * 92)
    print(f"{'Saldo do período:':>76} {moeda(total):>14}")


# ---------------------------------------------------------------- ações
def adicionar(con, tipo):
    nome = "RECEITA" if tipo == "R" else "DESPESA"
    print(f"\n=== Nova {nome} ===")
    data = ler_data("Data")
    cat = escolher(categorias(con, tipo), "Categoria:")
    desc = input("Descrição (opcional): ").strip()
    valor = ler_valor("Valor: R$ ")
    pag = escolher(FORMAS_PAGAMENTO, "Forma de pagamento:") if tipo == "D" else None
    con.execute("INSERT INTO lancamentos (data, tipo, categoria, descricao, valor, pagamento) "
                "VALUES (?,?,?,?,?,?)", (data, tipo, cat, desc, valor, pag))
    con.commit()
    print(f"\n✔ {nome.capitalize()} de {moeda(valor)} registrada.")
    if tipo == "D":
        alerta_orcamento(con, cat, data[:7])


def listar(con):
    print("\n=== Listar lançamentos ===")
    print("  1. Do mês")
    print("  2. Por período")
    print("  3. Buscar por texto")
    print("  4. Todos")
    op = input("Opção: ").strip()
    if op == "1":
        mes = ler_mes()
        linhas = con.execute("SELECT * FROM lancamentos WHERE substr(data,1,7)=? "
                             "ORDER BY data, id", (mes,)).fetchall()
    elif op == "2":
        ini = ler_data("Data inicial")
        fim = ler_data("Data final")
        linhas = con.execute("SELECT * FROM lancamentos WHERE data BETWEEN ? AND ? "
                             "ORDER BY data, id", (ini, fim)).fetchall()
    elif op == "3":
        termo = f"%{input('Texto: ').strip()}%"
        linhas = con.execute("SELECT * FROM lancamentos WHERE descricao LIKE ? OR categoria LIKE ? "
                             "ORDER BY data, id", (termo, termo)).fetchall()
    else:
        linhas = con.execute("SELECT * FROM lancamentos ORDER BY data, id").fetchall()
    imprimir_lancamentos(linhas)


def resumo_mes(con):
    mes = ler_mes()
    rec = con.execute("SELECT COALESCE(SUM(valor),0) FROM lancamentos "
                      "WHERE tipo='R' AND substr(data,1,7)=?", (mes,)).fetchone()[0]
    desp = con.execute("SELECT COALESCE(SUM(valor),0) FROM lancamentos "
                       "WHERE tipo='D' AND substr(data,1,7)=?", (mes,)).fetchone()[0]
    ano, m = mes.split("-")
    print(f"\n=== Resumo de {m}/{ano} ===")
    print(f"  Receitas:  {moeda(rec):>15}")
    print(f"  Despesas:  {moeda(-desp):>15}")
    print(f"  Saldo:     {moeda(rec - desp):>15}")
    if rec > 0:
        print(f"  Você guardou {((rec - desp) / rec) * 100:.1f}% do que entrou.")

    linhas = con.execute("""
        SELECT l.categoria, SUM(l.valor) AS total, o.limite
          FROM lancamentos l LEFT JOIN orcamentos o ON o.categoria = l.categoria
         WHERE l.tipo='D' AND substr(l.data,1,7)=?
         GROUP BY l.categoria ORDER BY total DESC""", (mes,)).fetchall()
    if linhas:
        print("\n  Despesas por categoria:")
        for r in linhas:
            pct = r["total"] / desp * 100 if desp else 0
            barra = "█" * int(pct / 4)
            extra = ""
            if r["limite"]:
                uso = r["total"] / r["limite"] * 100
                extra = f"  (orçamento {moeda(r['limite'])}: {uso:.0f}%{' ⚠' if uso > 100 else ''})"
            print(f"  {r['categoria'][:22]:22} {moeda(r['total']):>13} {pct:5.1f}% {barra}{extra}")

    formas = con.execute("""
        SELECT COALESCE(pagamento,'-') AS p, SUM(valor) AS t FROM lancamentos
         WHERE tipo='D' AND substr(data,1,7)=? GROUP BY p ORDER BY t DESC""", (mes,)).fetchall()
    if formas:
        print("\n  Despesas por forma de pagamento:")
        for r in formas:
            print(f"  {r['p']:22} {moeda(r['t']):>13}")


def evolucao_anual(con):
    hoje = date.today()
    txt = input(f"\nAno [{hoje.year}]: ").strip() or str(hoje.year)
    print(f"\n=== Evolução de {txt} ===")
    print(f"{'Mês':5} {'Receitas':>14} {'Despesas':>14} {'Saldo':>14} {'Acumulado':>14}")
    print("-" * 65)
    acumulado = 0
    for m in range(1, 13):
        chave = f"{txt}-{m:02d}"
        rec, desp = con.execute("""
            SELECT COALESCE(SUM(CASE WHEN tipo='R' THEN valor END),0),
                   COALESCE(SUM(CASE WHEN tipo='D' THEN valor END),0)
              FROM lancamentos WHERE substr(data,1,7)=?""", (chave,)).fetchone()
        if rec == 0 and desp == 0:
            continue
        acumulado += rec - desp
        print(f"{m:02d}    {moeda(rec):>14} {moeda(-desp):>14} {moeda(rec - desp):>14} {moeda(acumulado):>14}")


def saldo_geral(con):
    rec, desp = con.execute("""
        SELECT COALESCE(SUM(CASE WHEN tipo='R' THEN valor END),0),
               COALESCE(SUM(CASE WHEN tipo='D' THEN valor END),0) FROM lancamentos""").fetchone()
    print("\n=== Saldo geral (desde o início) ===")
    print(f"  Total de receitas: {moeda(rec):>15}")
    print(f"  Total de despesas: {moeda(-desp):>15}")
    print(f"  Saldo:             {moeda(rec - desp):>15}")


def editar(con):
    id_ = input("\nID do lançamento a editar: ").strip()
    r = con.execute("SELECT * FROM lancamentos WHERE id=?", (id_,)).fetchone()
    if not r:
        print("  Lançamento não encontrado.")
        return
    imprimir_lancamentos([r])
    print("\nDeixe em branco para manter o valor atual.")
    txt = input(f"Data [{data_br(r['data'])}]: ").strip()
    data = r["data"]
    if txt:
        try:
            data = datetime.strptime(txt, "%d/%m/%Y").date().isoformat()
        except ValueError:
            print("  Data inválida, mantida a anterior.")
    mudar_cat = input(f"Categoria [{r['categoria']}] — trocar? (s/N): ").strip().lower() == "s"
    cat = escolher(categorias(con, r["tipo"]), "Categoria:") if mudar_cat else r["categoria"]
    desc = input(f"Descrição [{r['descricao'] or ''}]: ").strip() or r["descricao"]
    valor = ler_valor(f"Valor [{moeda(r['valor'])}]: R$ ", permitir_vazio=True) or r["valor"]
    con.execute("UPDATE lancamentos SET data=?, categoria=?, descricao=?, valor=? WHERE id=?",
                (data, cat, desc, valor, r["id"]))
    con.commit()
    print("✔ Lançamento atualizado.")


def excluir(con):
    id_ = input("\nID do lançamento a excluir: ").strip()
    r = con.execute("SELECT * FROM lancamentos WHERE id=?", (id_,)).fetchone()
    if not r:
        print("  Lançamento não encontrado.")
        return
    imprimir_lancamentos([r])
    if input("Confirma a exclusão? (s/N): ").strip().lower() == "s":
        con.execute("DELETE FROM lancamentos WHERE id=?", (r["id"],))
        con.commit()
        print("✔ Lançamento excluído.")
    else:
        print("  Cancelado.")


def orcamentos(con):
    print("\n=== Orçamento mensal por categoria ===")
    linhas = con.execute("SELECT * FROM orcamentos ORDER BY categoria").fetchall()
    for r in linhas:
        print(f"  {r['categoria']:25} {moeda(r['limite']):>13}")
    if not linhas:
        print("  Nenhum orçamento definido.")
    print("\n  1. Definir/alterar limite   2. Remover limite   0. Voltar")
    op = input("Opção: ").strip()
    if op == "1":
        cat = escolher(categorias(con, "D"), "Categoria de despesa:")
        lim = ler_valor("Limite mensal: R$ ")
        con.execute("INSERT INTO orcamentos (categoria, limite) VALUES (?,?) "
                    "ON CONFLICT(categoria) DO UPDATE SET limite=excluded.limite", (cat, lim))
        con.commit()
        print(f"✔ Limite de {moeda(lim)} para {cat}.")
    elif op == "2":
        cat = input("Nome da categoria: ").strip()
        con.execute("DELETE FROM orcamentos WHERE categoria=?", (cat,))
        con.commit()
        print("✔ Removido (se existia).")


def alerta_orcamento(con, cat, mes):
    lim = con.execute("SELECT limite FROM orcamentos WHERE categoria=?", (cat,)).fetchone()
    if not lim:
        return
    gasto = con.execute("SELECT SUM(valor) FROM lancamentos WHERE tipo='D' AND categoria=? "
                        "AND substr(data,1,7)=?", (cat, mes)).fetchone()[0] or 0
    uso = gasto / lim[0] * 100
    if uso >= 100:
        print(f"⚠ ATENÇÃO: você passou do orçamento de {cat}! "
              f"Gasto {moeda(gasto)} de {moeda(lim[0])} ({uso:.0f}%).")
    elif uso >= 80:
        print(f"⚠ Cuidado: já usou {uso:.0f}% do orçamento de {cat} ({moeda(gasto)} de {moeda(lim[0])}).")


def exportar_csv(con):
    nome = os.path.join(PASTA, f"financas_{date.today().strftime('%Y%m%d')}.csv")
    linhas = con.execute("SELECT * FROM lancamentos ORDER BY data, id").fetchall()
    # utf-8-sig + ponto e vírgula = abre certinho no Excel em português
    with open(nome, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["ID", "Data", "Tipo", "Categoria", "Descrição", "Valor", "Pagamento"])
        for r in linhas:
            w.writerow([r["id"], data_br(r["data"]), "Receita" if r["tipo"] == "R" else "Despesa",
                        r["categoria"], r["descricao"] or "",
                        f"{r['valor']:.2f}".replace(".", ","), r["pagamento"] or ""])
    print(f"\n✔ {len(linhas)} lançamentos exportados para:\n  {nome}")


# ---------------------------------------------------------------- menu
MENU = """
╔══════════════════════════════════════╗
║    CONTROLE FINANCEIRO PESSOAL       ║
╠══════════════════════════════════════╣
║  1. Adicionar receita                ║
║  2. Adicionar despesa                ║
║  3. Listar / buscar lançamentos      ║
║  4. Resumo do mês                    ║
║  5. Evolução do ano                  ║
║  6. Saldo geral                      ║
║  7. Editar lançamento                ║
║  8. Excluir lançamento               ║
║  9. Orçamentos por categoria         ║
║ 10. Exportar para Excel (CSV)        ║
║  0. Sair                             ║
╚══════════════════════════════════════╝"""


def main():
    con = conectar()
    acoes = {
        "1": lambda: adicionar(con, "R"),
        "2": lambda: adicionar(con, "D"),
        "3": lambda: listar(con),
        "4": lambda: resumo_mes(con),
        "5": lambda: evolucao_anual(con),
        "6": lambda: saldo_geral(con),
        "7": lambda: editar(con),
        "8": lambda: excluir(con),
        "9": lambda: orcamentos(con),
        "10": lambda: exportar_csv(con),
    }
    while True:
        print(MENU)
        op = input("Escolha uma opção: ").strip()
        if op == "0":
            print("Até mais! 👋")
            break
        acao = acoes.get(op)
        if acao:
            try:
                acao()
            except (KeyboardInterrupt, EOFError):
                print("\n  Operação cancelada.")
            pausa()
        else:
            print("Opção inválida.")
    con.close()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nAté mais! 👋")
