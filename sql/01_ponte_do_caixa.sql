-- Pergunta: se a empresa teve resultado positivo, por que o caixa caiu?
-- Variação do caixa = resultado das vendas e compras do ano
--                     - aumento do que os clientes devem + aumento do que se deve a fornecedores.
-- A última coluna confere a conta com o extrato do banco e deve dar zero.
WITH anos AS (
    SELECT '2024' AS ano, '2023-12-31' AS inicio, '2024-12-31' AS fim
    UNION ALL
    SELECT '2025', '2024-12-31', '2025-12-31'
),
partes AS (
    SELECT
        a.ano,
        (SELECT SUM(valor) FROM titulos_receber WHERE data_emissao > a.inicio AND data_emissao <= a.fim) AS vendas,
        (SELECT SUM(valor) FROM titulos_pagar   WHERE data_emissao > a.inicio AND data_emissao <= a.fim) AS compras_e_despesas,
        -- Em aberto em uma data: emitido até ela e ainda não pago nela
        (SELECT SUM(valor) FROM titulos_receber WHERE data_emissao <= a.fim    AND (data_pagamento IS NULL OR data_pagamento > a.fim))
      - (SELECT SUM(valor) FROM titulos_receber WHERE data_emissao <= a.inicio AND (data_pagamento IS NULL OR data_pagamento > a.inicio)) AS aumento_a_receber,
        (SELECT SUM(valor) FROM titulos_pagar   WHERE data_emissao <= a.fim    AND (data_pagamento IS NULL OR data_pagamento > a.fim))
      - (SELECT SUM(valor) FROM titulos_pagar   WHERE data_emissao <= a.inicio AND (data_pagamento IS NULL OR data_pagamento > a.inicio)) AS aumento_a_pagar,
        (SELECT saldo FROM saldos_bancarios WHERE data_saldo = a.fim)
      - (SELECT saldo FROM saldos_bancarios WHERE data_saldo = a.inicio) AS variacao_banco
    FROM anos AS a
)
SELECT
    ano,
    ROUND(vendas, 2)                                   AS vendas,
    ROUND(vendas - compras_e_despesas, 2)              AS resultado,
    ROUND(-aumento_a_receber, 2)                       AS efeito_clientes,
    ROUND(aumento_a_pagar, 2)                          AS efeito_fornecedores,
    ROUND(vendas - compras_e_despesas - aumento_a_receber + aumento_a_pagar, 2) AS variacao_caixa,
    ROUND(ABS(vendas - compras_e_despesas - aumento_a_receber + aumento_a_pagar - variacao_banco), 2) AS diferenca_banco
FROM partes
ORDER BY ano;
