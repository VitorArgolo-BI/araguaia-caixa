"""
Gera os gráficos do README (pasta imagens/) a partir do banco SQLite.

Como rodar, depois de prever_recebimentos.py:
    python scripts/gerar_graficos.py
"""

import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

RAIZ = Path(__file__).resolve().parent.parent
IMAGENS = RAIZ / "imagens"
IMAGENS.mkdir(exist_ok=True)
# Mesmas cores do painel: azul-rio, vinho, cinza, dourado e azul-marinho
AZUL, VINHO, CINZA, DOURADO, MARINHO = "#2A66AE", "#B0213B", "#AAB5C7", "#D8A73C", "#10213F"
TEXTO, APOIO = "#14203A", "#56627A"

plt.rcParams.update({
    "font.size": 11, "text.color": TEXTO, "axes.labelcolor": APOIO, "xtick.color": APOIO, "ytick.color": APOIO,
    "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#C3CBD8",
    "axes.grid": True, "grid.color": "#E4E8EF", "axes.axisbelow": True,
})


def br(valor, casas=0):
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def salvar(fig, titulo, nome):
    fig.suptitle(titulo, x=0.02, ha="left", fontsize=14, fontweight="bold")
    fig.savefig(IMAGENS / nome, dpi=150)
    plt.close(fig)


def consulta(con, nome):
    return pd.read_sql((RAIZ / "sql" / nome).read_text(encoding="utf-8"), con)


with sqlite3.connect(RAIZ / "dados" / "araguaia.db") as con:
    ponte = consulta(con, "01_ponte_do_caixa.sql").set_index("ano").loc["2025"]
    prazos = consulta(con, "02_prazos_medios.sql")
    inicial, caixa_2024 = [con.execute("SELECT saldo FROM saldos_bancarios WHERE data_saldo = ?", (d,)).fetchone()[0]
                           for d in ("2023-12-31", "2024-12-31")]
    movimento = pd.read_sql("""
        SELECT data_pagamento AS dia, valor FROM titulos_receber WHERE data_pagamento >= '2024-01-01'
        UNION ALL
        SELECT data_pagamento, -valor FROM titulos_pagar WHERE data_pagamento >= '2024-01-01'""", con, parse_dates=["dia"])
projecao = pd.read_csv(RAIZ / "dados" / "tratados" / "projecao_13_semanas.csv", sep=";", decimal=",", encoding="utf-8-sig")

# 1. Ponte do caixa de 2025
etapas = [("Caixa em\n31/12/2024", caixa_2024), ("Resultado\ndo ano", ponte["resultado"]),
          ("Clientes\ndevendo mais", ponte["efeito_clientes"]), ("Fornecedores\nrecebendo antes", ponte["efeito_fornecedores"])]
final = sum(v for _, v in etapas)
fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
nivel = 0
for i, (nome, v) in enumerate(etapas):
    ax.bar(i, v / 1000, bottom=nivel / 1000, width=0.6, color=MARINHO if i == 0 else AZUL if v > 0 else VINHO)
    topo = max(nivel, nivel + v) / 1000
    ax.text(i, topo + 35, ("+" if i and v > 0 else "") + br(v / 1000), ha="center", fontweight="bold")
    nivel += v
    ax.plot([i + 0.3, i + 0.7], [nivel / 1000] * 2, color=APOIO, lw=1)
ax.bar(4, final / 1000, width=0.6, color=MARINHO)
ax.text(4, final / 1000 + 35, br(final / 1000), ha="center", fontweight="bold")
ax.set_xticks(range(5), [n for n, _ in etapas] + ["Caixa em\n31/12/2025"])
ax.set_ylim(0, 2250)
ax.set_ylabel("R$ mil")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: br(x)))
ax.grid(axis="x", visible=False)
salvar(fig, "A empresa deu resultado, mas o dinheiro ficou com os clientes", "01-ponte-do-caixa.png")

# 2. Saldo diário
dias = pd.date_range("2024-01-01", "2025-12-31")
saldo = (inicial + movimento.groupby("dia")["valor"].sum().reindex(dias, fill_value=0).cumsum()) / 1000
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
ax.plot(dias, saldo, color=AZUL, lw=1.6)
ax.fill_between(dias, saldo, 0, where=saldo < 0, color=VINHO, alpha=0.6, lw=0)
ax.axhline(0, color=APOIO, lw=1)
ax.axvline(pd.Timestamp("2025-02-03"), color=APOIO, lw=1, ls=":")
ax.text(pd.Timestamp("2025-02-10"), 1480, "Fev e mar de 2025:\nmudança dos prazos", color=APOIO, va="top")
pior = saldo.idxmin()
ax.annotate(f"{pior:%d/%m}: {br(saldo.min())} mil", (pior, saldo.min()), xytext=(14, -4), textcoords="offset points", va="center")
ax.set_ylim(-420, 1550)
ax.set_ylabel("Saldo em conta, R$ mil")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: br(x)))
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: matplotlib.dates.num2date(x).strftime("%m/%Y")))
salvar(fig, f"A conta ficou negativa em {(saldo < 0).sum()} dias de 2025", "02-saldo-diario.png")

# 3. Prazo de recebimento e de pagamento
rotulos = [f"{d[5:7]}/{d[2:4]}" for d in prazos["fim_do_trimestre"]]
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
for coluna, cor, nome in [("prazo_recebimento", VINHO, "Recebe em"), ("prazo_pagamento", AZUL, "Paga em")]:
    ax.plot(rotulos, prazos[coluna], color=cor, lw=2, marker="o", ms=6)
    ax.annotate(f"{nome}\n{br(prazos[coluna].iloc[-1], 1)} dias", (8, prazos[coluna].iloc[-1]), xytext=(12, 0), textcoords="offset points", va="center")
ax.fill_between(rotulos, prazos["prazo_recebimento"], prazos["prazo_pagamento"],
                where=prazos["prazo_recebimento"] > prazos["prazo_pagamento"], interpolate=True, color=VINHO, alpha=0.12, lw=0)
ax.set_ylim(0, 50)
ax.set_xlim(-0.3, 9.2)
ax.set_xlabel("Fim do trimestre")
ax.set_ylabel("Dias")
salvar(fig, "Em 2025 a empresa passou a pagar antes de receber", "03-prazos-medios.png")

# 4. Previsão das primeiras semanas
p = projecao.head(6)
fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
for desloc, coluna, cor, nome in [(-0.27, "previsto_vencimento", CINZA, "A receber, pelo vencimento"),
                                  (0, "previsto_comportamento", AZUL, "A receber, pelo comportamento"),
                                  (0.27, "contas_a_pagar", DOURADO, "Contas a pagar já lançadas")]:
    ax.bar(p["semana"] + desloc, p[coluna] / 1000, width=0.25, color=cor, label=nome)
ax.set_xticks(p["semana"], [f"Semana {s}\n{i[8:10]}/{i[5:7]}" for s, i in zip(p["semana"], p["inicio_semana"])])
ax.set_ylabel("R$ mil")
ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: br(x)))
ax.grid(axis="x", visible=False)
ax.legend(frameon=False)
falta = (p["previsto_comportamento"] - p["contas_a_pagar"]).iloc[0] / 1000
salvar(fig, f"Na 1ª semana de 2026 devem faltar R$ {br(-falta)} mil para as contas do período", "04-previsao-recebimentos.png")
print(f"Gráficos salvos em {IMAGENS}")
