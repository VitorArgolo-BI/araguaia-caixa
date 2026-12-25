"""
Gera a base fictícia do projeto: Distribuidora Araguaia Alimentos (Goiânia).

Cria 5 arquivos CSV (separador ";" e decimal ",", padrão brasileiro) em
dados/brutos: clientes, fornecedores, titulos_receber, titulos_pagar e
saldos_bancarios.

A base simula uma exportação do sistema financeiro em 31/12/2025. Ela traz
prazos de venda e de compra que mudam em 2025, clientes que passam a atrasar
e os problemas de qualidade tratados na etapa de limpeza.

Como rodar, dentro da pasta do projeto:
    pip install -r requirements.txt
    python scripts/gerar_dados.py

A semente aleatória é fixa (SEED), então o resultado é sempre o mesmo.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 5
rng = np.random.default_rng(SEED)

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "brutos"
SAIDA.mkdir(parents=True, exist_ok=True)

INICIO = pd.Timestamp("2023-09-01")      # primeiros títulos da exportação
INICIO_CAIXA = pd.Timestamp("2024-01-01")
DATA_BASE = pd.Timestamp("2025-12-31")   # dia da exportação
SALDO_INICIAL = 412_350.27               # saldo bancário em 31/12/2023

FERIADOS = pd.to_datetime([
    "2023-09-07", "2023-10-12", "2023-11-02", "2023-11-15", "2023-12-25",
    "2024-01-01", "2024-02-12", "2024-02-13", "2024-03-29", "2024-05-01", "2024-05-30", "2024-11-15",
    "2024-11-20", "2024-12-25", "2025-01-01", "2025-03-03", "2025-03-04", "2025-04-18", "2025-04-21",
    "2025-05-01", "2025-06-19", "2025-11-20", "2025-12-25", "2026-01-01", "2026-02-16", "2026-02-17",
    "2026-04-03", "2026-04-21", "2026-05-01", "2026-06-04"])
UTEIS = pd.bdate_range("2023-08-01", "2026-12-31").difference(FERIADOS)


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------
def dia_util(data):
    """Devolve a própria data ou, se cair em fim de semana ou feriado, o próximo dia útil."""
    return UTEIS[UTEIS.searchsorted(pd.Timestamp(data).normalize())]


def cnpj_valido(base12):
    """Calcula os 2 dígitos verificadores e devolve o CNPJ formatado."""

    def digito(numeros, pesos):
        resto = sum(int(n) * p for n, p in zip(numeros, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = digito(base12, p1)
    d2 = digito(base12 + d1, [6] + p1)
    s = base12 + d1 + d2
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"


def novo_cnpj(i):
    # Raízes acima de 90 milhões: formato válido, em uma faixa alta para não repetir CNPJ de empresa real
    return cnpj_valido(f"{90_000_000 + i * 37_213 + 1_417:08d}0001")


# ---------------------------------------------------------------------------
# Clientes
# ---------------------------------------------------------------------------
# segmento: (quantidade, participação nas vendas, valor médio da nota, prefixos)
SEGMENTOS = {
    "Supermercado": (30, 0.46, 6200, ["Supermercado", "Rede"]),
    "Mercearia": (55, 0.18, 950, ["Mercearia", "Empório"]),
    "Restaurante": (40, 0.15, 1150, ["Restaurante", "Churrascaria"]),
    "Padaria": (25, 0.09, 850, ["Padaria", "Panificadora"]),
    "Cozinha Industrial": (10, 0.12, 5200, ["Refeições Coletivas", "Cozinha Industrial"]),
}
NOMES = ["Boa Colheita", "Dona Lourdes", "Três Irmãos", "Ipê Amarelo", "Serra Dourada", "Bom Preço do Bairro", "Pequi Bravo",
         "Sol do Cerrado", "Vereda", "Buriti Alto", "Família Rezende", "Santa Luzia", "Vila Rosa", "Campo Limpo", "Lua Nova",
         "Beira Rio", "Flor de Goiás", "Sabor da Roça", "Estrela do Sul", "Jatobá", "Recanto", "Nova Esperança", "Bom Jesus",
         "Alvorada", "Central do Bairro", "Tia Neném", "São Benedito", "Monte Verde", "Primavera", "Bela Vista", "Aroeira", "Mangabeira"]
CIDADES = ["Goiânia"] * 9 + ["Aparecida de Goiânia"] * 5 + ["Anápolis"] * 3 + ["Trindade", "Senador Canedo", "Inhumas", "Goianira", "Nerópolis", "Hidrolândia"]

linhas, usados = [], set()
for segmento, (qtd, part, ticket, prefixos) in SEGMENTOS.items():
    pesos = rng.lognormal(0, 0.55, qtd)
    pesos = pesos / pesos.sum() * part
    for peso in pesos:
        while (nome := f"{rng.choice(prefixos)} {rng.choice(NOMES)}") in usados:
            pass
        usados.add(nome)
        linhas.append([nome, segmento, rng.choice(CIDADES), peso, ticket * rng.uniform(0.8, 1.2)])
cli = pd.DataFrame(linhas, columns=["nome_cliente", "segmento", "cidade", "peso", "ticket"])
cli["cod_cliente"] = [f"C{i:03d}" for i in range(1, len(cli) + 1)]
cli["cnpj"] = [novo_cnpj(i) for i in range(1, len(cli) + 1)]
cli["data_cadastro"] = pd.to_datetime("2012-01-01") + pd.to_timedelta(rng.integers(0, 4200, len(cli)), unit="D")
cli["limite_credito"] = (cli["peso"] * 2_450_000 * rng.uniform(1.6, 2.4, len(cli)) / 1000).round().clip(lower=2) * 1000

# Perfil de pagamento: atraso típico em dias. O perfil "piora" começa normal e atrasa cada vez mais em 2025.
cli["perfil"] = rng.choice(["pontual", "leve", "lento"], len(cli), p=[0.70, 0.22, 0.08])
cli["atraso"] = np.select([cli["perfil"] == "pontual", cli["perfil"] == "leve"],
                          [rng.uniform(0, 1.5, len(cli)), rng.uniform(3, 8, len(cli))], rng.uniform(12, 22, len(cli)))


def escolher(segmento, qtd):
    """Sorteia clientes de porte médio a grande do segmento."""
    d = cli[cli["segmento"] == segmento].sort_values("peso", ascending=False)
    return rng.choice(d.index[1:max(qtd * 3, 6)], qtd, replace=False)


piora = np.concatenate([escolher("Supermercado", 4), escolher("Restaurante", 6), escolher("Mercearia", 2)])
cli.loc[piora, "perfil"] = "piora"
cli.loc[piora, "atraso"] = rng.uniform(2, 6, len(piora))
fim_atraso = pd.Series(rng.uniform(48, 95, len(piora)), index=piora)   # atraso típico no fim de 2025

# ---------------------------------------------------------------------------
# Títulos a receber
# ---------------------------------------------------------------------------
SAZONAL = {1: .92, 2: .93, 3: .98, 4: .99, 5: 1.0, 6: 1.01, 7: 1.0, 8: 1.0, 9: 1.0, 10: 1.02, 11: 1.06, 12: 1.13}
VENDA_MES = {2023: 2_090_000, 2024: 2_220_000, 2025: 2_500_000}
PRAZO = {"Supermercado": [28], "Mercearia": [14], "Restaurante": [21], "Padaria": [14], "Cozinha Industrial": [30]}
PRAZO_NOVO = [30, 60]                                 # supermercados, a partir da mudança comercial
MUDANCA_PRAZO = pd.Timestamp("2025-02-03")

titulos, nota = [], 41_200
for mes in pd.period_range(INICIO, DATA_BASE, freq="M"):
    dias = UTEIS[(UTEIS >= mes.start_time) & (UTEIS <= mes.end_time)]
    dias = dias[dias <= DATA_BASE]
    venda = VENDA_MES[mes.year] * SAZONAL[mes.month] * (1 + 0.004 * (mes.month - 6.5))
    notas_mes = []
    for i, c in cli.iterrows():
        n = rng.poisson(venda * c.peso / c.ticket)
        for _ in range(n):
            notas_mes.append((rng.choice(dias), i, round(c.ticket * rng.lognormal(-0.06, 0.35), 2)))
    for emissao, i, valor in sorted(notas_mes, key=lambda x: x[0]):
        emissao, c = pd.Timestamp(emissao), cli.loc[i]
        nota += 1
        prazos = PRAZO_NOVO if c.segmento == "Supermercado" and emissao >= MUDANCA_PRAZO else PRAZO[c.segmento]
        partes = [round(valor / len(prazos), 2)] * len(prazos)
        partes[-1] = round(valor - sum(partes[:-1]), 2)
        for parcela, (dias_prazo, v) in enumerate(zip(prazos, partes), 1):
            venc = dia_util(emissao + pd.Timedelta(days=dias_prazo))
            tipico = c.atraso
            if c.perfil == "piora" and venc > pd.Timestamp("2025-01-31"):
                avanco = min((venc - pd.Timestamp("2025-01-31")).days / 330, 1)
                tipico = c.atraso + (fim_atraso[i] - c.atraso) * avanco
            pontual = rng.random() < {"pontual": 0.88, "leve": 0.35, "lento": 0.10, "piora": 0.62 if tipico < 8 else 0.04}[c.perfil]
            atraso = 0 if pontual else int(round(rng.gamma(4, max(tipico, 3) / 4)))
            pagto = dia_util(venc + pd.Timedelta(days=atraso))
            if rng.random() < 0.003 and c.ticket < 1500:   # perda eventual, em clientes de nota pequena
                pagto = pd.NaT
            titulos.append([nota, parcela, c.cod_cliente, emissao, venc, pagto if pd.notna(pagto) and pagto <= DATA_BASE else pd.NaT, v, "Emitido"])
rec = pd.DataFrame(titulos, columns=["nota_fiscal", "parcela", "cod_cliente", "data_emissao", "data_vencimento", "data_pagamento", "valor", "situacao"])
rec["forma_pagamento"] = np.where(rng.random(len(rec)) < 0.82, "Boleto", "PIX")

# ---------------------------------------------------------------------------
# Fornecedores
# ---------------------------------------------------------------------------
forn = pd.DataFrame([
    ["Cerealista Vale do Araguaia", "Mercadorias", "Rio Verde", .17, 35, 21],
    ["Óleos Planalto Verde", "Mercadorias", "Itumbiara", .14, 35, 21],
    ["Laticínios Serra Azul", "Mercadorias", "Piracanjuba", .12, 30, 18],
    ["Moinho Boa Safra", "Mercadorias", "Anápolis", .10, 30, 30],
    ["Açúcar Rio dos Bois", "Mercadorias", "Goianésia", .09, 28, 28],
    ["Frigorífico Campo Largo de Goiás", "Mercadorias", "Goiânia", .09, 21, 21],
    ["Conservas do Meia Ponte", "Mercadorias", "Nerópolis", .08, 35, 35],
    ["Café Alto da Serra", "Mercadorias", "Goiânia", .07, 30, 30],
    ["Massas Bela Mesa", "Mercadorias", "Aparecida de Goiânia", .07, 30, 30],
    ["Bebidas Fonte Clara", "Mercadorias", "Anápolis", .07, 28, 28],
    ["Folha de Pagamento", "Folha e Encargos", "Goiânia", 0, 0, 0],
    ["Transportes Rota Centro", "Frete", "Goiânia", 0, 15, 15],
    ["Tributos sobre Vendas", "Impostos", "Goiânia", 0, 20, 20],
    ["Galpão Logístico Santa Rita", "Ocupação e Energia", "Aparecida de Goiânia", 0, 10, 10],
    ["Serviços Administrativos Integra", "Administrativo", "Goiânia", 0, 15, 15],
    ["Banco Conta Garantida", "Juros Bancários", "Goiânia", 0, 0, 0],
    ["Sócios", "Distribuição de Lucros", "Goiânia", 0, 0, 0],
], columns=["nome_fornecedor", "categoria", "cidade", "peso", "prazo_antigo", "prazo_novo"])
forn["cod_fornecedor"] = [f"F{i:02d}" for i in range(1, len(forn) + 1)]
forn["cnpj"] = [novo_cnpj(500 + i) if cat not in ("Folha e Encargos", "Impostos", "Distribuição de Lucros") else ""
                for i, cat in enumerate(forn["categoria"])]
cod = forn.set_index("nome_fornecedor")["cod_fornecedor"]
MUDANCA_FORNECEDOR = pd.Timestamp("2025-03-03")

# ---------------------------------------------------------------------------
# Títulos a pagar
# ---------------------------------------------------------------------------
vendas_mes = rec.groupby(rec["data_emissao"].dt.to_period("M"))["valor"].sum()
pagar, doc = [], 7_300


def lancar(codigo, emissao, vencimento, valor):
    """A empresa paga em dia: o pagamento sai no vencimento, se já passou da data-base."""
    global doc
    doc += 1
    venc = dia_util(vencimento)
    pagar.append([doc, codigo, dia_util(emissao), venc, venc if venc <= DATA_BASE else pd.NaT, round(valor, 2)])


for mes, venda in vendas_mes.items():
    dias = UTEIS[(UTEIS >= mes.start_time) & (UTEIS <= mes.end_time)]
    primeiro, ultimo = mes.start_time, dias[-1]
    for f in forn[forn["peso"] > 0].itertuples():
        n = int(rng.integers(4, 7))
        partes = rng.dirichlet([12] * n) * venda * 0.843 * f.peso * rng.uniform(0.97, 1.03)
        for emissao, valor in zip(rng.choice(dias, n, replace=False), partes):
            emissao = pd.Timestamp(emissao)
            prazo = f.prazo_novo if emissao >= MUDANCA_FORNECEDOR else f.prazo_antigo
            lancar(f.cod_fornecedor, emissao, emissao + pd.Timedelta(days=prazo), valor)
    reajuste = 1.05 ** (mes.year - 2024)
    lancar(cod["Folha de Pagamento"], ultimo, ultimo + pd.Timedelta(days=5), 104_000 * reajuste * (1.75 if mes.month == 12 else 1))
    for quinzena in (primeiro + pd.Timedelta(days=14), ultimo):
        lancar(cod["Transportes Rota Centro"], quinzena, quinzena + pd.Timedelta(days=15), venda * 0.026 / 2 * rng.uniform(0.95, 1.05))
    lancar(cod["Tributos sobre Vendas"], ultimo, ultimo + pd.Timedelta(days=20), venda * 0.021)
    lancar(cod["Galpão Logístico Santa Rita"], primeiro, primeiro + pd.Timedelta(days=9), 31_000 * reajuste * rng.uniform(0.97, 1.03))
    lancar(cod["Serviços Administrativos Integra"], primeiro, primeiro + pd.Timedelta(days=14), 19_000 * reajuste * rng.uniform(0.95, 1.05))
    if mes.month in (6, 12) and mes.start_time >= INICIO_CAIXA:
        lancar(cod["Sócios"], primeiro + pd.Timedelta(days=19), primeiro + pd.Timedelta(days=19), 230_000)

# Caixa dia a dia. Saldo negativo é uso da conta garantida, com juros de 2,2% ao mês sobre o saldo devedor médio.
entradas = rec.groupby("data_pagamento")["valor"].sum()
saldo, saldos = SALDO_INICIAL, [[pd.Timestamp("2023-12-31"), SALDO_INICIAL]]
for mes in pd.period_range(INICIO_CAIXA, DATA_BASE, freq="M"):
    pg = pd.DataFrame(pagar, columns=["doc", "cod", "emissao", "venc", "pagto", "valor"])
    dias = pd.date_range(mes.start_time, mes.end_time.normalize())
    fluxo = entradas.reindex(dias, fill_value=0) - pg.groupby("pagto")["valor"].sum().reindex(dias, fill_value=0)
    diario = saldo + fluxo.cumsum()
    saldo = round(float(diario.iloc[-1]), 2)
    saldos.append([dias[-1], saldo])
    juros = 0.022 * -diario.clip(upper=0).mean()
    if juros > 1:
        lancar(cod["Banco Conta Garantida"], dias[-1] + pd.Timedelta(days=1), dias[-1] + pd.Timedelta(days=1), juros)
pag = pd.DataFrame(pagar, columns=["documento", "cod_fornecedor", "data_emissao", "data_vencimento", "data_pagamento", "valor"])
pag = pag[pag["data_emissao"] <= DATA_BASE].sort_values(["data_emissao", "documento"])

# ---------------------------------------------------------------------------
# Problemas de qualidade, como em uma exportação real
# ---------------------------------------------------------------------------
# Notas canceladas continuam na exportação, sem pagamento
notas = rec["nota_fiscal"].unique()
extras = rec[rec["nota_fiscal"].isin(rng.choice(notas, 140, replace=False))].copy()
mapa = {n: nota + k for k, n in enumerate(extras["nota_fiscal"].unique(), 1)}
extras["nota_fiscal"] = extras["nota_fiscal"].map(mapa)
extras["data_pagamento"], extras["situacao"] = pd.NaT, "Cancelado"
rec = pd.concat([rec, extras]).sort_values(["data_emissao", "nota_fiscal", "parcela"]).reset_index(drop=True)
rec.insert(0, "id_titulo", range(500_001, 500_001 + len(rec)))

rec_txt = rec.copy()
for col in ["data_emissao", "data_vencimento", "data_pagamento"]:
    rec_txt[col] = rec[col].dt.strftime("%Y-%m-%d").fillna("")
# 1. Ano do pagamento digitado como 2015 em 9 baixas de 2025
erro = rng.choice(rec.index[rec["data_pagamento"].dt.year == 2025], 9, replace=False)
rec_txt.loc[erro, "data_pagamento"] = rec_txt.loc[erro, "data_pagamento"].str.replace("2025", "2015")
# 2. Parte das linhas com datas em dd/mm/aaaa
troca = rng.random(len(rec)) < 0.18
for col in ["data_emissao", "data_vencimento", "data_pagamento"]:
    rec_txt.loc[troca, col] = rec_txt.loc[troca, col].str.replace(r"(\d{4})-(\d{2})-(\d{2})", r"\3/\2/\1", regex=True)
# 3. Valores como texto, com "R$ " e ponto de milhar
rec_txt["valor"] = rec["valor"].map(lambda x: f"{x:.2f}".replace(".", ","))
moeda = rng.random(len(rec)) < 0.03
rec_txt.loc[moeda, "valor"] = rec.loc[moeda, "valor"].map(lambda x: "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
# 4. Código do cliente com espaço ou em minúsculas
sujo = rng.random(len(rec))
rec_txt.loc[sujo < 0.012, "cod_cliente"] += " "
rec_txt.loc[sujo > 0.990, "cod_cliente"] = rec_txt["cod_cliente"].str.lower()
# 5. Linhas repetidas
rec_txt = pd.concat([rec_txt, rec_txt.sample(160, random_state=SEED)]).sort_values("id_titulo", kind="stable")

pag_txt = pag.copy()
for col in ["data_emissao", "data_vencimento", "data_pagamento"]:
    pag_txt[col] = pag[col].dt.strftime("%Y-%m-%d").fillna("")
pag_txt["valor"] = pag["valor"].map(lambda x: f"{x:.2f}".replace(".", ","))
pag_txt = pd.concat([pag_txt, pag_txt.sample(14, random_state=SEED)]).sort_values("documento", kind="stable")

cli_txt = cli[["cod_cliente", "nome_cliente", "cnpj", "segmento", "cidade", "data_cadastro", "limite_credito"]].copy()
cli_txt.insert(5, "uf", "GO")
cli_txt["data_cadastro"] = cli["data_cadastro"].dt.strftime("%Y-%m-%d")
cli_txt["limite_credito"] = cli["limite_credito"].astype(int).astype(str)
cli_txt.loc[rng.choice(cli.index[cli["perfil"] == "pontual"], 5, replace=False), "limite_credito"] = ""
s = cli_txt["segmento"]
cli_txt.loc[s[s == "Supermercado"].index[::6], "segmento"] = "SUPERMERCADO"
cli_txt.loc[s[s == "Restaurante"].index[::9], "segmento"] = "Restaurantes"
cli_txt.loc[cli_txt[cli_txt["cidade"] == "Goiânia"].index[::8], "cidade"] = "Goiania"
sem_mascara = rng.choice(cli.index, 20, replace=False)
cli_txt.loc[sem_mascara, "cnpj"] = cli_txt.loc[sem_mascara, "cnpj"].str.replace(r"\D", "", regex=True)

forn_txt = forn[["cod_fornecedor", "nome_fornecedor", "cnpj", "categoria", "cidade"]]
sal_txt = pd.DataFrame(saldos, columns=["data_saldo", "saldo"])
sal_txt["data_saldo"] = sal_txt["data_saldo"].dt.strftime("%Y-%m-%d")
sal_txt["saldo"] = sal_txt["saldo"].map(lambda x: f"{x:.2f}".replace(".", ","))

for nome, tabela in [("clientes", cli_txt), ("fornecedores", forn_txt), ("titulos_receber", rec_txt),
                     ("titulos_pagar", pag_txt), ("saldos_bancarios", sal_txt)]:
    tabela.to_csv(SAIDA / f"{nome}.csv", sep=";", index=False, encoding="utf-8-sig", lineterminator="\n")
    print(f"{nome}.csv: {len(tabela):,} linhas")
