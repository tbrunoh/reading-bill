CREATE OR REPLACE TABLE `YOUR_PROJECT.reading_bill.pages` AS
SELECT f.cc, f.origin, f.country_rank, f.global_rank, f.is_local, f.is_deep, f.is_comparator,
       r.page, r.is_root_page, r.url, r.rank AS ha_rank,
       LENGTH(r.response_body) AS body_chars, r.response_body
FROM `httparchive.crawl.requests` AS r
JOIN `YOUR_PROJECT.reading_bill.frame` AS f
  ON NET.HOST(r.root_page) = NET.HOST(f.origin)
WHERE r.date = '2026-11-01' AND r.client = 'mobile'
  AND r.is_main_document AND r.type = 'html'
  AND (f.is_local OR (f.is_comparator AND f.global_rank > 1000))
