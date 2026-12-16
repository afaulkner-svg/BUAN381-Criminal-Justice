# Codebook: data sources and every cleaning step

Project: Predictive Analytics in Criminal Justice: Federal Sentencing and Criminal Recidivism (BUAN/ECON 381).
Raw files are saved untouched in `data/raw/`. Cleaned files are in `data/cleaned/`. Every step below is performed by `scripts/prepare_data.py`.

## Task 1. Regression: federal prison sentence length
**Prediction problem.** Predict federal prison sentence length from offender and offense characteristics in order to inform sentencing research and correctional resource planning.

**Source.** U.S. Sentencing Commission (USSC), Individual Offender Datafile, Fiscal Year 2023 (<https://www.ussc.gov/research/datafiles/commission-datafiles>). *Who/how:* the Commission collects and codes information from the sentencing documents that federal courts submit. *When:* cases sentenced in fiscal year 2023 (October 1, 2022 to September 30, 2023). *Raw file:* `data/raw/opafy23nid_csv.zip` (one row per sentenced offender, 64,124 rows). The USSC variable codebook (included in data/raw/USSC_Public_Release_Codebook_FY99_FY25.pdf) was used for variable definitions.

**Variables used**

| Variable | Role | Type | Definition |
|---|---|---|---|
| SENTTOT | output | numeric, months | Total prison sentence in months; 0.03 means about one day (time served) |
| XFOLSOR | input (primary) | numeric | Final offense level determined by the court (guideline offense severity) |
| XCRHISSR | input | ordinal 1–6, entered as a numeric score | Final criminal history category |
| AGE | input | numeric, years | Age of the offender at sentencing |
| USSCIDN | identifier | integer | USSC case identifier, kept for traceability and not used as an input |

**Cleaning steps (in order)**

| Step | Rows after | Rows dropped | Why |
|---|---|---|---|
| Raw file | 64,124 | | |
| Drop rows with missing SENTTOT | 59,267 | 4,857 | No prison term, or the term could not be determined, so there is no output to predict |
| Drop rows missing XFOLSOR, XCRHISSR or AGE | 58,663 | 604 | Inputs must be observed; no values were imputed |
| Drop TOTPRISN = 9996 (life), 9997 (prison with no term stated), 9998 (death) | 58,480 | 183 (182 + 1 + 0) | These are codes, not lengths in months, so the output is not a number of months; the study covers finite terms |
| Random sample of 1,000 (`pandas.DataFrame.sample`, `random_state=42`) | 1,000 | 57,480 | Live browser estimation needs a small sample |

Other decisions: no variables were renamed; the columns were converted to numbers (ID, offense level, criminal history and age to integers); long finite terms above 470 months are real values and are kept (maximum in the sample: 720); 63 sample rows have SENTTOT = 0.03 and are kept; criminal history category is entered as a 1–6 score and treated as numeric, which assumes equal steps between categories.

**Leakage.** The prediction moment is after the court has calculated the guideline offense level and criminal history category and before the sentence is imposed. The three inputs are all determined at that point. Every other USSC variable that records or is derived from the sentence itself (for example the sentence components and time-served variables) was left out.

## Task 2. Classification: rearrest within three years
**Prediction problem.** Predict whether an individual will be rearrested within three years of release using information available at release in order to inform aggregate reentry program planning.

**Source.** National Institute of Justice (NIJ), 2021 Recidivism Forecasting Challenge (<https://nij.ojp.gov/funding/recidivism-forecasting-challenge>). *Who/how:* administrative records on persons released from Georgia prison to parole supervision, combining parole-board records with Georgia Crime Information Center (GCIC) fingerprintable arrest history, as described in the NIJ codebook. *When:* persons released January 1, 2013 through December 31, 2015, followed for three years. *Raw file:* `data/raw/nij-challenge2021_full_dataset.csv` (25,835 rows; the NIJ codebook lists IDs up to 26,761, so the public file is a subset). The NIJ codebook is `data/raw/nij_codebook.pdf`.

**Variables used**

| Cleaned name | Raw name | Role | Coding |
|---|---|---|---|
| Recidivism_Within_3years | Recidivism_Within_3years | output | 1 = a new felony or misdemeanor **arrest** within 3 years of supervision start, 0 = no arrest (rearrest, not conviction) |
| Prior_Arrest_Episodes_Felony | same | input | Count of prior felony arrest episodes, 0–10 (10 = 10 or more) |
| Prior_Arrest_Episodes_Misd | Prior_Arrest_Episodes_Misd | input | Count of prior misdemeanor arrest episodes, 0–6 (6 = 6 or more) |
| Prior_Conviction_Episodes_Felony | same | input | Count of prior felony conviction episodes, 0–3 (3 = 3 or more) |
| Age_Group | Age_at_Release | input | Age group at release, scored 1 = 18–22, 2 = 23–27, 3 = 28–32, 4 = 33–37, 5 = 38–42, 6 = 43–47, 7 = 48 or older |
| Education_Score | Education_Level | input | 1 = less than high school diploma, 2 = high school diploma, 3 = at least some college |
| Prison_Years_Score | Prison_Years | input | 0 = less than 1 year, 1 = 1–2 years, 2 = greater than 2 to 3 years, 3 = more than 3 years |
| ID | ID | identifier | Kept for traceability, not used as an input |

**Cleaning steps (in order)**

| Step | Rows after | Rows dropped | Why |
|---|---|---|---|
| Raw file | 25,835 | | |
| Random sample of 1,000 from all rows (`random_state=42`) | 1,000 | 24,835 | Live browser estimation needs a small sample. The Challenge's own Training_Sample flag was ignored; the partition used here is made on the page |

Other decisions: **missing values:** none in the variables used (checked in the raw file), so no rows were dropped or imputed; missing values exist only in columns that were excluded below; **recoded:** Yes/No outcome to 1/0; count labels such as "10 or more" to their number; the three ordered groups to the scores above, which assumes equal steps (rearrest rates are not steadily rising or falling across education levels, so that coding is an approximation); **renamed:** Age_at_Release to Age_Group, Education_Level to Education_Score, Prison_Years to Prison_Years_Score.

**Leakage and excluded variables.** Kept only information known at release. Removed as leakage: everything measured during parole supervision (violations, drug tests, delinquency reports, program attendance, residence changes, employment, parole conditions, first supervision risk score and level) and the year-by-year arrest flags (Recidivism_Arrest_Year1, Year2, Year3), which are parts of the outcome. Gender and race were deliberately not used as inputs. Other available prison and prior-history variables were not used to keep the model small and comparable with the proposal.

## Descriptive statistics of the cleaned samples (for checking against the scripts)
Regression sample (n = 1000):

| Variable | Mean | Median | SD | Min | Max |
|---|---|---|---|---|---|
| SENTTOT | 56.0946 | 30 | 70.1616 | 0.03 | 720 |
| XFOLSOR | 20.2190 | 19 | 9.6133 | 1 | 43 |
| XCRHISSR | 2.6040 | 2 | 1.7304 | 1 | 6 |
| AGE | 37.8530 | 37 | 10.9306 | 18 | 79 |

Classification sample (n = 1000; share rearrested = 0.569):

| Variable | Mean | Median | SD | Min | Max |
|---|---|---|---|---|---|
| Recidivism_Within_3years | 0.5690 | 1 | 0.4955 | 0 | 1 |
| Prior_Arrest_Episodes_Felony | 5.7440 | 5 | 3.1331 | 0 | 10 |
| Prior_Arrest_Episodes_Misd | 3.3790 | 3 | 2.2787 | 0 | 6 |
| Prior_Conviction_Episodes_Felony | 1.4400 | 1 | 1.1661 | 0 | 3 |
| Age_Group | 3.9030 | 4 | 1.8620 | 1 | 7 |
| Education_Score | 1.7720 | 2 | 0.7159 | 1 | 3 |
| Prison_Years_Score | 1.2870 | 1 | 1.1045 | 0 | 3 |

## Partition and sampling defaults
Sampling seed 42. On the page: partition seed 10, 70/30 training/holdout (700/300), five-fold cross-validation, classification threshold 0.50.
