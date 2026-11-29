#!/usr/bin/env python3
"""
WhiskyDB shopfront claims check (`WhiskyDB-public`).

The homepage, README.md, llms.txt and DATA_DICTIONARY.md state dataset figures by hand
(bottlings, distilleries, auction benchmarks, snapshot edition, auction date range, field
coverage). This script asserts that every one of them equals `stats/data.json`, which
`scripts/generate_stats.py` computes from the full snapshot with SQL (count(*), never
line counts: the paid CSVs hold quoted fields with embedded line breaks, so `wc -l`
overcounts -- that is how 2,301 / 3,764 got onto the site for the 2,294 / 3,762 build of
2026-09-02).

    python scripts/check_claims.py          # exit 1 and list every mismatch
    python scripts/check_claims.py --fix    # rewrite the English sources to data.json

Stdlib only, no network. Release order after a data refresh:
    generate_stats.py -> check_claims.py --fix -> generate_seo_pages.py (sitemap lastmods)
    -> i18n_common.py build + check -> check_claims.py

What is compared (English sources only; the /es/ /de/ /fr/ /pt-br/ pages are generated from
index.html, so the plain check also confirms that their hero figures were rebuilt):
  spirits, producers, price_rows, price_distilleries   totals in data.json
  price_distillery_months         totals.price_distillery_months: the distinct (distillery, month)
                                  auction benchmarks. price_rows is larger because the data files
                                  repeat a distillery's monthly index for its linked bottlings (one
                                  row per linked bottling per month; a bottling linked by a recent
                                  monthly refresh may carry only the latest months), so a
                                  "N benchmarks" claim states price_distillery_months and
                                  price_rows is only ever stated as a row count
  stated ABV count                abv.denominator (bottlings whose ABV the source states, per
                                  spirits.abv_source; ABVs other than 40.0 for 2026.10 and older)
  stated volume count             totals.volume_stated (bottlings whose source states a volume)
  auction months / date range     price_first..price_last (whole months, both ends included)
  snapshot edition                YYYY.MM of data.json "snapshot" (the refresh date)
  coverage %                      floored, so a claim never rounds up: stated ABV = abv.denominator
                                  / spirits, country = producers_with_country / producers, founded
                                  year = founded.denominator / producers; ABV max = abv.max
  countries floor                 README "Countries represented N+": producer_countries minus
                                  producer_countries_off_only, floored to a multiple of 5 (a
                                  multiple of 10 until 2026-09-30, which would have cut the
                                  flagged edition's 19 to "10+"; 5 gives "15+", while 41 still
                                  gives "40+")
  GI appellations floor           README "Protected GI appellations (EU/UK) N+": gi_appellations
                                  floored to a multiple of 10, once data.json reports it (below)
ABV: abv.denominator counts the bottlings data.json's abv.rule selects: those whose ABV is not
40.0 for a snapshot without spirits.abv_source (2026.10 and older; a lower bound of the
source-stated ABVs), the source-stated ones (abv_source label, producer, off, name) from
2026.11. The 2026.11 re-sync reworded the FAQ, llms.txt, README and DATA_DICTIONARY sentences to
the second rule ("N of the M spirits have an ABV stated by their source"); the coverage share is
floored like every coverage figure, so it needs no "at least".

Producers & brands (owner decision 2026-10-04): the producer rows are called "producers and
brands" (hero, meta, README, llms.txt), since the US label registry, Open Food Facts and the
Wikipedia brands list name brands, not producers. The count is unchanged.

Edition-bound wording (STALE below): some sentences are true only for the editions before
spirits.abv_source and the NULL-volume rule (2026.10 and older): "N of the M spirits have an
ABV other than 40.0" (once abv.rule counts source-stated ABVs, N includes stated 40.0s) and
"750 mL on every US label-registry record" (once totals.volume_stated < spirits, unstated
volumes are empty). The check fails while such a sentence is still there for a data.json of
the newer kind; the 2026.11 re-sync reworded them (and their RULES), so the guard now finds
nothing and stays as a tripwire.

Floors (FLOORS below): the "N+" figures of DATA_DICTIONARY.md, the Kaggle description
(kaggle/dataset-metadata.json) and SAMPLE_PREVIEW.md must not exceed the data.json value they
round down (bottlings, producers & brands, GI appellations, auction rows and distillery-months,
countries). They are deliberately coarse and true across editions, so --fix never rewrites
them: a floor the data no longer reaches is an error to lower by hand (the kaggle/ file then
also needs the live Kaggle listing updated, which is the owner's call).

Not in data.json, so still checked by hand: the "linked bottlings" count in README.md and in
the homepage's row-count table, the barcode and age-statement coverage (README and homepage),
the cask-mapping floor (1,200+) and the taxonomy sizes (14 cask styles, 15 flavor descriptors).

Homepage product sections (2026-11-28): the overview, the fields tables, the row-count table,
the "last update" sentence and the Dataset JSON-LD (version, dateModified) state the edition,
the counts, the refresh date (data.json "snapshot") and coverage figures; their RULES are
grouped under "product-page sections", so --fix rewrites them with the rest after a refresh.

Producers, not appellations (from the 2026.10 edition): the snapshot flags the 273 EU
eAmbrosia GI appellation rows ("Official GI Producer - Cognac") with
distilleries.is_gi_appellation = 1, and generate_stats.py then leaves them out of every
producer figure: `producers`, `producers_with_country`, the country counts and the founded
denominator. So the distilleries claims, the country and founded-year coverage and the
countries floor are all measured on producers only, and data.json gains
`totals.gi_appellations`. A data.json without that key (2026.09 and older) has the GI floor
rule's sentence count checked but not its value. Measured on the flagged database of
2026-09-29 (the 2026.09 edition minus 15 non-producer rows): 2,565 producers + 273
appellations, country coverage 2,556 / 2,565 -> 99%, founded year 696 / 2,565 -> 27%, 31
countries of which 12 only on Open Food Facts rows -> 19 -> "15+" (the 16 countries named
only by appellations drop out).

Countries, not country labels: data.json `producer_countries` splits multi-country labels
("France, Italy", appellations shared across borders), merges synonyms ("Russia" / "Russian
Federation") and counts the UK's six labels (United Kingdom, England, Wales, "England & Wales",
Scotland, Northern Ireland) once; see generate_stats.countries_of. The README floor leaves out
the countries named only by Open Food Facts rows (`producer_countries_off_only`). Up to the
2026.10 edition such a row's country was the first one a product is sold in, not where it is
made (Chivas -> Bolivia); from 2026.11 it is the origin or headquarters a source states for
it, or Global (owner decision 2026-10-04), and the floor still leaves those countries out.
data.json says "producer_country_rule": "stated" under the new rule; STALE fails while a
2026.11+ snapshot lacks it, since DATA_DICTIONARY.md, SOURCES.md and CHANGELOG.md describe the
new rule from 2026.11 (the private fix must ship with that edition). In the
2026.09 edition published on 2026-09-28 (the cleaned table plus that day's refresh): 47
countries, 6 of them only on Open Food Facts rows, so 41 -> "40+". (Before the cleanup,
as in the 2026-09-02 build, the distilleries table also held 748 Wikidata rows that were
reservoirs and lakes and 375 Wikipedia navigation links: 106 labels and 88 countries, 41
of them only through the reservoir rows -- the Isle of Man is one of the 41, since
countries_of counts it apart from the UK.)

Every rule must match its exact number of occurrences: if a sentence is reworded so that
a rule no longer finds it, the check fails instead of silently skipping the claim --
update the sentence or RULES below.

Flavoured and liqueur counts (from the edition with spirits.style): DATA_DICTIONARY.md states "`style`: N
flavoured whiskies and M whisky liqueurs"; the two rules compare them with totals.flavoured / totals.liqueur once
data.json has them (an older data.json: the sentence must still be there once, its values are not compared).
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

NUM = r"\d{1,3}(?:,\d{3})+|\d+"          # 2,294 or 59
NUM_URL = r"\d{1,3}(?:%2C\d{3})+|\d+"    # shields.io badge form: 3%2C762
EDITION = r"\d{4}\.\d{2}"
RANGE_LONG = r"[A-Z][a-z]+ \d{4} → (?:[A-Z][a-z]+ \d{4}|today)"            # November 2005 → September 2024
RANGE_SHORT = r"(?:[A-Z][a-z]{2} )?\d{4} → (?:[A-Z][a-z]{2} \d{4}|\d{4}|today)"  # Nov 2005 → Sep 2024

# Hero figures on the homepage, in page order; checked on the generated locale copies too.
HERO_KEYS = ("spirits", "producers", "price_distillery_months")
# Thousands separator per locale, as scripts/i18n_common.py LOCALES formats grouped numbers.
LOCALE_GROUP = {"es": ".", "de": ".", "pt-br": ".", "fr": "\u202f", "it": ".", "nl": ".", "id": ".", "tr": "."}


def rule(file, label, pattern, key, count=1, optional=False):
    """`pattern` holds one `(?P<v>...)` group: the claimed value, compared with expected[key].
    optional: the key may be missing from an older data.json; the occurrence count is still
    checked, the value only when the key is there."""
    return dict(file=file, label=label, rx=re.compile(pattern), key=key, count=count, optional=optional)


RULES = [
    # --- index.html: <title>, meta/og descriptions, hero stat strip, FAQ (JSON-LD + HTML) ---
    rule("index.html", "title + og:title bottlings", rf"Database: (?P<v>{NUM}) Bottlings", "spirits", 2),
    rule("index.html", "meta description bottlings", rf"Download (?P<v>{NUM}) whisky and whiskey bottlings", "spirits"),
    rule("index.html", "og:description bottlings", rf'content="(?P<v>{NUM}) whisky and whiskey bottlings', "spirits"),
    rule("index.html", "meta + og description producers & brands", rf"bottlings from (?P<v>{NUM}) producers and brands",
         "producers", 2),
    rule("index.html", "meta + og + FAQ (JSON-LD + HTML) benchmarks",
         rf"(?P<v>{NUM}) monthly distillery auction benchmarks", "price_distillery_months", 4),
    rule("index.html", "FAQ auction distilleries (JSON-LD + HTML)", rf"auction benchmarks for (?P<v>{NUM}) distilleries, ",
         "price_distilleries", 2),
    rule("index.html", "FAQ auction first year (JSON-LD + HTML)", r"distilleries, from (?P<v>\d{4}) to \d{4}\. They are distillery-level",
         "first_year", 2),
    rule("index.html", "FAQ auction last year (JSON-LD + HTML)", r"distilleries, from \d{4} to (?P<v>\d{4})\. They are distillery-level",
         "last_year", 2),
    rule("index.html", "FAQ auction rows (JSON-LD + HTML)",
         rf"the data files carry them as (?P<v>{NUM}) rows, one per linked bottling per month", "price_rows", 2),
    rule("index.html", "FAQ stated ABV count (JSON-LD + HTML)",
         rf"(?P<v>{NUM}) of the (?:{NUM}) spirits have an ABV stated by their source \(", "abv_n", 2),
    rule("index.html", "FAQ stated ABV total (JSON-LD + HTML)",
         rf"(?:{NUM}) of the (?P<v>{NUM}) spirits have an ABV stated by their source \(", "spirits", 2),
    rule("index.html", "FAQ stated volume count (JSON-LD + HTML)",
         rf"filled only where the source states it \((?P<v>{NUM}) of the (?:{NUM}) bottlings\)", "volume_stated", 2),
    rule("index.html", "FAQ stated volume total (JSON-LD + HTML)",
         rf"filled only where the source states it \((?:{NUM}) of the (?P<v>{NUM}) bottlings\)", "spirits", 2),
    rule("index.html", "hero Spirits & Bottlings",
         rf'stat-num">(?P<v>{NUM})</span>\s*<span class="stat-label">Spirits &amp; Bottlings<', "spirits"),
    rule("index.html", "hero Producers & Brands",
         rf'stat-num">(?P<v>{NUM})</span>\s*<span class="stat-label">Producers &amp; Brands<', "producers"),
    rule("index.html", "hero Distillery Auction Benchmarks",
         rf'stat-num">(?P<v>{NUM})</span>\s*<span class="stat-label">Distillery Auction Benchmarks<', "price_distillery_months"),
    # product-page sections (2026-11-28): hero badge, overview, fields, row counts + update date, Dataset JSON-LD
    rule("index.html", "hero badge edition", rf"Edition (?P<v>{EDITION}) • 8 Integrated Data Sources", "edition"),
    rule("index.html", "overview edition", rf"(?P<v>{EDITION}) holds (?:{NUM}) bottlings and ", "edition"),
    rule("index.html", "overview bottlings", rf"holds (?P<v>{NUM}) bottlings and (?:{NUM}) producers and brands from ", "spirits"),
    rule("index.html", "overview producers & brands", rf" bottlings and (?P<v>{NUM}) producers and brands from \d+\+ countries",
         "producers"),
    rule("index.html", "overview countries floor", r"producers and brands from (?P<v>\d+)\+ countries", "countries_floor"),
    rule("index.html", "overview GI appellations", rf"It also keeps the (?P<v>{NUM}) protected spirit appellations",
         "gi_appellations", optional=True),
    # No month names in translated copy: a new last month would change the segment and leave the
    # language copies of the homepage untranslated (and noindex) until it is translated again.
    rule("index.html", "use cases auction distilleries", rf"monthly mean winning bid of (?P<v>{NUM}) auction distilleries from ",
         "price_distilleries"),
    rule("index.html", "use cases auction first year", r"auction distilleries from (?P<v>\d{4}) to \d{4}, for trend",
         "first_year"),
    rule("index.html", "use cases auction last year", r"auction distilleries from \d{4} to (?P<v>\d{4}), for trend",
         "last_year"),
    rule("index.html", "fields abv stated share", r"<td>(?P<v>\d+)% stated by the source</td>", "pct_abv"),
    rule("index.html", "fields volume_ml coverage",
         r'<td><code>volume_ml</code></td>.*?<td>(?P<v>\d+)%</td></tr>', "pct_volume", optional=True),
    rule("index.html", "fields flavoured whiskies", rf"\((?P<v>{NUM}) flavoured whiskies and (?:{NUM}) whisky liqueurs, as a source",
         "flavoured", optional=True),
    rule("index.html", "fields whisky liqueurs", rf" flavoured whiskies and (?P<v>{NUM}) whisky liqueurs, as a source",
         "liqueur", optional=True),
    rule("index.html", "fields country coverage", r"<td>(?P<v>\d+)% specific</td>", "pct_country"),
    rule("index.html", "fields founded_year coverage",
         r'<td><code>founded_year</code></td>.*?<td>(?P<v>\d+)%</td></tr>', "pct_founded"),
    rule("index.html", "counts table edition", rf"<th>Edition (?P<v>{EDITION})</th>", "edition"),
    rule("index.html", "counts Spirits and bottlings", rf"<td>Spirits and bottlings</td><td>(?P<v>{NUM})</td>", "spirits"),
    rule("index.html", "counts Producers and brands", rf"<td>Producers and brands</td><td>(?P<v>{NUM})</td>", "producers"),
    rule("index.html", "counts GI appellations",
         rf"<td>EU GI appellations, kept apart from producers</td><td>(?P<v>{NUM})</td>", "gi_appellations", optional=True),
    rule("index.html", "counts distillery-month benchmarks",
         rf"<td>Distillery-month auction benchmarks</td><td>(?P<v>{NUM})</td>", "price_distillery_months"),
    rule("index.html", "counts auction distilleries",
         rf"<td>Distilleries in the auction index</td><td>(?P<v>{NUM})</td>", "price_distilleries"),
    rule("index.html", "counts auction rows",
         rf"<td>Auction price rows, one per linked bottling per month</td><td>(?P<v>{NUM})</td>", "price_rows"),
    rule("index.html", "counts auction months", rf"<td>Auction history</td><td>(?P<v>\d+) months, ", "months"),
    rule("index.html", "counts auction range", r"<td>Auction history</td><td>\d+ months, (?P<v>\d{4}-\d{2} → \d{4}-\d{2})</td>",
         "range_iso"),
    rule("index.html", "update edition", rf"The current edition is (?P<v>{EDITION}), published by the monthly refresh",
         "edition"),
    rule("index.html", "update date", r"published by the monthly refresh of (?P<v>\d{4}-\d{2}-\d{2})\.", "snapshot_date"),
    rule("index.html", "Dataset JSON-LD version", rf'"version": "(?P<v>{EDITION})"', "edition"),
    rule("index.html", "Dataset JSON-LD dateModified", r'"dateModified": "(?P<v>\d{4}-\d{2}-\d{2})"', "snapshot_date"),

    # --- README.md: headline, badges, What's inside, field coverage, auction section, pricing ---
    rule("README.md", "headline spirits", rf"\*\*(?P<v>{NUM}) whiskies & fine spirits · ", "spirits"),
    rule("README.md", "headline producers & brands", rf" · (?P<v>{NUM}) producers & brands · ", "producers"),
    rule("README.md", "headline benchmarks", rf" · (?P<v>{NUM}) monthly distillery auction benchmarks \(", "price_distillery_months"),
    rule("README.md", "headline auction range", rf"monthly distillery auction benchmarks \((?P<v>{RANGE_SHORT})\)", "range_short"),
    rule("README.md", "Producers & brands badge text", rf"\[!\[Producers & brands: (?P<v>{NUM})\]", "producers"),
    rule("README.md", "Producers & brands badge URL", rf"/badge/Producers%20%26%20brands-(?P<v>{NUM_URL})-", "producers_url"),
    rule("README.md", "Auction history badge text", r"\[!\[Price history: (?P<v>\d{4}→\w*)\]", "years"),
    rule("README.md", "Auction history badge URL", r"/badge/Auction%20history-(?P<v>\d{4}%E2%86%92\w+)-", "years_url"),
    rule("README.md", "Snapshot badge text", rf"\[!\[Snapshot: (?P<v>{EDITION})\]", "edition"),
    rule("README.md", "Snapshot badge URL", rf"/badge/Snapshot-(?P<v>{EDITION})-", "edition"),
    rule("README.md", "table Spirits & bottlings", rf"\| Spirits & bottlings \| \*\*(?P<v>{NUM})\*\* \|", "spirits"),
    rule("README.md", "table Producers & brands", rf"\| Producers & brands \| \*\*(?P<v>{NUM})\*\* \|", "producers"),
    rule("README.md", "table benchmarks", rf"\| Monthly distillery auction benchmarks \| \*\*(?P<v>{NUM})\*\* \|",
         "price_distillery_months"),
    rule("README.md", "table Countries floor", r"\| Countries represented \| \*\*(?P<v>\d+)\+\*\* \|", "countries_floor"),
    rule("README.md", "table GI appellations floor", r"\| Protected GI appellations \(EU/UK\) \| \*\*(?P<v>\d+)\+\*\* \|",
         "gi_floor", optional=True),
    rule("README.md", "coverage Distillery country", r"\| Distillery country \| (?P<v>\d+)% \|", "pct_country"),
    rule("README.md", "coverage Distillery founded year", r"\| Distillery founded year \| (?P<v>\d+)% \|", "pct_founded"),
    rule("README.md", "coverage ABV stated by the source", r"\| ABV stated by the source \| (?P<v>\d+)%\\?\*", "pct_abv"),
    rule("README.md", "ABV footnote share", r"\\\* (?P<v>\d+)% of spirits carry an ABV stated by the source \(", "pct_abv"),
    rule("README.md", "ABV footnote maximum", r"cask-strength values up to (?P<v>\d+(?:\.\d+)?)%", "abv_max"),
    rule("README.md", "auction benchmarks bullet", rf"- \*\*(?P<v>{NUM})\*\* distillery-level monthly auction statistics",
         "price_distillery_months"),
    rule("README.md", "auction rows", rf"shipped as \*\*(?P<v>{NUM})\*\* rows, one per linked bottling", "price_rows"),
    rule("README.md", "auction months", r"\*\*(?P<v>\d+) consecutive months\*\*", "months"),
    rule("README.md", "auction range", rf"consecutive months\*\* — (?P<v>{RANGE_LONG}) — ", "range_long"),
    rule("README.md", "auction distilleries", rf"across \*\*(?P<v>{NUM}) whisky distilleries\*\*", "price_distilleries"),
    rule("README.md", "pricing benchmarks", rf"SQLite \+ CSV · (?P<v>{NUM}) monthly distillery auction benchmarks",
         "price_distillery_months"),

    # --- llms.txt ---
    rule("llms.txt", "spirits and bottlings", rf"(?P<v>{NUM}) spirits and bottlings", "spirits", 2),
    rule("llms.txt", "producers and brands", rf"(?P<v>{NUM}) producers and brands", "producers", 2),
    rule("llms.txt", "stated ABV count", rf"(?P<v>{NUM}) of the (?:{NUM}) spirits have an ABV stated by their source \(",
         "abv_n"),
    rule("llms.txt", "stated ABV total", rf"(?:{NUM}) of the (?P<v>{NUM}) spirits have an ABV stated by their source \(",
         "spirits"),
    rule("llms.txt", "stated volume count", rf"filled only where the source states it \((?P<v>{NUM}) of the (?:{NUM}) bottlings;",
         "volume_stated"),
    rule("llms.txt", "stated volume total", rf"filled only where the source states it \((?:{NUM}) of the (?P<v>{NUM}) bottlings;",
         "spirits"),
    rule("llms.txt", "coverage benchmarks", rf"Includes (?P<v>{NUM}) monthly distillery auction benchmarks", "price_distillery_months"),
    rule("llms.txt", "coverage auction distilleries", rf"per distillery and month, (?P<v>{NUM}) distilleries\) spanning",
         "price_distilleries"),
    rule("llms.txt", "coverage auction range", rf"distilleries\) spanning (?P<v>{RANGE_LONG}), shipped", "range_long"),
    rule("llms.txt", "coverage auction rows", rf"shipped as (?P<v>{NUM}) rows: one per linked bottling", "price_rows"),
    rule("llms.txt", "Standard Catalog benchmarks", rf"SQLite \+ CSV, (?P<v>{NUM}) monthly distillery auction benchmarks",
         "price_distillery_months"),
    rule("llms.txt", "Snapshot", rf"Snapshot: (?P<v>{EDITION})\.", "edition"),

    # --- DATA_DICTIONARY.md ---
    rule("DATA_DICTIONARY.md", "snapshot", rf"\(snapshot `(?P<v>{EDITION})`\)", "edition"),
    rule("DATA_DICTIONARY.md", "abv stated share", r"Stated by the source for (?P<v>\d+)% of records", "pct_abv"),
    rule("DATA_DICTIONARY.md", "volume_ml stated count",
         rf"Filled only where the source states it \((?P<v>{NUM}) of the (?:{NUM}) bottlings\)", "volume_stated"),
    rule("DATA_DICTIONARY.md", "volume_ml stated total",
         rf"Filled only where the source states it \((?:{NUM}) of the (?P<v>{NUM}) bottlings\)", "spirits"),
    rule("DATA_DICTIONARY.md", "volume_ml coverage", r"so theirs is empty \| (?P<v>\d+)% \|", "pct_volume"),
    rule("DATA_DICTIONARY.md", "country coverage", r"\| (?P<v>\d+)% specific \|", "pct_country"),
    rule("DATA_DICTIONARY.md", "price_benchmarks range", rf"auction indices, (?P<v>{RANGE_SHORT}), ", "range_short"),
    # spirits.style (from the edition with that column): totals.flavoured / totals.liqueur once data.json reports them
    rule("DATA_DICTIONARY.md", "flavoured whiskies", rf"`style`: (?P<v>{NUM}) flavoured whiskies and ", "flavoured",
         optional=True),
    rule("DATA_DICTIONARY.md", "whisky liqueurs", rf" flavoured whiskies and (?P<v>{NUM}) whisky liqueurs ", "liqueur",
         optional=True),
]


# (applies(data) -> bool, file, phrase, what to do): an edition-bound sentence that must be gone
# once data.json describes an edition it is no longer true for (see the module docstring).
STALE = [
    (lambda d: str(d["abv"].get("rule", "")).startswith("abv_source"), name, "have an ABV other than 40.0",
     "abv.rule counts the ABVs stated by the source (a stated 40.0 included): reword the sentence, e.g. "
     "\"N of the M spirits have an ABV stated by their source\", and its RULES")
    for name in ("index.html", "llms.txt")
] + [
    (lambda d: str(d["abv"].get("rule", "")).startswith("abv_source"), name, phrase,
     "abv.rule counts the ABVs stated by the source: the share is no longer the ABVs other than 40.0 and the "
     "edition can tell a stated 40.0 from the default; reword the sentence (and its RULES)")
    for name, phrase in (("README.md", "that is the share whose ABV differs from 40.0"),
                         ("DATA_DICTIONARY.md", "which this edition cannot tell apart"))
] + [
    (lambda d: d["totals"].get("volume_stated", d["totals"]["spirits"]) < d["totals"]["spirits"], name, phrase,
     "volume_ml is empty where the source states none (totals.volume_stated < spirits): the 750/700 mL "
     "defaults are gone, reword the volume disclosure")
    for name, phrase in (("index.html", "750 mL on every US label-registry record"),
                         ("llms.txt", "750 mL on every US label-registry record"),
                         ("DATA_DICTIONARY.md", "750 on every US label-registry (TTB COLA) record"),
                         ("index.html", "ABV and bottle-volume defaults"))
]


def floor(file, label, pattern, key, count=1, optional=False):
    """A "N+" claim: N (comma-grouped) must be <= the data.json value of `key` (FLOOR_VALUES)."""
    return dict(file=file, label=label, rx=re.compile(pattern), key=key, count=count, optional=optional)


FLOORS = [
    floor("DATA_DICTIONARY.md", "producers & brands floor", rf"(?P<v>{NUM})\+ producers & brands with country", "producers"),
    floor("DATA_DICTIONARY.md", "GI appellations floor", rf"the (?P<v>{NUM})\+ protected spirit appellations",
          "gi_appellations", optional=True),
    floor("DATA_DICTIONARY.md", "bottlings floor", rf"(?P<v>{NUM})\+ bottlings: type", "spirits"),
    floor("DATA_DICTIONARY.md", "price_benchmarks rows floor", rf"(?P<v>{NUM})\+ rows of monthly distillery auction",
          "price_rows"),
    floor("kaggle/dataset-metadata.json", "bottlings floor", rf"\*\*(?P<v>{NUM})\+\*\* spirits & bottlings", "spirits"),
    floor("kaggle/dataset-metadata.json", "producers floor", rf"\*\*(?P<v>{NUM})\+\*\* distilleries", "producers"),
    floor("kaggle/dataset-metadata.json", "countries floor", rf"\*\*(?P<v>{NUM})\+\*\* countries of origin",
          "countries"),
    floor("kaggle/dataset-metadata.json", "distillery-months floor",
          rf"\*\*(?P<v>{NUM})\+ distillery-month auction-price index values\*\*", "price_distillery_months"),
    floor("kaggle/dataset-metadata.json", "price rows floor", rf"shipped as \*\*(?P<v>{NUM})\+\*\* price rows",
          "price_rows"),
    floor("kaggle/dataset-metadata.json", "GI appellations floor", rf"\*\*(?P<v>{NUM})\+\*\* protected spirit-drink GI",
          "gi_appellations", optional=True),
    floor("SAMPLE_PREVIEW.md", "distillery-months floor", rf"(?P<v>{NUM})\+ distillery-month auction-price index",
          "price_distillery_months"),
]


def floor_values(data):
    t = data["totals"]
    values = {k: t[k] for k in ("spirits", "producers", "price_rows", "price_distillery_months")}
    values["countries"] = t["producer_countries"] - t["producer_countries_off_only"]
    if "gi_appellations" in t:
        values["gi_appellations"] = t["gi_appellations"]
    return values


def check_floors(root, data):
    """Return problems: a floor that is missing, repeated, or above the data.json value."""
    values, problems = floor_values(data), []
    for r in FLOORS:
        path = root / r["file"]
        if not path.exists():
            problems.append(f"{r['file']}: file missing")
            continue
        text = read(path)
        matches = list(r["rx"].finditer(text))
        if len(matches) != r["count"]:
            problems.append(f"{r['file']}: {r['label']}: expected {r['count']} occurrence(s), found {len(matches)} "
                            f"(sentence reworded? update it or FLOORS in scripts/check_claims.py)")
            continue
        if r["key"] not in values:  # optional key absent from an older data.json
            continue
        for m in matches:
            if int(m.group("v").replace(",", "")) > values[r["key"]]:
                line = text.count("\n", 0, m.start("v")) + 1
                problems.append(f"{r['file']}:{line}: {r['label']}: states {m.group('v')}+, data.json says "
                                f"{grouped(values[r['key']])}; lower the floor by hand")
    return problems


def stale_wording(root, data):
    problems = []
    snap = dt.date.fromisoformat(data["snapshot"])
    if (snap.year, snap.month) >= (2026, 11) and data.get("producer_country_rule") != "stated":
        problems.append("data.json: a 2026.11+ snapshot without \"producer_country_rule\": \"stated\": its Open Food "
                        "Facts producers still carry sold-in countries, but DATA_DICTIONARY.md, SOURCES.md and CHANGELOG.md "
                        "describe stated origins from 2026.11 (ship the private fix, or reword those files)")
    for applies, name, phrase, todo in STALE:
        path = root / name
        if applies(data) and path.exists() and phrase in read(path):
            problems.append(f"{name}: still says \"{phrase}\": {todo}")
    return problems


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")  # English, whatever the OS locale (strftime %B is locale-dependent)


def month(d, short=False):
    name = MONTHS[d.month - 1]
    return f"{name[:3] if short else name} {d.year}"


def grouped(n, sep=","):
    return f"{n:,}".replace(",", sep)


def floor_pct(part, whole):
    return str(part * 100 // whole)


def expected_values(data):
    t = data["totals"]
    first = dt.date.fromisoformat(t["price_first"])
    last = dt.date.fromisoformat(t["price_last"])
    snap = dt.date.fromisoformat(data["snapshot"])
    abv_max = float(data["abv"]["max"])
    exp = {
        "spirits": grouped(t["spirits"]),
        "producers": grouped(t["producers"]),
        "producers_url": grouped(t["producers"], "%2C"),
        "price_rows": grouped(t["price_rows"]),
        "price_distillery_months": grouped(t["price_distillery_months"]),
        "price_distilleries": grouped(t["price_distilleries"]),
        "abv_n": grouped(data["abv"]["denominator"]),
        "months": str((last.year - first.year) * 12 + last.month - first.month + 1),
        "range_long": f"{month(first)} → {month(last)}",
        "range_short": f"{month(first, True)} → {month(last, True)}",
        "years": f"{first.year}→{last.year}",
        "range_iso": f"{first.year}-{first.month:02d} → {last.year}-{last.month:02d}",  # homepage counts table
        "first_year": str(first.year),
        "last_year": str(last.year),
        "years_url": f"{first.year}%E2%86%92{last.year}",
        "edition": f"{snap.year}.{snap.month:02d}",
        "snapshot_date": data["snapshot"],  # the refresh date: homepage "last update" + Dataset dateModified
        "pct_abv": floor_pct(data["abv"]["denominator"], t["spirits"]),
        "pct_country": floor_pct(t["producers_with_country"], t["producers"]),
        "pct_founded": floor_pct(data["founded"]["denominator"], t["producers"]),
        # floored to a multiple of 5: 41 -> "40+" (2026.09), 19 -> "15+" (flagged edition)
        "countries_floor": str((t["producer_countries"] - t["producer_countries_off_only"]) // 5 * 5),
        "abv_max": f"{abv_max:g}",
    }
    if "volume_stated" in t:
        exp["volume_stated"] = grouped(t["volume_stated"])
        exp["pct_volume"] = floor_pct(t["volume_stated"], t["spirits"])
    if "gi_appellations" in t:  # data.json from a snapshot that flags the EU GI appellations
        exp["gi_floor"] = str(t["gi_appellations"] // 10 * 10)
        exp["gi_appellations"] = grouped(t["gi_appellations"])  # exact count, homepage overview + counts table
    for key in ("flavoured", "liqueur"):  # data.json from a snapshot with spirits.style
        if key in t:
            exp[key] = grouped(t[key])
    return exp


def read(path):
    with open(path, encoding="utf-8", newline="") as fh:  # newline="" keeps CRLF checkouts byte-stable
        return fh.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def check_sources(root, exp, fix):
    """Return (problems, fixed) for the English sources; with fix, rewrite wrong values."""
    problems, fixed = [], []
    texts = {}
    for r in RULES:
        path = root / r["file"]
        if r["file"] not in texts:
            texts[r["file"]] = read(path) if path.exists() else None
        text = texts[r["file"]]
        if text is None:
            problems.append(f"{r['file']}: file missing")
            continue
        matches = list(r["rx"].finditer(text))
        if len(matches) != r["count"]:
            problems.append(f"{r['file']}: {r['label']}: expected {r['count']} occurrence(s), found {len(matches)} "
                            f"(sentence reworded? update it or RULES in scripts/check_claims.py)")
            continue
        if r["key"] not in exp:  # optional key absent from an older data.json, or abv_n (see expected_values)
            continue
        want = exp[r["key"]]
        wrong = [m for m in matches if m.group("v") != want]
        if not wrong:
            continue
        if fix:
            for m in reversed(wrong):
                text = text[:m.start("v")] + want + text[m.end("v"):]
            texts[r["file"]] = text
            fixed.append(f"{r['file']}: {r['label']}: {wrong[0].group('v')} -> {want}")
        else:
            for m in wrong:
                line = text.count("\n", 0, m.start("v")) + 1
                problems.append(f"{r['file']}:{line}: {r['label']}: states {m.group('v')}, data.json says {want}")
    if fix:
        for name, text in texts.items():
            if text is not None and text != read(root / name):
                write(root / name, text)
    return problems, fixed


def check_locales(root, data):
    """The generated /<lang>/index.html hero strip must carry the same figures (locale-grouped)."""
    problems = []
    cfg_path = root / "i18n.config.json"
    if not cfg_path.exists():
        return problems
    locales = json.loads(read(cfg_path)).get("locales", [])
    for loc in locales:
        page = root / loc / "index.html"
        if not page.exists():
            continue
        sep = LOCALE_GROUP.get(loc)
        if sep is None:
            problems.append(f"{loc}/index.html: no thousands separator known for '{loc}' (add it to LOCALE_GROUP)")
            continue
        want = [grouped(data["totals"][k], sep) for k in HERO_KEYS]
        got = re.findall(r'class="stat-num">([^<]*)<', read(page))[:len(HERO_KEYS)]
        if got != want:
            problems.append(f"{loc}/index.html: hero states {' / '.join(got)}, expected {' / '.join(want)} "
                            f"(run: python scripts/i18n_common.py build)")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    ap.add_argument("--fix", action="store_true", help="rewrite the English sources to the data.json figures")
    ap.add_argument("--root", type=Path, default=BASE_DIR, help="site repo root (default: this repo)")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if hasattr(sys.stdout, "reconfigure"):  # a cp1252 Windows console cannot print "→"; escape it, never crash
        sys.stdout.reconfigure(errors="backslashreplace")

    data = json.loads(read(root / "stats" / "data.json"))
    exp = expected_values(data)
    problems, fixed = check_sources(root, exp, args.fix)
    problems += stale_wording(root, data)
    problems += check_floors(root, data)
    for line in fixed:
        print(f"fixed  {line}")
    if args.fix:
        if fixed:
            print("now run: python scripts/generate_seo_pages.py, then python scripts/i18n_common.py build "
                  "&& python scripts/i18n_common.py check, then python scripts/check_claims.py")
    else:
        problems += check_locales(root, data)

    print(f"claims vs stats/data.json (snapshot {data['snapshot']}, edition {exp['edition']}): "
          f"{exp['spirits']} spirits, {exp['producers']} producers & brands, {exp['price_rows']} price rows, "
          f"auctions {exp['range_short']}")
    if problems:
        for p in problems:
            print(f"ERROR  {p}")
        print(f"check_claims: {len(problems)} problem(s)" + ("" if args.fix else "; `--fix` rewrites wrong values"))
        return 1
    print(f"check_claims: {len(RULES)} rules, {len(FLOORS)} floors" + ("" if args.fix else " + locale hero strips")
          + ", 0 problems")
    return 0


if __name__ == "__main__":
    sys.exit(main())
