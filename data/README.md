# Data

## Source

**Bank Marketing** dataset, University of California, Irvine (UCI) Machine Learning Repository (dataset 222), donated in 2012.

- Dataset page: https://archive.ics.uci.edu/dataset/222/bank+marketing
- Zip archive: https://archive.ics.uci.edu/static/public/222/bank+marketing.zip
- DOI: https://doi.org/10.24432/C5K306
- Licence: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)

### Citation

Moro, S., Rita, P. and Cortez, P. (2014). *Bank Marketing* [Dataset]. University of California, Irvine (UCI) Machine Learning Repository. https://doi.org/10.24432/C5K306

Paper: Moro, S., Cortez, P. and Rita, P. (2014). A data-driven approach to predict the success of bank telemarketing. *Decision Support Systems*, 62, 22-31. https://doi.org/10.1016/j.dss.2014.03.001

## File in this folder

| File | What it is |
|---|---|
| `bank_marketing.csv` | The full version (bank-full.csv): 45,211 calls, 16 inputs and the target `y`. Rows are in date order, from May 2008 to November 2010. |

The notebook downloads the data with `ucimlrepo` (`fetch_ucirepo(id=222)`). This copy was saved from that download so the app and tests do not depend on the UCI server being up. It matches bank-full.csv from the zip row for row, with two differences that come from the repository itself:

- `unknown` is stored as a blank (missing) value in `job`, `education`, `contact` and `poutcome`;
- the `day` column is named `day_of_week`, although it holds the **day of the month** (1 to 31). The notebook renames it.

The smaller sample (bank.csv) and the bank-additional files are not used, and the versions are never combined.

## Columns

| Column | Meaning |
|---|---|
| age | Age in years |
| job | Type of job |
| marital | Marital status ("divorced" also covers widowed) |
| education | Highest education level |
| default | Has credit in default? |
| balance | Average yearly balance, in euros |
| housing | Has a housing loan? |
| loan | Has a personal loan? |
| contact | How the client was contacted (cellular, telephone) |
| day_of_week | Day of the month of the last contact |
| month | Month of the last contact |
| duration | Length of the last call, in seconds (only known after the call) |
| campaign | Number of contacts in this campaign, including the last one |
| pdays | Days since the client was last contacted in an earlier campaign (-1 means never) |
| previous | Number of contacts before this campaign |
| poutcome | Outcome of the earlier campaign |
| y | Did the client subscribe to a fixed deposit? (yes/no). The original data says "term deposit". |
