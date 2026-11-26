-- =============================================================================
-- 03 · amazon_gold.features_produto  (Etapa 8 · redes densas)
-- Origem : amazon_silver.meta + amazon_silver.reviews (depende do 01 e 02)
-- Uma linha por produto, só números, sem nulos:
--   alvo log_price; features do produto; agregados das reviews;
--   flags tem_review / tem_idade (ausência vira 0 + flag);
--   split_hash 0–99: mesma divisão para todos os experimentos
--     80/20 -> split_hash < 80 · 65/35 -> split_hash < 65 · CV 10 -> split_hash % 10
-- =============================================================================
CREATE OR REPLACE TABLE `ap-unirio-2026.amazon_gold.features_produto` AS
WITH lojas AS (
  SELECT store, COUNT(*) AS loja_n_produtos
  FROM `ap-unirio-2026.amazon_silver.meta`
  WHERE store IS NOT NULL AND store != ''
  GROUP BY store
),
agg_reviews AS (
  SELECT
    parent_asin,
    COUNT(*)                                                   AS n_reviews,
    AVG(rating)                                                AS nota_media,
    STDDEV_SAMP(rating)                                        AS nota_desvio,
    COUNTIF(rating = 5) / COUNT(*)                             AS frac_nota_5,
    COUNTIF(rating = 1) / COUNT(*)                             AS frac_nota_1,
    SAFE_DIVIDE(SUM(rating * helpful_vote), SUM(helpful_vote)) AS nota_ponderada_util,
    AVG(CAST(verified_purchase AS INT64))                      AS frac_verificadas,
    AVG(IF(n_images > 0, 1, 0))                                AS frac_com_foto,
    AVG(ARRAY_LENGTH(SPLIT(NULLIF(text, ''), ' ')))            AS palavras_por_review,
    SUM(helpful_vote)                                          AS votos_uteis,
    DATE_DIFF(DATE '2023-09-30', DATE(MAX(date)), DAY)         AS dias_desde_ultima_review
  FROM `ap-unirio-2026.amazon_silver.reviews`
  GROUP BY parent_asin
)
SELECT
  -- identificação, divisão e alvo
  m.parent_asin,
  m.category,
  MOD(MOD(FARM_FINGERPRINT(CONCAT(m.parent_asin, '-split')), 100) + 100, 100) AS split_hash,
  m.price,
  LN(1 + m.price)                                                  AS log_price,

  -- features do produto
  COALESCE(m.average_rating, 0)                                    AS average_rating,
  COALESCE(m.rating_number, 0)                                     AS rating_number,
  COALESCE(m.n_images, 0)                                          AS n_images,
  COALESCE(m.n_videos, 0)                                          AS n_videos,
  IF(m.date_first_available IS NULL, 0, 1)                         AS tem_idade,
  COALESCE(DATE_DIFF(DATE '2023-09-30', m.date_first_available, DAY), 0) AS idade_dias,
  IF(m.brand IS NULL, 0, 1)                                        AS tem_marca,
  COALESCE(ARRAY_LENGTH(SPLIT(NULLIF(TRIM(m.title), ''), ' ')), 0) AS palavras_titulo,
  COALESCE(ARRAY_LENGTH(SPLIT(NULLIF(m.features, ''), ' ')), 0)    AS palavras_features,
  COALESCE(ARRAY_LENGTH(SPLIT(NULLIF(m.description, ''), ' ')), 0) AS palavras_descricao,
  COALESCE(l.loja_n_produtos, 0)                                   AS loja_n_produtos,

  -- features das reviews (0 + tem_review = 0 quando o produto não tem review)
  IF(a.parent_asin IS NULL, 0, 1)                                  AS tem_review,
  COALESCE(a.n_reviews, 0)                                         AS n_reviews,
  COALESCE(a.nota_media, 0)                                        AS nota_media,
  COALESCE(a.nota_desvio, 0)                                       AS nota_desvio,
  COALESCE(a.frac_nota_5, 0)                                       AS frac_nota_5,
  COALESCE(a.frac_nota_1, 0)                                       AS frac_nota_1,
  COALESCE(a.nota_ponderada_util, a.nota_media, 0)                 AS nota_ponderada_util,
  COALESCE(a.frac_verificadas, 0)                                  AS frac_verificadas,
  COALESCE(a.frac_com_foto, 0)                                     AS frac_com_foto,
  COALESCE(a.palavras_por_review, 0)                               AS palavras_por_review,
  COALESCE(a.votos_uteis, 0)                                       AS votos_uteis,
  COALESCE(a.dias_desde_ultima_review, 0)                          AS dias_desde_ultima_review
FROM `ap-unirio-2026.amazon_silver.meta` AS m
LEFT JOIN agg_reviews AS a ON m.parent_asin = a.parent_asin
LEFT JOIN lojas       AS l ON m.store = l.store;
