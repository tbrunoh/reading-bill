-- Sample frame: each country's CrUX top 10k origins (Oct 2026), with global rank and the locality rule.
CREATE OR REPLACE TABLE `YOUR_PROJECT.reading_bill.frame` AS
WITH c AS (
  SELECT country_code AS cc, origin, MIN(experimental.popularity.rank) AS country_rank
  FROM `chrome-ux-report.experimental.country`
  WHERE yyyymm = 202610
    AND experimental.popularity.rank <= 10000
    AND country_code IN ('dz','ao','bj','bw','bf','bi','cv','cm','cf','td','km','cg','cd','ci','dj','eg','gq','er','sz','et','ga','gm','gh','gn','gw','ke','ls','lr','ly','mg','mw','ml','mr','mu','ma','mz','na','ne','ng','rw','st','sn','sc','sl','so','za','ss','sd','tz','tg','tn','ug','zm','zw','in','br','us')
  GROUP BY 1, 2
),
g AS (
  SELECT origin, MIN(experimental.popularity.rank) AS global_rank
  FROM `chrome-ux-report.experimental.global`
  WHERE yyyymm = 202610
  GROUP BY 1
)
SELECT c.cc, c.origin, c.country_rank, g.global_rank,
       IFNULL(g.global_rank >= 100 * c.country_rank, TRUE) AS is_local,
       c.cc IN ('ke','za','bw','na','zw','ng','gh','rw','tz','ug','tg','sn','ci','et','eg','ma','ao','mz') AS is_deep,
       c.cc IN ('in','br','us') AS is_comparator
FROM c LEFT JOIN g USING (origin);
