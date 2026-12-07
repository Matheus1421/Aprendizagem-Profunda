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
