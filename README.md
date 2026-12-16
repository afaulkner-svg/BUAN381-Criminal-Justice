# Predictive Analytics in Criminal Justice: Federal Sentencing and Criminal Recidivism
BUAN/ECON 381 final project. `index.html` is the interactive, self-contained page (it works offline; all models are fit in JavaScript in the browser).

## Repository layout
| Path | Contents |
|---|---|
| `index.html` | The project page |
| `dataset_proposal.pdf` | The approved one-page dataset proposal |
| `data/raw/` | Untouched downloads: USSC FY2023 individual-offender CSV (zip), NIJ Recidivism Challenge CSV, codebooks |
| `data/cleaned/` | `sentencing_clean.csv`, `recidivism_clean.csv` (1,000 rows each, sampling seed 42) |
| `data/page_values.csv` | Default results exported from the page; the scripts compare against it |
| `scripts/prepare_data.py` | Rebuilds the cleaned files from the raw files |
| `scripts/replication.py`, `scripts/replication.R` | Independent re-implementations; each prints how many page values it reproduces |
| `codebook.md`, `prompt-log.md` | Variables and every cleaning decision; AI prompt log |

## How to run the scripts (all commands from the repository root)
**Python** (3.9+): `pip install numpy pandas scipy`, then
`python scripts/prepare_data.py` (optional: rebuilds the cleaned data; reads the 1.3 GB file in a stream, takes about a minute) and
`python scripts/replication.py`. Expected last line: `333 page values, 333 reproduced, 0 differ`.

**R** (4.0+, no packages needed): `Rscript scripts/replication.R`. Expected last line: `333 page values, 333 reproduced, 0 differ`. In RStudio or the R console, set the working directory to the unzipped project folder with `setwd("/path/to/folder")` and run `source("scripts/replication.R")`; the `Rscript` command is for a terminal, not the R console. If any `DIFF` lines print, report them.

**Page values:** open `index.html`, scroll to "Replication files" and click "Download page values (CSV)" to regenerate `data/page_values.csv` (the repository already contains the default one).

Defaults: seed 10, 70/30 split, 5 folds, 3 spline knots, k = 15, threshold 0.50.

## Publishing on GitHub Pages
1. Create a free account at github.com, click **New repository**, name it (for example `sentencing-recidivism-analytics`), choose Public, and create it.
2. Unzip the final project ZIP. On the new repository page click **uploading an existing file**, drag in the *contents* of the unzipped folder (`index.html`, `README.md`, `codebook.md`, `prompt-log.md`, `data`, `scripts`), and click **Commit changes**. The browser uploader accepts files up to 25 MB; the raw USSC zip is about 22 MB, so if the upload rejects it, install GitHub Desktop and use it instead.
3. Go to **Settings → Pages**. Under **Build and deployment** choose **Deploy from a branch**, branch `main`, folder `/ (root)`, and click Save.
4. After about a minute the page appears at `https://YOUR-USERNAME.github.io/REPOSITORY-NAME/`. Submit that link plus the repository link.
