CREATE OR REPLACE TABLE `YOUR_PROJECT.reading_bill.layer_b_sample` AS
WITH base AS (
  SELECT c.*, f.is_local, f.global_rank FROM `YOUR_PROJECT.reading_bill.candidates` c
  JOIN `YOUR_PROJECT.reading_bill.frame` f USING (cc, origin)
  WHERE c.is_deep OR c.is_comparator
),
eligible AS (SELECT * FROM base WHERE is_local OR (is_comparator AND global_rank > 1000)),
rnd AS (
  SELECT cc, origin, page AS url, IF(is_root_page, 'random_root', 'random_inner') AS stratum,
         CAST(NULL AS STRING) AS pair_id, CAST(NULL AS STRING) AS pair_lang
  FROM eligible
  QUALIFY ROW_NUMBER() OVER (PARTITION BY cc, is_root_page ORDER BY FARM_FINGERPRINT(CONCAT('rb1', page))) <= 100
),
pairs_src AS (
  SELECT cc, origin, page, a.lang, a.href,
         SPLIT(a.lang, '-')[OFFSET(0)] AS l0
  FROM base, UNNEST(alternates) a
  WHERE NOT is_comparator
    AND EXISTS (SELECT 1 FROM UNNEST(alternates) e WHERE STARTS_WITH(e.lang, 'en'))
),
pair_langs AS (
  SELECT cc, origin, page, l0 FROM pairs_src
  WHERE l0 IN ('sw','am','ha','yo','zu','rw','af','so','fr','pt','ar')
  QUALIFY ROW_NUMBER() OVER (PARTITION BY l0 ORDER BY FARM_FINGERPRINT(CONCAT('rb1', origin))) <= 40
     AND ROW_NUMBER() OVER (PARTITION BY l0, origin ORDER BY page) = 1
),
pairs AS (
  SELECT s.cc, s.origin,
         IF(STARTS_WITH(s.href, 'http'), s.href, CONCAT(s.origin, IF(STARTS_WITH(s.href, '/'), '', '/'), s.href)) AS url,
         'pair' AS stratum, CONCAT(p.origin, '|', p.l0) AS pair_id,
         IF(STARTS_WITH(s.lang, 'en'), 'en', p.l0) AS pair_lang
  FROM pair_langs p JOIN pairs_src s USING (cc, origin, page)
  WHERE STARTS_WITH(s.lang, 'en') OR s.l0 = p.l0
  QUALIFY ROW_NUMBER() OVER (PARTITION BY p.origin, p.l0, IF(STARTS_WITH(s.lang, 'en'), 'en', p.l0) ORDER BY s.href) = 1
),
facts_local AS (
  SELECT cc, origin, page AS url, 'fact_local_lang' AS stratum, CAST(NULL AS STRING), SPLIT(html_lang, '-')[OFFSET(0)]
  FROM eligible
  WHERE is_deep AND (ld_price OR ld_phone OR ld_hours OR ld_date)
    AND SPLIT(html_lang, '-')[OFFSET(0)] IN ('sw','am','ha','yo','zu','rw','af','so','xh','ig','om','ti','wo','sn','tn','st','rn','lg')
  QUALIFY ROW_NUMBER() OVER (PARTITION BY SPLIT(html_lang, '-')[OFFSET(0)] ORDER BY FARM_FINGERPRINT(CONCAT('rb1', page))) <= 40
),
facts AS (
  SELECT cc, origin, page AS url, 'fact' AS stratum, CAST(NULL AS STRING), CAST(NULL AS STRING)
  FROM eligible
  WHERE is_deep AND (ld_price OR ld_phone OR ld_hours OR ld_date)
  QUALIFY ROW_NUMBER() OVER (ORDER BY FARM_FINGERPRINT(CONCAT('rb2', page))) <= 1000
),
allrows AS (
  SELECT * FROM rnd UNION ALL SELECT * FROM pairs UNION ALL SELECT * FROM facts_local UNION ALL SELECT * FROM facts
)
SELECT TO_HEX(MD5(CONCAT(stratum, '|', url))) AS sample_id, *,
       MOD(ABS(FARM_FINGERPRINT(CONCAT('ctl', url))), 10) = 0 AS is_control
FROM allrows
QUALIFY ROW_NUMBER() OVER (PARTITION BY stratum, url ORDER BY cc) = 1;
