-- Pergunta: quanto da carteira está vencido, e há quanto tempo?
-- Aging: separa os títulos em aberto por faixa de atraso, comparando dezembro de 2024 e de 2025.
WITH datas (data_base) AS (
    VALUES ('2024-12-31'), ('2025-12-31')
),
aberto AS (
    SELECT
        d.data_base,
        t.valor,
        julianday(d.data_base) - julianday(t.data_vencimento) AS dias_atraso
    FROM datas AS d
    JOIN titulos_receber AS t
      ON t.data_emissao <= d.data_base
     AND (t.data_pagamento IS NULL OR t.data_pagamento > d.data_base)
),
faixas AS (
    SELECT
        data_base,
        valor,
        CASE
            WHEN dias_atraso <= 0  THEN '0 - A vencer'
            WHEN dias_atraso <= 30 THEN '1 - 1 a 30 dias'
            WHEN dias_atraso <= 60 THEN '2 - 31 a 60 dias'
            WHEN dias_atraso <= 90 THEN '3 - 61 a 90 dias'
            ELSE '4 - Mais de 90 dias'
        END AS faixa
    FROM aberto
)
SELECT
    faixa,
    ROUND(SUM(CASE WHEN data_base = '2024-12-31' THEN valor ELSE 0 END), 2) AS dez_2024,
    ROUND(SUM(CASE WHEN data_base = '2025-12-31' THEN valor ELSE 0 END), 2) AS dez_2025,
    ROUND(100.0 * SUM(CASE WHEN data_base = '2025-12-31' THEN valor ELSE 0 END)
        / SUM(SUM(CASE WHEN data_base = '2025-12-31' THEN valor ELSE 0 END)) OVER (), 1) AS pct_dez_2025
FROM faixas
GROUP BY faixa
ORDER BY faixa;
