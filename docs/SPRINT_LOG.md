# Sprint Log

Fill this in as each sprint runs. The "What I learned" part is your viva preparation.

## Sprint 1 (Week 1): E1 Fraud scoring, then E2 Phishing scanner
- **Goal:**
- **Stories picked:** E1-S4 (XGBoost fraud model), E1-S5 (Isolation Forest), E1-S6 (predict function), E2-S1 (URL features), E2-S3 (blocklist and rules), E2-S4 (open / warn / block)
- **E1-S4 metrics (PaySim, all 6.36M rows, stratified 80/20 test split, 1,643 test frauds; location/device SIMULATED):**
  - Baseline logistic: PR-AUC 0.621, precision 0.785, recall 0.615, F1 0.690
  - XGBoost (class weights): PR-AUC 0.849, precision 0.941, recall 0.747, F1 0.833 (threshold 0.994, tuned on validation split)
  - Caveat: simulated device/receiver signals (new_device, new_receiver) drive most of the score, so real-world results would differ.
- **E1-S5 metrics (same test split):**
  - PR-AUC: Isolation Forest alone 0.127, XGBoost alone 0.849, blend with 10% / 20% / 30% anomaly 0.837 / 0.825 / 0.812
  - Of 109 frauds XGBoost scores below 0.5, the top 5% anomaly scores catch 37 (flagging 63,123 payments); the top 1% catch 7 (flagging 12,482)
  - Result: blending lowers PR-AUC, so Isolation Forest should not be mixed into the risk score.
- **E1-S6 (predict function):** about 30-40 ms per score in the demo after the model is loaded.
  - Genuine test payments (1,270,881): 97.4% score below 0.3, 1.9% from 0.3 to 0.7, 0.7% above 0.7.
  - Fraud test payments (1,643): 4.6% below 0.3, 4.3% from 0.3 to 0.7, 91.2% above 0.7.
  - Limit (cold start): a usual Rs 42,000 payment to a known receiver scores 0.93 with no history, 0.61 with 30 earlier payments, 0.25 with 300. Training users had about 1,270 each. E4 must handle this.
- **E2 dataset:** Kaggle `msaosman/malicious-phish-csv` (data/malicious_phish.csv), 651,191 rows: benign 428,103, defacement 96,457, phishing 94,111, malware 32,520; 10,072 duplicate URLs.
  - Collection bias: a written `http(s)://` appears in 8.3% of benign but 26.4% of phishing URLs (`www.`: 3.1% vs 38.7%). E2-S2 must strip both before training and not use no_https.
- **E2-S2 metrics (510,109 cleaned URLs, 17.2% phishing; split with no website in both train and test; threshold 0.5):**
  - XGBoost on warning signs only (comparison): accuracy 0.825, precision 0.548, recall 0.172, F1 0.262. Too weak. Random split: F1 0.354.
  - **Saved model: logistic regression on character chunks + warning signs:** accuracy 0.868, precision 0.635, recall 0.630, F1 0.632. Random split: F1 0.808 (optimistic, same websites in train and test).
  - The choice was made by comparing options on the test split itself, so 0.632 is slightly optimistic.
  - Limits: safe home pages can be flagged (google.com 0.57); some chunks reflect the dataset's age and sources ("myspa", "2011" count as safe).
  - "Always safe" would score accuracy 0.828, so accuracy says little here.
- **E2-S3 (blocklist and rules, same new-website test split, 19,364 phishing and 88,210 benign):**
  - Blocklist (phishing/blocklist.txt, made-up demo entries) is checked first and returns "block". Rule points added to the model probability, chosen by hand: IP address +0.4, lookalike name +0.4 (changed to +0.2 in E2-S4), written http +0.05.
  - IP rule fires on 0.27% of phishing and 0.01% of benign. Lookalike rule fires on 0.59% of phishing and 1.05% of benign.
  - At threshold 0.5: model alone precision 0.635, recall 0.630, F1 0.632; with rules 0.630, 0.631, 0.630. At 0.4: 9,450 false alarms become 10,333 (recall 0.700 to 0.702).
  - Result: the rules do not improve the scores on this dataset. The http rule was not measured (schemes are removed from the data).
  - Known false alarm: kotaku.com is one letter from "kotak". Some "benign" rows look like phishing (paypal-activation.com), so labels are noisy.
- **E2-S4 (predict function: open below 0.4, warn from 0.4, block from 0.85 or blocklisted):**
  - Limits compared on a validation split (16% of links, websites not used for fitting): at 0.4 precision 0.700, recall 0.657, 5.4% of safe links flagged; at 0.85 precision 0.918, recall 0.275, 0.47% flagged (lookalike points 0.2).
  - Why 0.4 to warn: the user can still continue, so catching more matters; 0.3 adds 8 points of recall but flags 7.9% of safe links.
  - Why 0.85 to block: the user cannot continue, so precision must be above 0.9; 0.85 gives 0.918.
  - Lookalike points lowered 0.4 to 0.2: on validation, 0.4 dropped precision at the warn limit from 0.700 to 0.662 for 0.001 more recall.
  - Test split with the saved model: warn or block precision 0.587, recall 0.701, 10.8% of safe links flagged; block precision 0.843, recall 0.310, 1.3% flagged.
  - Test is clearly worse than validation (safe links flagged about twice as often), so results depend on which websites are met.
  - PhishTank verified list downloaded 22 Dec 2026 (data/phishtank.csv, text only): 41,006 URLs, 32.4% block, 40.3% warn, 27.3% open. Last 30 days (2,952 URLs): 22.7% block, 53.3% warn, 24.0% open.
  - So about 1 in 4 live phishing links would open. PhishTank has only phishing links, so it says nothing about false alarms.
- **Done:**
- **Blocked:**
- **What I learned (for the viva):**

## Sprint 2 (Week 2): E3 Face verification + liveness, then E4 Decision engine + fallback flow
- **Goal:**
- **Stories picked:**
- **Done:**
- **Blocked:**
- **What I learned (for the viva):**

## Sprint 3 (Week 3): E5 Web app + dashboard, E6 Extras, E7 Testing + report
- **Goal:**
- **Stories picked:**
- **Done:**
- **Blocked:**
- **What I learned (for the viva):**
