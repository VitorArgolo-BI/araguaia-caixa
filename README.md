# Inadimplência e fluxo de caixa em uma distribuidora

**As vendas cresceram 14,3% em 2025, a empresa deu resultado, e mesmo assim o caixa caiu de R$ 1,14 milhão para R$ 14 mil. Esta análise mostra para onde o dinheiro foi e como trazê-lo de volta.**

Análise de dois anos do financeiro da Distribuidora Araguaia Alimentos, uma empresa fictícia de Goiânia: 160 clientes, 37,7 mil títulos a receber e 1,6 mil contas a pagar. Empresas, pessoas e dados são fictícios, e qualquer semelhança de nome é coincidência.

![Prévia da página Visão executiva do painel](imagens/painel-1-visao-executiva.png)

## O problema

A distribuidora vende bem, mas falta dinheiro para pagar as contas. As perguntas foram:

1. Se houve resultado, por que o caixa caiu?
2. Em quantos dias a empresa recebe, e em quantos ela paga?
3. Quem mudou de prazo em 2025?
4. Quem concentra a inadimplência, e quem está piorando?
5. Quanto deve entrar nas próximas semanas?

## O que os dados mostram

| Indicador | 2024 | 2025 |
| --- | ---: | ---: |
| Vendas | R$ 26,6 mi | R$ 30,4 mi |
| Resultado (vendas menos compras e despesas) | R$ 578 mil | R$ 861 mil |
| Caixa em 31/12 | R$ 1.143 mil | R$ 14 mil |
| Prazo médio de recebimento | 27,6 dias | 44,5 dias |
| Prazo médio de pagamento | 32,0 dias | 25,5 dias |
| Inadimplência (vencido há mais de 30 dias) | 2,3% | 10,7% |

- **O dinheiro ficou com os clientes.** O resultado somou R$ 861 mil, mas o valor que os clientes devem aumentou R$ 1.718 mil e o que se deve a fornecedores caiu R$ 271 mil.
- **O prazo mudou dos dois lados.** Em fevereiro, os supermercados passaram de 28 dias para parcelas de 30 e 60 dias. Em março, três fornecedores, com 43% das compras, encurtaram o prazo em 12 a 14 dias.
- **A conta ficou negativa em 93 dias de 2025.** O pior foi 10 de julho, com R$ 308 mil negativos.
- **Cinco clientes concentram 68% da inadimplência.** Eles devem R$ 289 mil dos R$ 423 mil vencidos há mais de 30 dias.
- **A empresa continuou vendendo para quem não pagava.** Foram R$ 2,1 milhões em vendas a 16 clientes que já tinham pelo menos R$ 5 mil vencidos há mais de 30 dias.

![Ponte do caixa de 2025](imagens/01-ponte-do-caixa.png)

![Prazos médios de recebimento e pagamento](imagens/03-prazos-medios.png)

![Saldo diário da conta](imagens/02-saldo-diario.png)

## O painel

São 4 páginas com a mesma identidade: a faixa azul-marinho mostra o caixa como o nível de um rio, o vinho marca perda e alerta, e o dourado destaca o caixa.

| Prazos | Inadimplência |
| --- | --- |
| ![Prévia da página Prazos](imagens/painel-2-prazos.png) | ![Prévia da página Inadimplência](imagens/painel-3-inadimplencia.png) |

![Prévia da página Previsão e ações](imagens/painel-4-previsao-e-acoes.png)

As imagens do painel são prévias do layout, montadas com os números deste projeto. Não são capturas do Power BI Desktop, onde fontes e espaçamentos podem variar um pouco.

## O que deve acontecer em janeiro

Pelo vencimento, entrariam R$ 1,8 milhão na primeira semana de 2026, somando os títulos já vencidos. Pelo comportamento de pagamento dos clientes, devem entrar R$ 706 mil, contra R$ 1.029 mil em contas. **Faltam R$ 323 mil**, e o caixa tem R$ 14 mil.

![Previsão de recebimentos](imagens/04-previsao-recebimentos.png)

A previsão foi testada no passado, usando só o que era conhecido em cada data:

| Data do teste | Erro semanal pelo vencimento | Erro semanal pelo comportamento |
| --- | ---: | ---: |
| 30/06/2025 | 34,7% | 11,1% |
| 30/09/2025 | 46,7% | 8,2% |

O erro é a soma das diferenças semanais dividida pelo total recebido em 13 semanas. Em dados reais, que são menos regulares que os simulados, ele tende a ser maior.

## Recomendações

| Ação | Efeito estimado no caixa |
| --- | --- |
| Cobrar já os 5 maiores devedores | Até R$ 289 mil vencidos há mais de 30 dias |
| Voltar os supermercados para 28 dias, ou cobrar pelo prazo maior | Cerca de R$ 817 mil, uma única vez |
| Recuperar o prazo antigo dos 3 fornecedores | Cerca de R$ 498 mil, uma única vez |
| Bloquear venda a prazo para quem deve há mais de 30 dias | Evita aumentar a exposição, que foi de R$ 2,1 mi em vendas em 2025 |
| Atualizar a previsão toda semana | Mostra a falta de caixa antes de ela acontecer |

As estimativas supõem o mesmo volume de vendas e compras de 2025. O prazo maior pode ter ajudado a vender: os supermercados cresceram 16,8%, e os outros segmentos, 12,3%. Por isso a mudança deve ser negociada cliente a cliente.

## Como o projeto foi feito

1. **Limpeza (Power Query e Python):** 160 linhas repetidas em títulos a receber e 14 em contas a pagar, 146 títulos cancelados, datas em dois formatos, valores gravados como texto e 9 pagamentos com o ano 2015 no lugar de 2025.
2. **Conferência com o banco:** o caixa calculado pelos títulos bate com o extrato no fim dos 24 meses. Foi essa conferência que confirmou a correção das 9 datas.
3. **Consultas (SQL):** 8 perguntas de negócio em SQLite, com CTE, LAG, ROW_NUMBER, soma acumulada e consulta recursiva.
4. **Previsão (Python):** chance de pagamento por dia de atraso, calculada para três grupos de clientes.
5. **Modelo e painel (Power BI):** 2 tabelas fato principais, com relacionamentos ativos e inativos para as datas, 76 medidas DAX e 4 páginas.

As decisões de tratamento estão comentadas em [`scripts/montar_sqlite.py`](scripts/montar_sqlite.py) e nas etapas do Power Query.

Uso IA como apoio para trazer eficiência, conferência e automatização para as minhas atividades na construção do código e do painel.

## Estrutura

```text
dados/brutos/    5 CSVs como saíram do sistema, com os problemas de qualidade
dados/tratados/  previsão de 13 semanas e teste da previsão
dados/           banco SQLite já tratado
sql/             8 consultas, uma por pergunta de negócio
powerbi/         projeto do Power BI (.pbip), com modelo e relatório em texto
scripts/         geração da base, limpeza, previsão, gráficos, identidade visual e conferência
docs/            números de conferência entre SQL e Power BI
imagens/         prévias do painel e gráficos deste README
```

## Como abrir o painel

1. Instale a versão atual do [Power BI Desktop](https://www.microsoft.com/pt-br/power-platform/products/power-bi/desktop).
2. Baixe o repositório em **Code > Download ZIP** e extraia em uma pasta de caminho curto, como `C:\Projetos`.
3. Abra `powerbi/AraguaiaAlimentos.pbip`. O painel abre sem dados, porque o formato `.pbip` guarda só o modelo e o relatório.
4. Clique em **Atualizar**. Se o Power BI pedir credenciais, escolha **Anônimo**. Se pedir o nível de privacidade, escolha **Público**.
5. Para guardar uma cópia com os dados, use **Arquivo > Salvar como** e escolha `.pbix`.

Os dados vêm deste repositório. Para usar os arquivos do computador, troque o parâmetro `FonteDados` pelo caminho da pasta `dados\`, com a barra no final.

## Como reproduzir

```bash
pip install -r requirements.txt
python scripts/gerar_dados.py
python scripts/montar_sqlite.py
python scripts/prever_recebimentos.py
python scripts/gerar_graficos.py
python scripts/conferir_numeros.py
```

## Autor

Vitor Argolo, em transição da área administrativa para análise de dados. [GitHub](https://github.com/VitorArgolo-BI)
