# The Reading Bill

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24643514.svg)](https://doi.org/10.5281/zenodo.24643514)

**If I were building an agent to find a price, a phone number or a date, I would start with the browser's accessibility tree.**

On the same 149 questions, Claude Fable 5.2 got 125 right from the tree and 122 right from served HTML. The tree took 10,203 tokens per correct answer; served HTML took 156,725. Across the sample in 18 African countries, extracted visible text accounted for 2.2% of served HTML tokens at the median, and the share was similarly small in India, Brazil and the United States (1.8%). If the fact you need is not in the tree, test a fallback.

Original research by [Tom Bruno](https://tbrunoh.github.io/), 28 November 2026. Read the report: [paper/The-Reading-Bill.pdf](paper/The-Reading-Bill.pdf) or the [web version](https://tbrunoh.github.io/reading-bill/).

AI agents now browse, compare and act for people. Google's Tasks in Gemini, Meta's Muse, OpenAI's dots, Anthropic's Claude Duet and SpaceXSI's Grok Bot all launched for people in 2026; this study ran none of those products. It measured the token size of different page representations and what five models used on selected fact finding tasks.

Version 1.1.0 (13 December 2026) is a correction after outside review. No result changed. The report is retitled, and the findings are reordered to open with the matched test of the accessibility tree against raw HTML. Accuracy is given as observed counts, and the bilingual result as a comparison of page pairs. What earlier versions called markup is served HTML tokens minus extracted visible text tokens, which also holds scripts, styles and metadata. Layer A is described as page and country records; a later count for a follow-on study found 100,520 records on 86,518 distinct pages, the cause of the 169 record difference was not established, and nothing here was recomputed. The Cloudflare finding is dated, limited to cloudflare.com and cites Cloudflare's changelog. The hypotheses are described as planned, with the plan dated before the browser and model runs. The counts of 149 questions and 79 pairs are explained, and Every Language Counts is cited. `results/layer_c_balanced_ids.json` lists the 150 questions drawn for the balanced set; 149 are scored, because one had no accessibility tree answer from any model.

## Findings

| | Result |
|---|---|
| Tree against raw HTML, same model and questions | Claude 125 of 149 right from the accessibility tree and 122 from served HTML, at 10,203 against 156,725 tokens per correct answer; DeepSeek 122 of 145 from each, at 7,095 against 110,300. Five models pooled on the tree: 83.8% |
| Extracted visible text | Median share 2.2% of served HTML tokens (median 20,730 served HTML tokens, median visible text 606; 100,351 page and country records, 18 countries); 1.8% on comparator sites |
| Local language pages against their English counterparts, same site | at the median, 1.40x the visible text tokens and 1.17x the accessibility tree tokens (80 pairs); 1.02x the served HTML tokens (79 pairs). The pairs are not verified translations |
| Platform against country | in the fitted model, platform accounts for 8.3% of the variance in accessibility tree tokens outside visible text, country 1.4%; median Wix page 351,807 tokens |
| Characters divided by four, applied offline (the rule Cloudflare's header followed on 62 English cloudflare.com pages, 29 November 2026) | overcounts English by 18%, undercounts African text by 21%; for Amharic the real count is 5.8x the estimate |
| Pages that returned nothing usable | 16.3% of African pages; markdown on request 1.9% in Africa, 1.8% on comparators |

Planned hypotheses: H1 Supported, H2 Rejected, H3 Supported, H4 Supported, H5 Supported, H6 Not supported. The analysis plan is dated before the browser and model runs; the retrospective registration, filed after the analysis, is on the [Open Science Framework](https://osf.io/rw76s); its timing and every change from the original plan are described there and in the report.

## Five layers

| Layer | What | Code |
|---|---|---|
| A | Every local page in the HTTP Archive crawl of 1 November 2026 for sites in each country's Chrome UX Report top 10,000, tokenized as served HTML and visible text | `sql/`, `tokenize/` |
| B | 4,431 pages fetched with Playwright Chromium from Johannesburg (Google Cloud africa-south1), 522 rechecked from us-central1, saved in six formats | `crawler/` |
| C | 735 price, phone and date questions with keys from each page's schema.org structured data or tel: links, found again in the visible text, answered by Claude Fable 5.2, GPT-6.2 Astra, Gemini 4 Neon, Grok 4.7 and DeepSeek V4.1 Flash | `models/`, `analysis/score_c.py` |
| D | One small business page in English and Swahili, built four ways in WordPress Playground (block editor and Elementor on the default theme, Elementor on Hello Elementor, WooCommerce) | `layer_d/` |
| E | The x-markdown-tokens header cloudflare.com returned on 29 November 2026, against real tokenizer counts | `layer_e/` |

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

Tom Bruno (2026). *The Reading Bill: What Changes When an AI Agent Reads the Tree Instead of the HTML?* Version 1.1.0. https://tbrunoh.github.io/reading-bill/

Data and code: Tom Bruno (2026). The Reading Bill: What Changes When an AI Agent Reads the Tree Instead of the HTML? [Data and code]. Zenodo. https://doi.org/10.5281/zenodo.24643514

## Licence

Code under [Apache 2.0](LICENSE). Text, figures and result data under [CC BY 4.0](LICENSE-CONTENT.md).
