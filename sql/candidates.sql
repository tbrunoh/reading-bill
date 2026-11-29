CREATE OR REPLACE TABLE `YOUR_PROJECT.reading_bill.candidates` AS
SELECT cc, origin, page, is_root_page, is_deep, is_comparator, country_rank,
  REGEXP_EXTRACT(response_body, r'(?i)<html[^>]*\blang=["\']?([a-z\-]+)') AS html_lang,
  ARRAY(SELECT AS STRUCT LOWER(REGEXP_EXTRACT(x, r'(?i)hreflang=["\']?([a-z\-]+)')) AS lang,
                         REGEXP_EXTRACT(x, r'(?i)href=["\']([^"\']+)') AS href
        FROM UNNEST(REGEXP_EXTRACT_ALL(response_body, r'(?i)<link[^>]+hreflang=[^>]+>')) AS x) AS alternates,
  REGEXP_CONTAINS(response_body, r'(?i)application/ld\+json') AS has_jsonld,
  REGEXP_CONTAINS(response_body, r'(?i)"price"\s*:') AS ld_price,
  REGEXP_CONTAINS(response_body, r'(?i)"telephone"\s*:') AS ld_phone,
  REGEXP_CONTAINS(response_body, r'(?i)"openingHours') AS ld_hours,
  REGEXP_CONTAINS(response_body, r'(?i)"datePublished"\s*:') AS ld_date,
  REGEXP_CONTAINS(response_body, r'(?i)href=["\']tel:') AS has_tel_link,
  REGEXP_CONTAINS(response_body, r'(?i)wa\.me/|api\.whatsapp\.com') AS has_whatsapp
FROM `YOUR_PROJECT.reading_bill.pages`;
