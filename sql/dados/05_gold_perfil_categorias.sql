-- =============================================================================
-- 05 · amazon_gold.perfil_categorias  (Etapa 8 · EDA do relatório)
-- Origem : amazon_gold.features_produto (depende do 03) + amazon_silver.reviews
-- Uma linha por categoria: contagens, percentis do preço, distribuição das notas
-- e tamanho dos textos (palavras_p95 orienta o maxlen da tokenização).
-- =============================================================================
CREATE OR REPLACE TABLE `ap-unirio-2026.amazon_gold.perfil_categorias` AS
WITH produtos AS (
  SELECT
    category,
    COUNT(*)                                         AS produtos,
    SUM(tem_review)                                  AS produtos_com_review,
    ROUND(AVG(tem_review), 3)                        AS frac_com_review,
    MIN(price)                                       AS preco_min,
    APPROX_QUANTILES(price, 100)[OFFSET(1)]          AS preco_p01,
    APPROX_QUANTILES(price, 100)[OFFSET(50)]         AS preco_mediana,
    APPROX_QUANTILES(price, 100)[OFFSET(99)]         AS preco_p99,
    MAX(price)                                       AS preco_max,
    ROUND(AVG(log_price), 3)                         AS log_price_medio,
    ROUND(STDDEV(log_price), 3)                      AS log_price_desvio
  FROM `ap-unirio-2026.amazon_gold.features_produto`
  GROUP BY category
),
reviews AS (
  SELECT
    category,
    COUNT(*)                                                           AS reviews,
    ROUND(AVG(rating), 3)                                              AS nota_media,
    ROUND(COUNTIF(rating = 5) / COUNT(*), 3)                           AS frac_nota_5,
    ROUND(COUNTIF(rating = 1) / COUNT(*), 3)                           AS frac_nota_1,
    APPROX_QUANTILES(ARRAY_LENGTH(SPLIT(text, ' ')), 100)[OFFSET(50)]  AS palavras_p50,
    APPROX_QUANTILES(ARRAY_LENGTH(SPLIT(text, ' ')), 100)[OFFSET(95)]  AS palavras_p95
  FROM `ap-unirio-2026.amazon_silver.reviews`
  GROUP BY category
)
SELECT *
FROM produtos
JOIN reviews USING (category)
ORDER BY produtos DESC;
