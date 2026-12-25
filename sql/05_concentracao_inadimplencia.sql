-- Pergunta: quantos clientes concentram a inadimplência (títulos vencidos há mais de 30 dias)?
-- ROW_NUMBER dá a posição de cada cliente e SUM OVER calcula o percentual acumulado.
WITH inadimplente AS (
    SELECT
        t.cod_cliente,
        SUM(t.valor)                                                       AS vencido_30,
        MAX(julianday('2025-12-31') - julianday(t.data_vencimento))        AS maior_atraso
    FROM titulos_receber AS t
    WHERE t.data_pagamento IS NULL
      AND t.data_vencimento < date('2025-12-31', '-30 days')
    GROUP BY t.cod_cliente
)
SELECT
    ROW_NUMBER() OVER (ORDER BY i.vencido_30 DESC)                         AS posicao,
    c.nome_cliente,
    c.segmento,
    ROUND(i.vencido_30, 2)                                                 AS vencido_mais_30_dias,
    CAST(i.maior_atraso AS INTEGER)                                        AS maior_atraso_dias,
    ROUND(100.0 * SUM(i.vencido_30) OVER (ORDER BY i.vencido_30 DESC)
        / SUM(i.vencido_30) OVER (), 1)                                    AS acumulado_pct
FROM inadimplente AS i
JOIN clientes     AS c ON c.cod_cliente = i.cod_cliente
ORDER BY posicao;
