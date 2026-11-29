CREATE OR REPLACE TABLE reading_bill.tech AS
SELECT p.page,
  ARRAY(SELECT AS STRUCT t.technology, t.categories FROM UNNEST(p.technologies) t) AS techs
FROM `httparchive.crawl.pages` p
JOIN (SELECT DISTINCT page FROM reading_bill.pages) s USING (page)
WHERE p.date = '2026-11-01' AND p.client = 'mobile'
