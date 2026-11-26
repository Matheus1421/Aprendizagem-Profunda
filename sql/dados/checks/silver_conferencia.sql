-- =============================================================================
-- Conferências da silver (rodar depois do 01 e do 02)
-- Esperado em 26/11/2026:
--   meta    : Electronics 100.000 · Cell_Phones 100.000 · Video_Games 61.940 · Software 16.207
--   reviews : Cell 589.973 · Electronics 549.475 · VG 321.245 · Software 22.660
--             datas de 2020-01-01 a 2023-09; reviews_por_produto <= 20
-- =============================================================================

-- silver.meta
SELECT category, COUNT(*) AS produtos,
       ROUND(AVG(price), 2) AS preco_medio,
       ROUND(AVG(n_images), 1) AS imagens_media,
       ROUND(COUNTIF(date_first_available IS NOT NULL) / COUNT(*), 3) AS frac_com_data
FROM `ap-unirio-2026.amazon_silver.meta`
GROUP BY category
ORDER BY produtos DESC;

-- silver.reviews
SELECT category, COUNT(*) AS reviews,
       COUNT(DISTINCT parent_asin) AS produtos_com_review,
       ROUND(COUNT(*) / COUNT(DISTINCT parent_asin), 1) AS reviews_por_produto,
       MIN(date) AS primeira, MAX(date) AS ultima
FROM `ap-unirio-2026.amazon_silver.reviews`
GROUP BY category
ORDER BY reviews DESC;
