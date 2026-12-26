# Product Backlog

Size: S = about half a day or less, M = about 1 day, L = 2 days or more.
Roles: user (payer), bank (runs the engine), admin (monitors the dashboard).

## Definition of Done (every story)
1. The code runs.
2. The code is commented so a student can explain it.
3. There is a small test or demo showing it working.
4. Metrics are recorded where relevant (in notebooks/ or the sprint log).
5. It is explained in plain words (what it does, why, limits).

## Sprint plan
| Sprint | Week | Epics |
|---|---|---|
| 1 | Week 1 | E1 Fraud scoring, then E2 Phishing scanner |
| 2 | Week 2 | E4 Decision engine + fallback flow |
| 3 | Week 3 | E5 Web app + dashboard, E6 Extras, then E3 Face, E7 Testing + report |

**Order changed on 22 Dec 2026:** E3 (face) is parked until E4, E5 and E6 work. Until then a one-time code
(OTP) is used wherever a story below says face check. (Face was connected to the app on 26 Dec 2026.) E5-S3's face step, the face endpoints in E5-S2 and
E6-S2 (security photo) wait for E3. The face code is kept in face/.

---

## E1 Fraud scoring (Sprint 1)

**E1-S1 (M)** As a bank, I want the transaction datasets loaded and cleaned so that models can be trained on them.
- Kaggle Credit Card Fraud and/or PaySim load from data/ without error.
- Class imbalance (fraud %) is printed and recorded.
- Data is split into train and test with the fraud ratio kept (stratified).

**E1-S2 (M)** As a bank, I want simulated location data so that location signals can be tested although the datasets have none.
- Synthetic users each have a home area and a travel history.
- Impossible-travel cases are injected and labelled.
- A short note states clearly that location is simulated.

**E1-S3 (M)** As a bank, I want transaction, device and location features built so that the model can see suspicious patterns.
- Features include amount jump, new/known receiver, recent burst, time of day, new device.
- Location features include distance from usual area, impossible travel, new city/country, travel mode on/off.
- Each feature has a one-line comment explaining it.

**E1-S4 (L)** As a bank, I want an XGBoost fraud model trained with imbalance handling so that fraud is caught with few false alarms.
- Class weights or SMOTE are applied on training data only.
- Precision, recall, F1 and PR-AUC are recorded (not accuracy).
- Result is compared with a simple baseline model.

**E1-S5 (S)** As a bank, I want an Isolation Forest so that unusual patterns unseen in training are flagged.
- It runs on the same features and gives an anomaly score.
- Its contribution to the final score is shown in a small comparison.

**E1-S6 (M)** As a bank, I want a predict function that returns a risk score from 0 to 1 so that the engine can use it.
- Input is one transaction (amount, receiver, device, time, location); output is a score in 0 to 1.
- The trained model loads from disk.
- Scoring takes well under 2 seconds.

## E2 Phishing scanner (Sprint 1, after E1)

**E2-S1 (M)** As a user, I want URL features extracted from text so that links can be judged without opening them.
- Features include IP in URL, no HTTPS, URL length, lookalike bank names, many dots/subdomains.
- Extraction never fetches or visits the URL.
- A few sample URLs print their features.

**E2-S2 (L)** As a user, I want a phishing model trained on URL data so that suspicious links get a probability.
- UCI Phishing Websites and/or the Kaggle URL dataset are used.
- Accuracy, precision, recall and F1 are recorded.
- Model is saved and reloads.

**E2-S3 (S)** As a user, I want blocklist and rule checks so that known-bad links are blocked even if the model is unsure.
- A local blocklist file (text) is checked first.
- Rule hits (IP in URL, no HTTPS, lookalike names) add to the result.
- A blocklisted URL returns "block" immediately.

**E2-S4 (M)** As a user, I want a predict function returning open, warn or block so that I am protected before opening a link.
- Below about 0.4 opens, about 0.4 to 0.85 warns, above about 0.85 or blocklisted blocks.
- Thresholds are tuned using precision and recall on test data and the reason is written down.
- Works on a few recent PhishTank URLs treated as text only.

## E3 Face verification + liveness (parked, done last)

**E3-S1 (M)** As a user, I want to enroll my face at sign-up so that I can be verified later.
- A few webcam captures are taken with my knowledge.
- Only the embedding is saved (encrypted), not the photos.
- Enrollment fails with a clear message if no face is found.

**E3-S2 (L)** As a bank, I want a liveness check (blink or head turn) so that printed photos and video replays are rejected.
- Eye aspect ratio from MediaPipe Face Mesh detects a blink.
- A live person passes; a printed photo and a screen replay are tested and the results recorded.
- The user gets a clear prompt ("please blink").

**E3-S3 (M)** As a bank, I want a live face matched with the enrolled embedding so that only the real user is approved.
- FaceNet/ArcFace embedding via DeepFace is compared by distance.
- The distance threshold is tuned and the false accept / false reject rates recorded.
- Output is match or no match, plus a reason.

**E3-S4 (S)** As a user, I want helpful feedback when the check fails so that I can retry successfully.
- Messages cover poor light, no face, and no blink.
- Feedback comes from simple checks (brightness, face found).

## E4 Decision engine + fallback flow (Sprint 2)

**E4-S1 (M)** As a bank, I want risk thresholds mapped to actions so that low risk is approved, medium needs a face check, and high is blocked.
- Below 0.3 approves, 0.3 to 0.96 asks for verification (one-time code for now), from 0.96 blocks. (Planned as about 0.7; changed after tuning, see the sprint log.)
- Thresholds are in one config place, easy to change.
- Tuning on test data is recorded and justified.

**E4-S2 (S)** As a bank, I want a payment from a warned link to get a higher score so that scam-driven payments are checked harder.
- A "came from warned link" flag raises the risk score by a set amount.
- The rule is commented and tested with two cases.

**E4-S3 (M)** As a user, I want 2-3 retries, then an OTP or PIN fallback, then a temporary hold so that I am never stuck at a dead end.
- Each failed check (one-time code for now, face later) gives feedback and one more try.
- After retries, the PIN is offered (OTP or PIN once face is added); after that a temporary hold with notification.
- A test walks through every path.

**E4-S4 (M)** As a user, I want "It was me / It wasn't me" on a blocked payment so that real payments still go through and stolen accounts get frozen.
- "It was me" needs face and OTP (OTP and PIN until face is added), then the payment goes through.
- "It wasn't me" freezes the account and asks for a credential reset.
- Both outcomes are logged.

**E4-S5 (S)** As a user, I want a notification when a payment is checked or blocked so that I know what happened.
- A simulated push/SMS message is produced for each medium/high decision.

## E5 Web app + dashboard (Sprint 3)

Front end is a React app (Vite) in app/frontend/. The Flask/FastAPI backend only serves JSON. E5-S0 can be built early with dummy data to visualise the flow.

**E5-S0 (M)** As a student, I want a React mock-up with dummy data so that I can see and show the payment flow before the real engine exists.
- Screens: sign-up/consent, pay, face-check prompt, blocked ("It was me / It wasn't me"), settings, dashboard.
- All data is hard-coded dummy data in one file, clearly marked as fake.
- Later it is switched to the real API with only small changes.

**E5-S1 (M)** As a user, I want a demo payment page so that I can make a dummy payment and see the engine work.
- I can enter receiver and amount and press Pay.
- The payment sends amount, receiver, device ID, time and location.
- The result (approved, face check, blocked) is shown. Money is dummy only.

**E5-S2 (M)** As a developer, I want the API endpoints so that the UI and engine talk to each other.
- POST /check-url, /score-transaction, /enroll-face, /verify-face, /decide and GET /dashboard respond.
- Each endpoint has a simple test call.

**E5-S3 (M)** As a user, I want sign-up with face enrollment and consent so that I know what is stored and why.
- Step 1 face enrollment with a blink check, step 2 consent for location and security photo.
- Consent choices are saved and respected.

**E5-S4 (M)** As an admin, I want a dashboard so that I can see transactions, blocked payments, false positives and risk trends.
- Shows counts and at least one risk-over-time chart.
- Reads from the stored decision log.

**E5-S5 (S)** As a bank, I want every decision logged so that outcomes can be reviewed and used for later retraining.
- Link result, risk score, location flags, face result and outcome are stored per transaction.

## E6 Extras (Sprint 3)

**E6-S1 (M)** As a user, I want travel mode with dates so that genuine travel is not flagged.
- Turning it on with dates changes the location features.
- The effect on false alarms is measured and recorded.

**E6-S2 (M)** As a bank, I want a consented security photo on high-risk blocks so that there is evidence.
- Taken only if the user consented, and the app tells the user at that moment.
- Stored for a limited time, then deleted.

**E6-S3 (S)** As a user, I want an Active Protection setting so that every in-app link is scanned before opening.
- Toggle in settings; when on, each link tap calls the link scanner.
- States the limitation: links in other apps are not seen.

**E6-S4 (S)** As a user, I want old location data deleted so that my privacy is protected.
- A cleanup removes location records older than the retention period.
- A test shows old rows are removed.

## E7 Testing + report (Sprint 3)

**E7-S1 (M)** As a student, I want end-to-end test cases so that I can show the whole system works.
- Cases: normal payment, medium risk with face pass, face fail with fallback, high risk block, warned link payment.
- Decision time is measured and stays under 2 seconds.

**E7-S2 (M)** As a student, I want all evaluation metrics collected so that the report uses real numbers.
- Fraud, phishing, face (accuracy, FAR/FRR, spoof rejection) and system metrics are in one table.
- Results are compared with the brief's targets honestly, including misses.

**E7-S3 (S)** As a student, I want the location features' effect on false alarms measured so that I can justify them.
- False positive rate is compared with and without location features.

**E7-S4 (M)** As a student, I want the report and viva notes written so that I can present the project.
- Limitations section matches the brief (dummy money, simulated location, in-app links only, etc.).
- Each module has a plain-words explanation.
- Form-1 and review deck updates (Active Protection, retry/fallback, "It was me / It wasn't me") are done only when requested.
