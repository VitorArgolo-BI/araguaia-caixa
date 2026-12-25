-- Pergunta: quais clientes atrasam cada vez mais e merecem contato antes de virarem perda?
-- Atraso médio por trimestre de vencimento, ponderado pelo valor. Título em aberto conta o atraso até 31/12/2025.
-- LAG(atraso, 1) é o trimestre anterior e LAG(atraso, 2) é o retrasado.
WITH por_trimestre AS (
    SELECT
        cod_cliente,
        strftime('%Y', data_vencimento) || '-T' || ((strftime('%m', data_vencimento) + 2) / 3) AS trimestre,
        SUM(valor * (julianday(COALESCE(data_pagamento, '2025-12-31')) - julianday(data_vencimento))) / SUM(valor) AS atraso,
        SUM(valor) AS vencimentos
    FROM titulos_receber
    WHERE data_vencimento >= '2025-01-01'
      AND data_vencimento <  '2025-12-31'
    GROUP BY cod_cliente, trimestre
),
comparado AS (
    SELECT
        *,
        LAG(atraso, 1) OVER (PARTITION BY cod_cliente ORDER BY trimestre) AS atraso_t2,
        LAG(atraso, 2) OVER (PARTITION BY cod_cliente ORDER BY trimestre) AS atraso_t1
    FROM por_trimestre
    WHERE trimestre <= '2025-T3'   -- o T4 ainda tem muitos títulos recentes, com atraso incompleto
)
SELECT
    c.nome_cliente,
    c.segmento,
    ROUND(p.atraso_t1, 1)    AS atraso_t1,
    ROUND(p.atraso_t2, 1)    AS atraso_t2,
    ROUND(p.atraso, 1)       AS atraso_t3,
    ROUND(p.vencimentos, 2)  AS vencimentos_t3
FROM comparado AS p
JOIN clientes  AS c ON c.cod_cliente = p.cod_cliente
WHERE p.trimestre = '2025-T3'
  AND p.atraso    > p.atraso_t2
  AND p.atraso_t2 > p.atraso_t1
  AND p.atraso    > 15
ORDER BY p.vencimentos DESC;
