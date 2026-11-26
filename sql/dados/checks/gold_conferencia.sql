-- =============================================================================
-- Conferências da gold (rodar depois do 03, 04 e 05)
-- Esperado: produtos = silver.meta; com_review = produtos com review na silver
--   Electronics 100.000 / 75.787 · Cell_Phones 100.000 / 83.764
--   Video_Games 61.940 / 42.700 · Software 16.207 / 5.311
--   com_review_textos = com_review; frac_treino_80 ~ 0,800
-- =============================================================================

-- contagens e divisão (features_produto x textos_produto)
SELECT
  f.category,
  COUNT(*)                                   AS produtos,
  SUM(f.tem_review)                          AS com_review,
  ROUND(AVG(IF(f.split_hash < 80, 1, 0)), 3) AS frac_treino_80,
  SUM(t.tem_review)                          AS com_review_textos,
  ROUND(AVG(LENGTH(t.texto_reviews)), 0)     AS chars_texto_reviews
FROM `ap-unirio-2026.amazon_gold.features_produto` AS f
JOIN `ap-unirio-2026.amazon_gold.textos_produto` AS t USING (parent_asin)
GROUP BY f.category
ORDER BY produtos DESC;

-- nenhum nulo nas features (todas as contagens devem ser 0)
SELECT
  COUNTIF(log_price IS NULL) AS nulos_alvo,
  COUNTIF(nota_media IS NULL OR nota_desvio IS NULL OR idade_dias IS NULL) AS nulos_features,
  COUNTIF(split_hash IS NULL OR split_hash NOT BETWEEN 0 AND 99) AS split_invalido
FROM `ap-unirio-2026.amazon_gold.features_produto`;
