-- =============================================================================
-- 01 · amazon_silver.meta  (Etapa 6 do guia GCP)
-- Origem : amazon_bronze.meta_raw
-- Regras : M1–M9 do README (preço numérico, só preço > 0, contagens de mídia,
--          listas viram texto, campos do details, 1 linha por parent_asin)
--          + amostra de até 100 mil produtos por categoria (FARM_FINGERPRINT).
-- Obs.   : o bronze foi carregado sem inferência de listas, por isso as listas
--          aparecem como <coluna>.list[].element.
-- Rodada : 26/11/2026 · 278.147 produtos
-- =============================================================================
CREATE OR REPLACE TABLE `ap-unirio-2026.amazon_silver.meta` AS
WITH base AS (
  SELECT
    parent_asin,
    category,
    main_category,
    title,
    average_rating,
    rating_number,
    store,
    SAFE_CAST(TRIM(price) AS FLOAT64)                                         AS price,        -- M1
    ARRAY_LENGTH(images.large.list)                                           AS n_images,     -- M5
    ARRAY_LENGTH(videos.url.list)                                             AS n_videos,
    COALESCE((SELECT STRING_AGG(x.element, ' ' ORDER BY o)
              FROM UNNEST(features.list) AS x WITH OFFSET o), '')             AS features,     -- M6
    COALESCE((SELECT STRING_AGG(x.element, ' ' ORDER BY o)
              FROM UNNEST(description.list) AS x WITH OFFSET o), '')          AS description,
    COALESCE((SELECT STRING_AGG(x.element, ' > ' ORDER BY o)
              FROM UNNEST(categories.list) AS x WITH OFFSET o), '')           AS categories,
    details,                                                                                    -- M7
    JSON_VALUE(details, '$.Brand')                                            AS brand,
    SAFE.PARSE_DATE('%B %d, %Y',
      JSON_VALUE(details, '$."Date First Available"'))                        AS date_first_available
  FROM `ap-unirio-2026.amazon_bronze.meta_raw`                                 -- M4: colunas vazias ficam de fora
),
com_preco AS (
  SELECT *
  FROM base
  WHERE price > 0                                                              -- M3
  QUALIFY ROW_NUMBER() OVER (PARTITION BY parent_asin ORDER BY category) = 1   -- M9
)
SELECT * EXCEPT (ordem)
FROM (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY category
                            ORDER BY FARM_FINGERPRINT(parent_asin)) AS ordem
  FROM com_preco
)
WHERE ordem <= 100000;                                                          -- amostra
