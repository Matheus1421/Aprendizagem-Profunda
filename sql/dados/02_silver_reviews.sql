-- =============================================================================
-- 02 · amazon_silver.reviews  (Etapa 6 do guia GCP)
-- Origem : amazon_bronze.reviews_raw + amazon_silver.meta (depende do 01)
-- Regras : R1–R7 do README (data, período 2020–2023, só produtos da silver.meta,
--          sem asin, contagem de fotos, sem duplicatas, sem review vazia)
--          + no máximo 20 reviews por produto (as mais recentes), igual ao pipeline.py.
-- Rodada : 26/11/2026 · 1.483.353 reviews
-- =============================================================================
CREATE OR REPLACE TABLE `ap-unirio-2026.amazon_silver.reviews` AS
WITH base AS (
  SELECT
    r.parent_asin,
    r.category,
    r.user_id,
    r.rating,
    r.helpful_vote,
    r.verified_purchase,
    TRIM(COALESCE(r.title, '')) AS title,                                      -- R7 (limpeza)
    TRIM(COALESCE(r.text, ''))  AS text,
    TIMESTAMP_MILLIS(r.`timestamp`) AS date,                                   -- R1
    ARRAY_LENGTH(r.images.list)     AS n_images,                               -- R5 (asin fica de fora: R4)
    r.`timestamp`
  FROM `ap-unirio-2026.amazon_bronze.reviews_raw` AS r
  JOIN `ap-unirio-2026.amazon_silver.meta` AS m USING (parent_asin)           -- R3
  WHERE TIMESTAMP_MILLIS(r.`timestamp`) >= TIMESTAMP '2020-01-01'              -- R2
    AND TIMESTAMP_MILLIS(r.`timestamp`) <  TIMESTAMP '2024-01-01'
),
limpas AS (
  SELECT *
  FROM base
  WHERE NOT (title = '' AND text = '')                                         -- R7 (sem título E sem texto)
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY user_id, parent_asin, `timestamp` ORDER BY rating
  ) = 1                                                                        -- R6
)
SELECT * EXCEPT (`timestamp`, ordem)
FROM (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY parent_asin
                            ORDER BY `timestamp` DESC) AS ordem
  FROM limpas
)
WHERE ordem <= 20;                                                             -- limite: 20 mais recentes por produto
