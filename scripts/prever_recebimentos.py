"""
Prevê quando a carteira em aberto vai virar dinheiro, semana a semana, por 13 semanas.

Pelo vencimento, todo título entraria no caixa no dia combinado. Aqui a previsão
usa o comportamento de cada grupo de clientes nos últimos 180 dias:

1. Os clientes são separados pelo atraso médio recente: até 5 dias, de 5 a 20 e acima de 20.
2. Para cada dia de atraso, calcula-se a chance de pagamento: de cada R$ 100 ainda
   em aberto naquele dia de atraso, quanto foi pago nele.
3. Essas chances são aplicadas aos títulos em aberto, a partir do atraso de cada um hoje.

O método é testado no passado: a previsão é refeita como se fosse 30/06/2025 e
30/09/2025, só com dados conhecidos até a data, e comparada com o que entrou.

Só considera títulos já emitidos. Vendas futuras não entram na conta.

Como rodar, depois de montar_sqlite.py:
    python scripts/prever_recebimentos.py
"""

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SEMANAS, JANELA, MAX_ATRASO = 13, 180, 400
DATAS = ["data_emissao", "data_vencimento", "data_pagamento"]
GRUPOS = ["Até 5 dias", "De 5 a 20 dias", "Acima de 20 dias"]


def foto_da_carteira(titulos, corte):
    """Devolve os títulos como eram vistos no dia do corte, sem usar informação do futuro."""
    t = titulos[titulos["data_emissao"] <= corte].copy()
    t["pago"] = t["data_pagamento"] <= corte
    fim = t["data_pagamento"].where(t["pago"], corte)
    t["atraso"] = (fim - t["data_vencimento"]).dt.days
    return t


def prever(titulos, corte):
    """Valor previsto por semana, pelo vencimento e pelo comportamento."""
    t = foto_da_carteira(titulos, corte)
    recentes = t[(t["data_vencimento"] <= corte) & (t["data_vencimento"] > corte - pd.Timedelta(days=JANELA))]
    soma = recentes.assign(peso=recentes["atraso"].clip(lower=0) * recentes["valor"]).groupby("cod_cliente")[["peso", "valor"]].sum()
    grupo = pd.cut(soma["peso"] / soma["valor"], [-1, 5, 20, np.inf], labels=GRUPOS).astype(str)

    aberto = t[~t["pago"]].copy()
    aberto["grupo"] = aberto["cod_cliente"].map(grupo).fillna(GRUPOS[0])
    por_dia = np.zeros(SEMANAS * 7 + 1)
    for nome, carteira in aberto.groupby("grupo"):
        base = recentes[recentes["cod_cliente"].map(grupo) == nome]
        atraso, valor, pago = base["atraso"].to_numpy(), base["valor"].to_numpy(), base["pago"].to_numpy()
        chance = np.zeros(MAX_ATRASO + SEMANAS * 7 + 2)
        for k in range(JANELA):
            em_aberto = valor[atraso >= k].sum()
            if em_aberto > 0:
                chance[k] = valor[(atraso == k) & pago].sum() / em_aberto
        for venc, v in zip(carteira["data_vencimento"], carteira["valor"]):
            restante = v
            for dia in range(1, SEMANAS * 7 + 1):
                k = (corte - venc).days + dia
                if 0 <= k < len(chance):
                    por_dia[dia] += restante * chance[k]
                    restante *= 1 - chance[k]
    comportamento = por_dia[1:].reshape(SEMANAS, 7).sum(axis=1)

    # Pelo vencimento: o que já venceu entraria na primeira semana
    semana = ((aberto["data_vencimento"] - corte).dt.days.clip(lower=1) - 1) // 7
    vencimento = aberto.groupby(semana)["valor"].sum().reindex(range(SEMANAS), fill_value=0).to_numpy()
    return aberto, vencimento, comportamento


def recebido(aberto, titulos, corte):
    """O que de fato entrou, por semana, dos títulos que estavam em aberto no corte."""
    dias = (titulos.loc[aberto.index, "data_pagamento"] - corte).dt.days
    return aberto["valor"].groupby((dias - 1) // 7).sum().reindex(range(SEMANAS), fill_value=0).to_numpy()


if __name__ == "__main__":
    with sqlite3.connect(RAIZ / "dados" / "araguaia.db") as con:
        rec = pd.read_sql("SELECT * FROM titulos_receber", con, parse_dates=DATAS)
        pag = pd.read_sql("SELECT * FROM titulos_pagar", con, parse_dates=DATAS)

    # Teste no passado
    testes = []
    for corte in pd.to_datetime(["2025-06-30", "2025-09-30"]):
        aberto, venc, comp = prever(rec, corte)
        real = recebido(aberto, rec, corte)
        for i in range(SEMANAS):
            testes.append([corte.date(), i + 1, venc[i], comp[i], real[i]])
    teste = pd.DataFrame(testes, columns=["corte", "semana", "previsto_vencimento", "previsto_comportamento", "recebido"])

    # Projeção a partir da data-base
    corte = pd.Timestamp("2025-12-31")
    aberto, venc, comp = prever(rec, corte)
    dias = (pag.loc[pag["data_pagamento"].isna(), "data_vencimento"] - corte).dt.days
    compromissos = pag.loc[dias.index, "valor"].groupby((dias - 1) // 7).sum().reindex(range(SEMANAS), fill_value=0)
    projecao = pd.DataFrame({
        "semana": range(1, SEMANAS + 1),
        "inicio_semana": [(corte + pd.Timedelta(days=7 * i + 1)).strftime("%Y-%m-%d") for i in range(SEMANAS)],
        "previsto_vencimento": venc, "previsto_comportamento": comp, "contas_a_pagar": compromissos.to_numpy()})

    destino = RAIZ / "dados" / "tratados"
    destino.mkdir(exist_ok=True)
    for nome, tabela in [("projecao_13_semanas", projecao), ("teste_da_previsao", teste)]:
        tabela.round(2).to_csv(destino / f"{nome}.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig", lineterminator="\n")

    for data, g in teste.groupby("corte"):
        for metodo in ["previsto_vencimento", "previsto_comportamento"]:
            erro = (g[metodo] - g["recebido"]).abs().sum() / g["recebido"].sum()
            print(f"{data} {metodo}: erro semanal de {100 * erro:.1f}%, total previsto {g[metodo].sum():,.0f}, recebido {g['recebido'].sum():,.0f}")
    print(projecao.round(0).to_string(index=False))
