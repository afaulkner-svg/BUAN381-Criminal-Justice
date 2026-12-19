# AI Prompt Log — BUAN/ECON 381 Final Project

**Project:** Predictive Analytics in Criminal Justice: Federal Sentencing and Criminal Recidivism

This document summarizes the AI-assisted development process using the instructor’s recommended prompt structure, adapted to the selected criminal justice datasets. 

## Prompt 1. Set the context and get a plan

Context: I am building a single-file interactive HTML activity for a predictive analytics course. It covers two tasks. The regression task predicts finite federal prison sentence length in months (SENTTOT) from final offense level (XFOLSOR), criminal history category (XCRHISSR), and age (AGE) using USSC FY2023 Individual Offender Datafile. The classification task predicts rearrest within three years (0/1) from prior felony arrests, prior misdemeanor arrests, prior felony convictions, age group, education score, and prison-years score using NIJ 2021 Recidivism Forecasting Challenge. My data files and codebook are attached, along with the project instructions.

Ask: Read the instructions and propose a build plan: the Parts of the page (0 through 9), the panels in each Part, and the JavaScript functions each panel needs. Do not write code yet.

Constraints: One .html file with its own CSS and JavaScript. No external libraries, no network requests, data embedded in the page.

Verify: List anything in the instructions that my data cannot support, and any question you need answered before we start.

## Prompt 2. Page skeleton and styles

Context: We agreed on the build plan above.

Ask: Write the page skeleton: a header, a navigation bar linking to Parts 0 through 9, an empty section for each Part, and my two datasets embedded as JavaScript arrays. Write the CSS for the whole page: headings, explanatory text, panels, controls, tables, and figure captions.

Constraints: Readable on a laptop and a phone. Controls are labeled and usable by keyboard. One color palette throughout: training data blue, holdout data red.

Verify: Tell me how to confirm the page opens offline with no console errors, and print the row and column counts of each embedded dataset to the console.

## Prompt 3. Shared tools

Context: The skeleton is working.

Ask: Add shared JavaScript helpers used by every panel: a seeded random number generator, a function that partitions rows into training and holdout sets for a given seed and training share, a function that assigns training rows to K folds, a function that standardizes inputs using training means and standard deviations, and chart helpers that draw scatter plots, histograms, bar charts, and line plots as SVG.

Constraints: Every panel that uses randomness has a seed field, a lock-seed checkbox that starts unchecked, and a Restore defaults link.

Verify: At seed 10, print the training row indices to the console, and add a button that downloads them as a CSV so my R and Python scripts can use the same rows.

## Prompt 4. Descriptive panels (Parts 1 and 5)

Context: Shared tools are working. My variable types and definitions are in the attached codebook.

Ask: Build the descriptive section for the regression and classification task: a data card, a variable table, a distribution explorer with a variable dropdown and summary statistics, and a correlation matrix with values printed in the cells. For regression, add an input-versus-output scatter with a dropdown for the input. For classification, add class counts, distributions split by class, and a two-input scatter colored by class.

Constraints: Histograms for numeric variables, bar charts for categorical variables. All charts update when a dropdown changes.

Verify: Print the mean, median, and standard deviation of every numeric variable so I can check them against my scripts.

## Prompt 5. Regression candidates and benchmark (Parts 2 and 3)

Context: My regression task predicts sentence length in months and has four segments. Segment 1: polynomials of degree 1 to 4 in one input, final offense level (XFOLSOR), the numeric input most highly correlated with the output. Segment 2: a natural cubic regression spline in that same input, with interior knots at evenly spaced quantiles of the training values (default 3 knots, boundary knots at the training minimum and maximum). Segment 3: a linear regression on final offense level (XFOLSOR), criminal history category (XCRHISSR), and age (AGE) with no nonlinear transformations. Segment 4: k-nearest neighbors (KNN) on the same inputs, predicting the numeric output, with default setting the default neighbor count in the activity. My error metric is RMSE, because it expresses prediction error in months and gives greater weight to large errors.

Ask: Estimate the models in segments 1 to 3 by least squares and the segment 4 model by its own training method, all on the training partition. Build a panel with seed, training share, and K controls that fills a benchmark table with expected in-sample error, K-fold cross-validated error, and holdout error for every model, all in my error metric. Highlight the polynomial degree with the lowest cross-validated error. Add a plot of the three errors against polynomial degree, grouped bars comparing the optimal polynomial, the spline, and the two multivariate models, a plot of the partition with blue dots for training and red triangles for holdout, checkboxes that overlay each bivariate fitted curve, a predicted-versus-actual plot for each multivariate model, and a control for the number of interior knots from 1 to 5 with the knots marked on the scatter. For the bivariate models, also draw a parameter space search diagram on standardized inputs: level curves of the cost over the intercept and slope of the degree-1 model, and over two coefficients I choose for the optimal polynomial with the others held at their estimates, with the least-squares solution marked and a gradient descent path from a starting guess and learning rate I can set.

Constraints: Everything recomputes when a control changes. All models use the same partition and the same folds. The segment 4 model uses the page seed for any random step. Show each model's equation or description and its parameter count.

Verify: At the default settings, print every coefficient, the knot positions, and all twenty-one error values to the console.

## Prompt 6. Classification candidates and benchmark (Parts 6 and 7)

Context: My classification candidates are the linear probability model, the logit model, and the probit model, all using the signal β₀ + β₁(prior felony arrests) + β₂(prior misdemeanor arrests) + β₃(prior felony convictions) + β₄(age group) + β₅(education score) + β₆(prison-years score), plus KNN classification with default setting the default neighbor count in the activity.

Ask: Estimate all four on the training partition in JavaScript. Estimate logit and probit by an iterative method run to convergence, and show the iteration count. Build the same benchmark panel as the regression task, reporting both accuracy at a 50% threshold and AUC for each model in-sample, cross-validated, and on the holdout rows, with grouped bars instead of a complexity plot. Add the diagnostics for the holdout rows: a labeled confusion matrix with accuracy, sensitivity, and specificity and a selector to switch among the four models, the four ROC curves overlaid on one plot with the random-ranking diagonal and each AUC in the legend, and a threshold slider that updates the matrix and moves a marker along each curve. On a scatter of two inputs I choose, shade each model's predicted regions blue and red.

Constraints: Report how many LPM fitted values fall below 0 or above 1. KNN classification must use the page's seed for any random step.

Verify: Print each model's coefficients or fitted structure, its confusion matrix, its accuracy, and its AUC on the holdout rows at the default settings.

## Prompt 7. Tuning and regularization (Parts 4 and 8)

Context: The regression and classification task has these models from the benchmark panel: polynomial, spline, multivariate linear regression, KNN regression, LPM, logit, probit, and KNN classification. I want to tune or regularize each one where that is possible.

Ask: Build one panel with a model selector. For each model with coefficients, standardize the inputs with training statistics, add a ridge / lasso toggle and a lambda slider on a grid that starts at 0, tune lambda by cross-validation using the same folds as before, and plot each coefficient against lambda. For the spline and both KNN models, tune the number of interior knots or neighbors, respectively over a grid by the same cross-validation instead. For every tuned model, plot expected in-sample error in blue and cross-validated error in red against the tuning value with a vertical line at the tuned value. For the bivariate regression models, draw the ridge or lasso constraint region for the current lambda on the parameter space map and mark the regularized solution where the cost contours touch it. Fill a summary table with one row per model: what was tuned, the tuned value, and the holdout error before and after.

Constraints: Do not penalize the intercept. At lambda = 0 the coefficients must equal the unregularized ones. If a model cannot be tuned or regularized, show "not applicable" in its row with the reason, and tell me why.

Verify: Print the tuned value and the holdout error before and after for each row of the table.

## Prompt 8. Replication scripts

Context: The page is complete. Here are the console values it prints at the default settings: [default values exported in data/page_values.csv].

Ask: Write one R script and one Python script that load my cleaned data and the exported training row indices, then reproduce every coefficient and every error in both benchmark tables and both regularization tables.

Constraints: Use the same fold assignments as the page. Comment every step.

Verify: Have each script print a table comparing its value, the page's value, and the difference, and flag any difference beyond three significant digits.

## Prompt 9. Explanatory text

Context: Here is the explanatory text I drafted for each Part, and my closing for Part 9: **Putting the two together**

The two tasks shared the same workflow. First, standardize with training data only. Then compare the candidates on identical folds, chosen by cross-validation. As a final step, use the holdout only to report.

Both show the usual pattern: in-sample error keeps improving with flexibility while out-of-sample error flattens or worsens, and tuning cannot necessarily improve predictive accuracy when the explanatory variables have limited predictive power.

Neither model establishes a causal relationship between the explanatory variables and the outcome or is suitable for deciding an individual's sentence or release; sentencing inputs are themselves court determinations, and recidivism labels carry the measurement problems above.

The problems differ in how the error is measured. Regression uses RMSE in months, while the classification problem uses accuracy and AUC.

### Regression: Federal sentencing

**Recommendation:** Based on the cross-validation results, KNN regression would be the recommended model for predicting federal sentence length. However, given it has a larger holdout error and similar performance of the polynomial models, a simpler model may be preferable if interpretability is important. These models could be used to study general sentencing patterns and identify cases that differ substantially from predicted outcomes, but should not be used to determine an individual's sentence.

### Classification: Criminal recidivism

**Recommendation:** The LPM was selected based on cross-validation accuracy and the tie-breaking rule, but logit may be more appropriate for practical application because its predicted probabilities remain between zero and one. The model should not be used independently to make decisions about parole or release because it has relatively low specificity and limited predictive accuracy. Instead, it could support research into recidivism patterns and the development of rehabilitation programs. Additional predictors and validation across different populations would be necessary before considering broad applicability..

Ask: Place my text at the top of the matching Parts and my closing in Part 9. Point out any number I quote that does not match what the page computes, and any statement that is conceptually wrong. Do not rewrite my text.

Constraints: Each of Parts 1 through 8 opens with a short explanation of what the panel shows and which controls to move. Explanations are in words and equations, with no code in the prose.

Verify: List every number quoted in my text beside the value the page computes at the default settings.

## Prompt 10. Final audit

Context: Attached are my finished page, both scripts, and the project instructions.

Ask: Audit the page against the six acceptance tests and the rubric. For each item, say pass or fail and quote the evidence.

Constraints: Do not fix anything yet. Report only.

Verify: Give me the list of failures in order of the points at risk.

Final editorial revision: ChatGPT verified the existing explanatory text and made suggestions for wording. It also standardized bold paragraph headings to colons.
