-- Pergunta: em quantos dias a empresa recebe e em quantos dias ela paga?
-- Prazo médio = saldo em aberto no fim do trimestre / movimento dos últimos 90 dias * 90.
-- LAG busca o valor do trimestre anterior para mostrar a variação.
WITH trimestres (fim) AS (
    VALUES ('2023-12-31'), ('2024-03-31'), ('2024-06-30'), ('2024-09-30'), ('2024-12-31'),
           ('2025-03-31'), ('2025-06-30'), ('2025-09-30'), ('2025-12-31')
),
compras AS (
    SELECT t.*
    FROM titulos_pagar AS t
    JOIN fornecedores  AS f ON f.cod_fornecedor = t.cod_fornecedor
    WHERE f.categoria = 'Mercadorias'
),
prazos AS (
    SELECT
        fim,
        90.0 * (SELECT SUM(valor) FROM titulos_receber WHERE data_emissao <= fim AND (data_pagamento IS NULL OR data_pagamento > fim))
             / (SELECT SUM(valor) FROM titulos_receber WHERE data_emissao > date(fim, '-90 days') AND data_emissao <= fim) AS pmr,
        90.0 * (SELECT SUM(valor) FROM compras WHERE data_emissao <= fim AND (data_pagamento IS NULL OR data_pagamento > fim))
             / (SELECT SUM(valor) FROM compras WHERE data_emissao > date(fim, '-90 days') AND data_emissao <= fim)         AS pmp
    FROM trimestres
)
SELECT
    fim                                                                  AS fim_do_trimestre,
    ROUND(pmr, 1)                                                        AS prazo_recebimento,
    ROUND(pmp, 1)                                                        AS prazo_pagamento,
    ROUND(pmr - pmp, 1)                                                  AS dias_financiados,
    ROUND((pmr - pmp) - LAG(pmr - pmp) OVER (ORDER BY fim), 1)           AS variacao_no_trimestre
FROM prazos
ORDER BY fim;
