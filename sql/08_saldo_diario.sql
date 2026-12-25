-- Pergunta: em quantos dias a conta ficou negativa, e quando foi o pior momento?
-- Soma acumulada de entradas e saídas a partir do saldo de 31/12/2023. LAG traz o saldo do mês anterior.
-- A coluna diferenca_banco compara o saldo calculado com o extrato e deve dar zero.
WITH RECURSIVE dias (dia) AS (
    SELECT '2024-01-01'
    UNION ALL
    SELECT date(dia, '+1 day') FROM dias WHERE dia < '2025-12-31'
),
movimento AS (
    SELECT data_pagamento AS dia, valor  FROM titulos_receber WHERE data_pagamento >= '2024-01-01'
    UNION ALL
    SELECT data_pagamento,        -valor FROM titulos_pagar   WHERE data_pagamento >= '2024-01-01'
),
fluxo AS (
    SELECT d.dia, COALESCE(SUM(m.valor), 0) AS fluxo
    FROM dias AS d
    LEFT JOIN movimento AS m ON m.dia = d.dia
    GROUP BY d.dia
),
diario AS (
    SELECT
        dia,
        strftime('%Y-%m', dia) AS mes,
        (SELECT saldo FROM saldos_bancarios WHERE data_saldo = '2023-12-31')
            + SUM(fluxo) OVER (ORDER BY dia) AS saldo
    FROM fluxo
),
mensal AS (
    SELECT
        mes,
        SUM(CASE WHEN saldo < 0 THEN 1 ELSE 0 END)                          AS dias_negativos,
        MIN(saldo)                                                          AS menor_saldo,
        SUM(CASE WHEN dia = date(mes || '-01', '+1 month', '-1 day') THEN saldo END) AS saldo_final
    FROM diario
    GROUP BY mes
)
SELECT
    m.mes,
    m.dias_negativos,
    ROUND(m.menor_saldo, 2)                                                 AS menor_saldo,
    ROUND(m.saldo_final, 2)                                                 AS saldo_final,
    ROUND(m.saldo_final - LAG(m.saldo_final) OVER (ORDER BY m.mes), 2)      AS variacao_no_mes,
    ROUND(ABS(m.saldo_final - b.saldo), 2)                                  AS diferenca_banco
FROM mensal           AS m
JOIN saldos_bancarios AS b ON strftime('%Y-%m', b.data_saldo) = m.mes
ORDER BY m.mes;
