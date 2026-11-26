-- =============================================================================
-- 04 · amazon_gold.textos_produto  (Etapa 8 · CNN 1D e LSTM)
-- Origem : amazon_silver.meta + amazon_silver.reviews (depende do 01 e 02)
-- Uma linha por produto com o texto pronto para tokenizar:
--   texto_produto = título + features
--   texto_reviews = até 7 reviews mais recentes (média da silver: 7,1), separadas por ' || '
-- split_hash: mesma fórmula da features_produto (o produto cai no mesmo lado nas duas).
-- =============================================================================
CREATE OR REPLACE TABLE `ap-unirio-2026.amazon_gold.textos_produto` AS
WITH recentes AS (
  SELECT
    parent_asin,
    date,
    CASE
      WHEN title = '' THEN text
      WHEN text  = '' THEN title
      ELSE CONCAT(title, '. ', text)
    END AS review_texto,
    ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY date DESC) AS ordem
  FROM `ap-unirio-2026.amazon_silver.reviews`
),
por_produto AS (
  SELECT
    parent_asin,
    STRING_AGG(review_texto, ' || ' ORDER BY date DESC) AS texto_reviews,
    COUNT(*)                                             AS n_reviews_texto
  FROM recentes
  WHERE ordem <= 7                                       -- média de reviews por produto na silver (7,1)
  GROUP BY parent_asin
)
SELECT
  m.parent_asin,
  m.category,
  MOD(MOD(FARM_FINGERPRINT(CONCAT(m.parent_asin, '-split')), 100) + 100, 100) AS split_hash,
  m.price,
  LN(1 + m.price)                                        AS log_price,
  TRIM(CONCAT(COALESCE(m.title, ''), ' ', m.features))   AS texto_produto,
  COALESCE(p.texto_reviews, '')                          AS texto_reviews,
  COALESCE(p.n_reviews_texto, 0)                         AS n_reviews_texto,
  IF(p.parent_asin IS NULL, 0, 1)                        AS tem_review
FROM `ap-unirio-2026.amazon_silver.meta` AS m
LEFT JOIN por_produto AS p ON m.parent_asin = p.parent_asin;
