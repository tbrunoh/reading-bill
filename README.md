# The Reading Bill

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24643514.svg)](https://doi.org/10.5281/zenodo.24643514)

**On the median African web page, 98% of the HTML an AI agent reads is markup, not text.**

On the median page, visible text is 2.2% of the tokens in the served HTML; the rest is markup. To find a price, a phone number or a date, Claude Fable 5.2 used 156,725 tokens per correct answer reading served HTML and 10,203 reading the browser's accessibility tree, with no measurable difference in accuracy. The platform that serves a page and the format an agent reads it in move the bill far more than the page's language or country: platform explains about 6 times as much of the variation in markup as country, and the median Wix page here runs to 351,807 tokens.

Original research by [Tom Bruno](https://tbrunoh.github.io/), 28 November 2026. Read the report: [paper/The-Reading-Bill.pdf](paper/The-Reading-Bill.pdf) or the [web version](https://tbrunoh.github.io/reading-bill/).

AI agents now browse, compare and act for people. Google's Tasks in Gemini, Meta's Muse, OpenAI's dots, Anthropic's Claude Duet and SpaceXSI's Grok Bot all launched for people in 2026; this study runs none of them and measures what any agent pays to read a page.

## Findings

On the median page an agent reads in Africa, as served HTML, 98% of the tokens it pays for are markup. Language raises the agent's bill far less than it raises the words, platform explains more of the markup than country, and Cloudflare's token rule, applied to African text, undercounts by about a fifth.

| | Result |
|---|---|
| Visible text on the median page | Median share 2.2% (median page 20,730 served HTML tokens, median visible text 606; 100,351 pages, 18 countries) |
| Language, same site, local against English | visible text 1.40x; agent bill 1.17x on the accessibility tree, 1.02x on raw HTML (80 verified pairs) |
| Platform against country | platform explains 8.3% of markup variance, country 1.4%; median Wix page 351,807 tokens |
| Format and accuracy | accessibility tree 83.8% correct at 7,972 tokens per correct answer; within the same model, raw HTML no more accurate at about 15 times the tokens per correct answer |
| Characters divided by four (Cloudflare's header on English pages) | overcounts English by 18%, undercounts African text by 21%; for Amharic the real count is 5.8x the estimate |
| Pages that returned nothing usable | 16.3% of African pages; markdown on request 1.9% in Africa, 1.8% on comparators |

Registered hypotheses: H1 Supported, H2 Rejected, H3 Supported, H4 Supported, H5 Supported, H6 Rejected. The retrospective registration is on the [Open Science Framework](https://osf.io/rw76s); its timing and every change from the original plan are described there and in the report.

## Five layers

| Layer | What | Code |
|---|---|---|
| A | Every local page in the HTTP Archive crawl of 1 November 2026 for sites in each country's Chrome UX Report top 10,000, tokenized as served HTML and visible text | `sql/`, `tokenize/` |
| B | 4,431 pages fetched with Playwright Chromium from Johannesburg (Google Cloud africa-south1), 522 rechecked from us-central1, saved in six formats | `crawler/` |
| C | 735 price, phone and date questions with keys from each page's schema.org markup or tel: links, found again in the visible text, answered by Claude Fable 5.2, GPT-6.2 Astra, Gemini 4 Neon, Grok 4.7 and DeepSeek V4.1 Flash | `models/`, `analysis/score_c.py` |
| D | One small business page in English and Swahili, built four ways in WordPress Playground (block editor and Elementor on the default theme, Elementor on Hello Elementor, WooCommerce) | `layer_d/` |
| E | Cloudflare's x-markdown-tokens header against real tokenizer counts | `layer_e/` |

`analysis/analysis.py` and `analysis/layer_c_analysis.py` produce `results/results.json`, which holds the numbers in the report; `analysis/sensitivity.py` produces `results/sensitivity.json` (scoring rule, clean pairs, local language pages, zero text pages and other checks). Model IDs are in `results/models.json`.

## Reproduce

Set `GCP_PROJECT` and `BUCKET` to your own Google Cloud project and Cloud Storage bucket, and replace `YOUR_PROJECT` in the SQL with your project ID.

1. Run the SQL in `sql/` against the public `httparchive` and `chrome-ux-report` datasets in BigQuery (order: `frame`, `pages`, `candidates`, `sample`, `tech`).
2. Build and run `tokenize/` and `crawler/` as Cloud Run jobs (Dockerfiles included).
3. Build Layer C keys with `analysis/build_keys.py`, run `models/worker.py` with your own provider credentials, and score with `analysis/layer_c_analysis.py`.
4. Run `layer_d/run_mode.sh` with the WordPress Playground CLI.

Raw page captures are not redistributed; the crawler can collect new ones, though pages change. Scored model answers are in `results/layer_c_answers.csv` and bilingual pair ratios, with the domain name flag, in `results/pairs_with_flags.csv`.

## The crawler

The crawler used a mobile Chrome user agent ending in `ReadingBillResearch/1.0 (+https://tbrunoh.github.io/reading-bill/)`. It opened each sampled page from Johannesburg on 29 November 2026 (UTC), rechecked 522 from the United States, and obeyed robots.txt for its own name and for all crawlers. It is not running now. Questions about the crawler: [Contact](mailto:maintainers@korext.com)

## Scope and conflicts

The author works at Google. This is personal research using public data and public models only, with no Google internal data; Gemini was treated on the same terms as every other model. The paper measures pages, not tokenizer design.

## Cite

Tom Bruno (2026). *The Reading Bill: On the median African web page, 98% of the HTML an AI agent reads is markup.* https://tbrunoh.github.io/reading-bill/

Data and code: Tom Bruno (2026). The Reading Bill: On the median African web page, 98% of the HTML an AI agent reads is markup [Data and code]. Zenodo. https://doi.org/10.5281/zenodo.24643514

## Licence

Code under [Apache 2.0](LICENSE). Text, figures and result data under [CC BY 4.0](LICENSE-CONTENT.md).
