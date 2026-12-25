-- Pergunta: quanto a empresa vendeu em 2025 para quem já estava inadimplente no dia da venda?
-- Critério: na data da nota, o cliente tinha pelo menos R$ 5 mil vencidos há mais de 30 dias.
WITH venda AS (
    SELECT cod_cliente, data_emissao, SUM(valor) AS valor
    FROM titulos_receber
    WHERE data_emissao BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY cod_cliente, data_emissao
),
com_situacao AS (
    SELECT
        v.*,
        (SELECT SUM(t.valor)
         FROM titulos_receber AS t
         WHERE t.cod_cliente = v.cod_cliente
           AND t.data_vencimento < date(v.data_emissao, '-30 days')
           AND (t.data_pagamento IS NULL OR t.data_pagamento > v.data_emissao)) AS vencido_na_data
    FROM venda AS v
)
SELECT
    c.nome_cliente,
    c.segmento,
    c.limite_credito,
    MIN(s.data_emissao)              AS primeira_venda_com_atraso,
    ROUND(SUM(s.valor), 2)           AS vendido_com_atraso,
    ROUND(SUM(SUM(s.valor)) OVER (), 2) AS total_geral
FROM com_situacao AS s
JOIN clientes     AS c ON c.cod_cliente = s.cod_cliente
WHERE s.vencido_na_data >= 5000
GROUP BY c.cod_cliente, c.nome_cliente, c.segmento, c.limite_credito
ORDER BY vendido_com_atraso DESC;
