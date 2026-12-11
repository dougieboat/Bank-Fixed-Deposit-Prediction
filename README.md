# Bank Fixed Deposit Prediction

Which clients should a bank call first when it markets a fixed deposit? This project uses the Bank Marketing data from the University of California, Irvine (UCI) Machine Learning Repository (45,211 calls from a Portuguese bank, May 2008 to November 2010) to find out who subscribes, and builds a model that scores each client **before** the call, so the call centre can start with the most promising clients.

A fixed deposit is money a client locks away with the bank for a set period at an agreed interest rate. In Portugal, where this data comes from, the UK and Australia it is commonly known as a term deposit or fixed-term deposit; in the USA it is commonly known as a time deposit or certificate of deposit (CD). The original dataset says "term deposit".

## Data Source

Moro, S., Rita, P. and Cortez, P. (2014). *Bank Marketing* [Dataset]. University of California, Irvine (UCI) Machine Learning Repository. https://doi.org/10.24432/C5K306. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- Dataset page: https://archive.ics.uci.edu/dataset/222/bank+marketing
- Paper: Moro, S., Cortez, P. and Rita, P. (2014). A data-driven approach to predict the success of bank telemarketing. *Decision Support Systems*, 62, 22-31. https://doi.org/10.1016/j.dss.2014.03.001

The notebook loads the data with the `ucimlrepo` package (`fetch_ucirepo(id=222)`). A comma-separated copy is kept in [data/bank_marketing.csv](data/bank_marketing.csv), and the notebook falls back to it if the UCI server cannot be reached. (The original `bank-full.csv` from UCI uses semicolons, so it opens in one column in Excel; `ucimlrepo` splits it correctly.) See [data/README.md](data/README.md) for the columns.

## About the Project

Only 11.7% of the calls in this data ended in a subscription, so most of the call centre's time went on clients who said no. If the bank knows in advance who is most likely to say yes, it can reach more subscribers with the same staff and leave the least likely clients for cheaper channels such as SMS or email.

The project covers the full workflow:

- a first look at the data, with checks on duplicates, codes and the time pattern;
- cleaning with fixed rules, with histograms before and after;
- a look at missing values and why they are missing;
- analysis of what goes with subscribing (job, age, money and loans, the contact channel, the number of calls and earlier campaigns);
- leakage and calendar checks, so the model only uses what is known before the call;
- a simple model (Naive Bayes) against a stronger one (XGBoost), compared with grouped and stratified cross-validation;
- tuning, a calibration check, calling rules, a final holdout test and an out-of-time check;
- a Streamlit app built on the one saved pipeline.

### Objectives

1. Find the client groups most and least likely to take a fixed deposit.
2. See how money matters, such as the account balance and loans, relate to saying yes.
3. See how the way the bank calls (the channel, the number of calls and earlier campaigns) relates to saying yes.
4. Build a model that gives each client a chance of saying yes, using only what is known before the call, and test it fairly on clients it has never seen.
5. Turn those chances into a simple calling rule that finds the most subscribers for a given number of calls.

## Live Streamlit App

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://bank-fixed-deposit-predictor.streamlit.app)

No installation needed: open the link in any browser, on a computer or a phone.

- **Check a client:** enter one client's details and press Check this client to see the chance of subscribing, with a call priority (High, Medium or Low), a suggested action and the main reasons behind the score.
- **Rank a call list:** upload a CSV with the original column names (or try the 300-client sample) to get the list sorted by chance, the subscriptions to expect and a download of the ranked list. The file is checked first and any problems are explained.
- **Who to call** (side panel): a set number of calls, call whenever a call pays for itself, or your own minimum chance. The app explains the rule in a sentence.
- **How good is the model?** and **About** tabs explain the results and the terms.
- **Theme:** Light, System or Dark from the icons at the top right (System follows your phone, computer or browser setting).

## Summary of Key Findings

- **A past success is the strongest signal.** Clients whose earlier campaign ended in a subscription subscribe again at 64.7%, more than five times the 11.7% average. Clients contacted before subscribe at 23.1%, against 9.2% for those never called.
- **Students, retirees and the over-60s say yes most.** Students 28.7%, retired clients 22.8% and clients aged 60 and over 33.6%, against 7.3% for blue-collar workers.
- **Savings help, loans hold clients back.** Clients with a housing loan subscribe at 7.7% against 16.7% without one; overdrawn clients at 5.6%, against 17.1% for balances of 2,001 to 5,000 euros.
- **Each extra call brings less.** 14.6% on the first call of a campaign, 7.9% at the fifth and 3.9% after more than ten.
- **Timing matters a lot.** The subscription rate rose from 5.1% in 2008 to 51.6% in 2010 as the bank made far fewer calls. The model's ranking survives this change, but its predicted totals do not, so they should be checked after each campaign.
- **Call length is leakage.** Calls over ten minutes end in a yes 48.4% of the time, but the length is only known after the call, so it was left out. Month and day were also left out after a check on later calls (see the notebook).

## Chosen Model & Metrics

**XGBoost**, no rebalancing, tuned (200 trees, 6 levels deep, 60% of the columns per tree). Its raw chances were already accurate, so no calibration step was added. Results on 9,042 holdout clients that the model never saw (no identical twin in training either):

| Measure | Result | What it means |
|---|---|---|
| PR-AUC | 0.391 | Ranking quality on the rare subscribers; random calling would score 0.117 |
| ROC-AUC | 0.753 | Picks the subscriber over the non-subscriber about 75% of the time |
| Top 20% of the list | 53% of subscribers | Calling a fifth of the list, best scores first, reaches over half the subscribers |
| Top 30% of the list | 64% of subscribers | Random calling would reach 30% |
| Expected vs actual subscribers | 1,072 vs 1,058 | Inside the 95% range of 1,017 to 1,126 |
| Brier score | 0.087 | Average squared gap between the predicted chance and what happened |

In cross-validation XGBoost scored a PR-AUC of 0.402 against 0.320 for Naive Bayes, and tuning took it to 0.410.

## Project Deliverables

| Deliverable | Where |
|---|---|
| Executed notebook (analysis, modelling and checks) | [notebooks/bank_fixed_deposit_prediction.ipynb](notebooks/bank_fixed_deposit_prediction.ipynb) |
| Detailed report (PDF) | [docs/Bank_Fixed_Deposit_Report.pdf](docs/Bank_Fixed_Deposit_Report.pdf) |
| Slide deck | [presentation/Bank_Fixed_Deposit_Prediction.pptx](presentation/Bank_Fixed_Deposit_Prediction.pptx) |
| Live app | https://bank-fixed-deposit-predictor.streamlit.app |
| Saved model and metadata | [model/](model/) |
| Sample call list for the app | [data/sample_call_list.csv](data/sample_call_list.csv) |

### Repository structure

```
data/           bank_marketing.csv, sample_call_list.csv, data notes
notebooks/      the executed notebook, its figures/ and outputs/
src/            config, cleaning, pipeline, batch checks and the train script
model/          saved pipeline (.joblib) and model_metadata.json
app/            Streamlit app
presentation/   slide deck, its build script and insights.json
docs/           PDF report and its build script
tests/          pytest suite
```

## How to Run Locally

You need Python 3.14.

```bash
git clone https://github.com/dougieboat/bank-fixed-deposit-prediction.git
cd bank-fixed-deposit-prediction
python -m venv .venv
.venv\Scripts\activate          # on macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Run the app:

```bash
streamlit run app/streamlit_app.py
```

Rebuild the app's model from the notebook's settings (it checks that the new model gives the same holdout scores as the notebook), then run the tests:

```bash
python -m src.train
pytest
```

The notebook runs on its own: download just the `.ipynb` (or open it in Google Colab) and run every cell. It loads the data from this repository.

To rebuild the PDF report and the slide deck (the deck needs Node.js):

```bash
python docs/build_report.py
cd presentation && npm install && node build_presentation.js
```

## Licence

The code is under the [MIT licence](LICENSE). The data is shared by the University of California, Irvine (UCI) Machine Learning Repository under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see the data licence section of [LICENSE](LICENSE).
