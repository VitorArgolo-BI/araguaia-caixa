"""
Limpa os dados brutos e monta o banco SQLite usado nas consultas SQL.

As regras são as mesmas aplicadas no Power Query do relatório, para que os
números do SQL e do Power BI possam ser comparados.

Como rodar, depois de gerar_dados.py:
    python scripts/montar_sqlite.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
DESTINO = RAIZ / "dados" / "araguaia.db"
DATAS = ["data_emissao", "data_vencimento", "data_pagamento"]


def ler(nome):
    return pd.read_csv(BRUTOS / f"{nome}.csv", sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)


def para_numero(coluna):
    """Converte "R$ 1.234,56" e "1234,56" em número."""
    return pd.to_numeric(coluna.str.replace("R$ ", "", regex=False).str.replace(".", "", regex=False).str.replace(",", ".", regex=False))


def para_data(coluna):
    """Aceita aaaa-mm-dd e dd/mm/aaaa. Vazio continua vazio."""
    iso = coluna.str.replace(r"^(\d{2})/(\d{2})/(\d{4})$", r"\3-\2-\1", regex=True)
    return pd.to_datetime(iso, format="%Y-%m-%d")


# Títulos a receber
r = ler("titulos_receber").drop_duplicates()
r["cod_cliente"] = r["cod_cliente"].str.strip().str.upper()
r["valor"] = para_numero(r["valor"])
for col in DATAS:
    r[col] = para_data(r[col])
# Nota cancelada não gera direito de receber
r = r[r["situacao"] != "Cancelado"].drop(columns="situacao")
# Pagamento anterior à emissão é impossível. Nos 9 casos o ano veio 2015 em vez de 2025.
# A correção é segura porque, com ela, o caixa calculado fecha com o saldo do banco em todos os meses.
erro = r["data_pagamento"] < r["data_emissao"]
r.loc[erro, "data_pagamento"] += pd.DateOffset(years=10)

# Títulos a pagar
p = ler("titulos_pagar").drop_duplicates()
p["valor"] = para_numero(p["valor"])
for col in DATAS:
    p[col] = para_data(p[col])

# Cadastros
c = ler("clientes")
c["segmento"] = c["segmento"].replace({"SUPERMERCADO": "Supermercado", "Restaurantes": "Restaurante"})
c["cidade"] = c["cidade"].replace({"Goiania": "Goiânia"})
d = c["cnpj"].str.replace(r"\D", "", regex=True).str.zfill(14)
c["cnpj"] = d.str[:2] + "." + d.str[2:5] + "." + d.str[5:8] + "/" + d.str[8:12] + "-" + d.str[12:]
c["limite_credito"] = pd.to_numeric(c["limite_credito"])   # vazio vira nulo: limite não cadastrado
f = ler("fornecedores")

s = ler("saldos_bancarios")
s["saldo"] = para_numero(s["saldo"])

for tabela in (r, p):
    for col in DATAS:
        tabela[col] = tabela[col].dt.strftime("%Y-%m-%d")

DESTINO.unlink(missing_ok=True)
with sqlite3.connect(DESTINO) as con:
    for nome, tabela in [("titulos_receber", r), ("titulos_pagar", p), ("clientes", c), ("fornecedores", f), ("saldos_bancarios", s)]:
        tabela.to_sql(nome, con, index=False)
    con.execute("CREATE INDEX ix_receber_cliente ON titulos_receber (cod_cliente, data_vencimento)")
print(f"Banco criado em {DESTINO}: {len(r):,} títulos a receber, {len(p):,} a pagar, {int(erro.sum())} datas corrigidas")
