-- Pergunta: quem mudou de prazo em 2025, entre clientes e fornecedores?
-- Prazo contratado = dias entre emissão e vencimento, ponderado pelo valor. Atrasos não entram aqui.
WITH movimento AS (
    SELECT 'Venda' AS tipo, c.segmento AS nome, t.data_emissao, t.valor,
           julianday(t.data_vencimento) - julianday(t.data_emissao) AS prazo
    FROM titulos_receber AS t
    JOIN clientes        AS c ON c.cod_cliente = t.cod_cliente
    UNION ALL
    SELECT 'Compra', f.nome_fornecedor, t.data_emissao, t.valor,
           julianday(t.data_vencimento) - julianday(t.data_emissao)
    FROM titulos_pagar AS t
    JOIN fornecedores  AS f ON f.cod_fornecedor = t.cod_fornecedor
    WHERE f.categoria = 'Mercadorias'
),
por_periodo AS (
    SELECT
        tipo,
        nome,
        SUM(CASE WHEN data_emissao BETWEEN '2024-01-01' AND '2024-12-31' THEN valor * prazo END)
            / SUM(CASE WHEN data_emissao BETWEEN '2024-01-01' AND '2024-12-31' THEN valor END) AS prazo_2024,
        SUM(CASE WHEN data_emissao BETWEEN '2025-04-01' AND '2025-12-31' THEN valor * prazo END)
            / SUM(CASE WHEN data_emissao BETWEEN '2025-04-01' AND '2025-12-31' THEN valor END) AS prazo_2025,
        SUM(CASE WHEN data_emissao >= '2025-01-01' THEN valor END)                             AS valor_2025
    FROM movimento
    GROUP BY tipo, nome
)
SELECT
    tipo,
    nome,
    ROUND(prazo_2024, 1)              AS prazo_2024,
    ROUND(prazo_2025, 1)              AS prazo_abr_dez_2025,
    ROUND(prazo_2025 - prazo_2024, 1) AS mudanca_dias,
    ROUND(valor_2025, 2)              AS valor_2025
FROM por_periodo
ORDER BY tipo DESC, ABS(prazo_2025 - prazo_2024) DESC;
