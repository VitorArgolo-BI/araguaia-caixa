"""
Gera docs/numeros_de_conferencia.md com os totais calculados em SQL.

Servem para conferir o painel: cada número deve bater com a medida de mesmo
nome no Power BI, usando os mesmos filtros.

Como rodar, depois de montar_sqlite.py e prever_recebimentos.py:
    python scripts/conferir_numeros.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent


def br(valor, casas):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def um(sql, **p):
    return con.execute(sql, p).fetchone()[0] or 0


def aberto(tabela, d, extra=""):
    return um(f"SELECT SUM(valor) FROM {tabela} WHERE data_emissao <= :d AND (data_pagamento IS NULL OR data_pagamento > :d) {extra}", d=d)


MERCADORIA = "AND cod_fornecedor IN (SELECT cod_fornecedor FROM fornecedores WHERE categoria = 'Mercadorias')"
colunas = {}
con = sqlite3.connect(RAIZ / "dados" / "araguaia.db")
for ano in ("2024", "2025"):
    d, soma = f"{ano}-12-31", "SELECT SUM(valor) FROM {} WHERE strftime('%Y', {}) = :a {}"
    vendas = um(soma.format("titulos_receber", "data_emissao", ""), a=ano)
    saidas = um(soma.format("titulos_pagar", "data_emissao", ""), a=ano)
    receber = aberto("titulos_receber", d)
    v30 = aberto("titulos_receber", d, "AND data_vencimento < date(:d, '-30 days')")
    trimestre = "AND data_emissao > date(:d, '-90 days') AND data_emissao <= :d"
    pmr = 90 * receber / um(f"SELECT SUM(valor) FROM titulos_receber WHERE 1 = 1 {trimestre}", d=d)
    pmp = 90 * aberto("titulos_pagar", d, MERCADORIA) / um(f"SELECT SUM(valor) FROM titulos_pagar WHERE 1 = 1 {trimestre} {MERCADORIA}", d=d)
    colunas[ano] = [
        ("Vendas", br(vendas, 0)), ("Compras e Despesas", br(saidas, 0)), ("Resultado", br(vendas - saidas, 0)),
        ("Recebimentos", br(um(soma.format("titulos_receber", "data_pagamento", ""), a=ano), 0)),
        ("Pagamentos", br(um(soma.format("titulos_pagar", "data_pagamento", ""), a=ano), 0)),
        ("Saldo de Caixa", br(um("SELECT saldo FROM saldos_bancarios WHERE data_saldo = :d", d=d), 0)),
        ("A Receber em Aberto", br(receber, 0)), ("A Pagar em Aberto", br(aberto("titulos_pagar", d), 0)),
        ("Vencido", br(aberto("titulos_receber", d, "AND data_vencimento < :d"), 0)),
        ("Vencido há mais de 30 dias", br(v30, 0)), ("Inadimplência %", br(100 * v30 / receber, 1)),
        ("Prazo Médio de Recebimento", br(pmr, 1)), ("Prazo Médio de Pagamento", br(pmp, 1)), ("Dias Financiados", br(pmr - pmp, 1))]

texto = ["# Números de conferência", "",
         "Calculados em SQL sobre `dados/araguaia.db`. Compare com as medidas do Power BI, usando os mesmos filtros.", "",
         "## Total por ano", "", "| Medida | 2024 | 2025 |", "| --- | ---: | ---: |"]
texto += [f"| {a[0]} | {a[1]} | {b[1]} |" for a, b in zip(colunas["2024"], colunas["2025"])]

texto += ["", "## Carteira por segmento em 31/12/2025", "",
          "| Segmento | A Receber em Aberto (R$) | Vencido há mais de 30 dias (R$) | Inadimplência % |", "| --- | ---: | ---: | ---: |"]
for nome, total, v30 in con.execute("""
        SELECT segmento, SUM(valor), SUM(CASE WHEN data_vencimento < date('2025-12-31', '-30 days') THEN valor ELSE 0 END)
        FROM titulos_receber JOIN clientes USING (cod_cliente) WHERE data_pagamento IS NULL GROUP BY 1 ORDER BY 1"""):
    texto.append(f"| {nome} | {br(total, 0)} | {br(v30, 0)} | {br(100 * v30 / total, 1)} |")

texto += ["", "## Saldo de Caixa no fim de cada mês (R$)", "", "| Mês | 2024 | 2025 |", "| --- | ---: | ---: |"]
s = pd.read_sql("SELECT * FROM saldos_bancarios WHERE data_saldo >= '2024-01-01'", con)
t = s.assign(ano=s["data_saldo"].str[:4], mes=s["data_saldo"].str[5:7]).pivot(index="mes", columns="ano", values="saldo")
texto += [f"| {m} | {br(x['2024'], 0)} | {br(x['2025'], 0)} |" for m, x in t.iterrows()]

p = pd.read_csv(RAIZ / "dados" / "tratados" / "projecao_13_semanas.csv", sep=";", decimal=",", encoding="utf-8-sig")
texto += ["", "## Projeção da carteira em aberto (R$)", "",
          "| Semana | Início | Previsto pelo Vencimento | Previsto pelo Comportamento | Contas a Pagar Lançadas |", "| ---: | --- | ---: | ---: | ---: |"]
texto += [f"| {r.semana} | {r.inicio_semana} | {br(r.previsto_vencimento, 0)} | {br(r.previsto_comportamento, 0)} | {br(r.contas_a_pagar, 0)} |" for r in p.itertuples()]
con.close()

destino = RAIZ / "docs" / "numeros_de_conferencia.md"
destino.parent.mkdir(exist_ok=True)
destino.write_text("\n".join(texto) + "\n", encoding="utf-8")
print(f"Conferência salva em {destino}")
