# Sprint Log

Fill this in as each sprint runs. The "What I learned" part is your viva preparation.

## Sprint 1 (Week 1): E1 Fraud scoring, then E2 Phishing scanner
- **Goal:**
- **Stories picked:** E1-S4 (XGBoost fraud model), E1-S5 (Isolation Forest), E1-S6 (predict function), E2-S1 (URL features), E2-S3 (blocklist and rules), E2-S4 (open / warn / block)
- **Retrained on 22 Dec 2026 (second version). The numbers below are the new ones.** Two mistakes in the first version:
  1. 5,000 simulated users shared 6.36M payments, about 40 a day each, so people who pay less often looked suspicious. Now 200,000 users, about one payment a day (32 in the 31 days). The number was chosen because it is realistic, not because of its score.
  2. The model learned from the few km of random noise in the simulated locations. An exact 0 km, or no shared location (filled in as 0), made a likely theft look safe: one example went from 0.97 to 0.32. Now distances below 50 km count as 0 (SAME_PLACE_KM in fraud/features.py).
  - Effect: PR-AUC fell from 0.849 to 0.787. The first number was flattered by very long user histories.
  - Genuine transfers with no payment in the last 6 hours, first version to second: known receiver checked 37.9% to 16.6% and blocked 1.4% to 0.5%; new receiver blocked 26.6% to 2.4%, but checked 71.7% to 82.0% (these used the 0.95 block limit).
  - The test split was looked at while finding these mistakes, so the test results may be slightly optimistic.
- **E1-S4 metrics (PaySim, all 6.36M rows, stratified 80/20 test split, 1,643 test frauds; location/device SIMULATED):**
  - Baseline logistic: PR-AUC 0.557, precision 0.652, recall 0.522, F1 0.580
  - XGBoost (class weights): PR-AUC 0.787, precision 0.906, recall 0.694, F1 0.786 (threshold 0.996, tuned on validation split)
  - Caveat: simulated device/receiver signals drive most of the score (new_device alone has 56% of the feature importance), so real-world results would differ.
- **E1-S5 metrics (same test split):**
  - PR-AUC: Isolation Forest alone 0.156, XGBoost alone 0.787, blend with 10% / 20% / 30% anomaly 0.757 / 0.729 / 0.703
  - Of 141 frauds XGBoost scores below 0.5, the top 5% anomaly scores catch 24 (flagging 63,518 payments); the top 1% catch 5 (flagging 12,553)
  - Result: blending lowers PR-AUC, so Isolation Forest should not be mixed into the risk score.
- **E1-S6 (predict function):** about 30-50 ms per score in the demo after the model is loaded.
  - Limits seen with the demo user: at 3 am even a usual Rs 500 payment scores 0.98 (night payments are rare and riskier in PaySim), and very small transfers score higher than large ones because PaySim has few of them.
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
- **Stories picked:** E3-S1 (face enrollment), E3-S2 (liveness), E4-S1 (thresholds to actions), E4-S2 (warned link raises the score), E4-S3 (retries, PIN, temporary hold), E4-S4 (It was me / It wasn't me), E4-S5 (notifications)
- **Change of plan (22 Dec 2026):** E3 is parked, not finished; face is added after the rest works. Its code stays in face/ (app pieces in face/app_parts/) and the notes below are kept. Medium-risk payments use a simulated one-time code for now.
- **E3-S1:** code and automated tests done (FaceNet512 via DeepFace, YuNet detector, 3 pictures, encrypted averaged embedding). Webcam enrollment with a real face not yet tried. No liveness check until E3-S2.
- **E3-S2:** code and automated tests done (MediaPipe Face Landmarker; blink by Eye Aspect Ratio plus a head turn to a random side, in random order; turning the wrong way fails). The blink-only idea was extended because a video replay can contain blinks.
  - Webcam results (to be filled in after testing, several tries each):
    - Live person: 1 of 1 passed (first try; more tries needed)
    - Photo, first version of the check: PASSED once (a failure; it should be rejected). Added two flat-picture checks (face height during a blink, nose pop-out during a turn, thresholds 10% and 0.07 untuned); retest: photo rejected 3 of 3 (2 timed out on the turn, 1 on the blink with eyes at 96% of normal; the pop-out check has not yet been exercised by a photo); live person passed 3 of 3 (eyes closed to 43%, 19% and 9% of normal, nose pop-out 0.16, 0.21 and 0.25)
    - Screen replay of a video: not yet tested
  - Blink limit tightened from 70% to 60% after a photo reached 79% (real blinks seen: 43%, 19%, 9%; one person only).
  - Thresholds (EAR 60% / 85% of the person's normal, nose position 0.32 / 0.68) are starting values, not yet tuned.
  - 22 Dec 2026: a screen replay PASSED the blink/turn check (1 of 1). Added DeepFace anti-spoofing (MiniFASNet) on trial: it is logged beside the check and does not yet change pass or fail.
  - Limits: a replay that happens to turn the correct way can pass (about 1 in 2), a live deepfake can follow the prompts, and poor light or glasses can cause false rejects.
- **E4-S1 (engine/decide.py, limits in engine/config.py: approve below 0.3, verify from 0.3, block from 0.96; numbers from the retrained model):**
  - Limits compared on a validation split (1,016,706 genuine, 1,314 fraud; location/device SIMULATED). Fraud and genuine payments at or above each limit: 0.2 = 95.0% and 8.77%; 0.3 = 93.4% and 5.86%; 0.7 = 86.1% and 1.17%; 0.96 = 77.0% and 0.09%.
  - Why 0.3 to verify: 0.2 catches 1.6 points more fraud but checks about half as many genuine payments again.
  - Why 0.96 to block, not the planned 0.7: at 0.7 only 9% of blocks would be fraud; 0.96 is the first limit tried where most are (53%; 47% at 0.95). Fraud from 0.3 to 0.96 still has to pass verification.
  - Why no blocks under 5 earlier payments: on validation 94 such blocks would be fraud and 254 genuine, so these are verified. The cost: real fraud on a new account only meets the one-time code.
  - Test split with the saved model (1,270,881 genuine, 1,643 fraud): genuine 93.76% approved, 6.17% verified, 0.07% blocked (911); fraud 5.4% approved (88 missed), 22.3% verified (367), 72.3% blocked (1,188).
  - The Pay screen does not use this yet (E5-S1); it still has the fake scores.
- **E4-S2 (warned link adds 0.2 to the score, WARNED_LINK_BOOST in engine/config.py):**
  - 0.2 was chosen by hand. No dataset links scam messages to payments, so it is not tuned and its effect on real scams is unknown.
  - What-if on the validation split, as if EVERY payment followed a warned link: genuine verified 5.80% to 14.28%, genuine blocked 0.06% to 0.72%; fraud approved 6.62% to 2.74%, fraud blocked 69.86% to 76.41%.
  - Limit: a payment the model scores below 0.1 is still approved after a warned link. The engine relies on the app to say the link was warned, and links opened in other apps are not seen.
- **E4-S3 (engine/verify.py):** one-time code (3 tries, each code lasts 5 minutes), then PIN (2 tries), then a 30 minute hold. Automated tests walk through every path.
  - The numbers were chosen by hand and are in engine/config.py.
  - The hold is for the user, not only the payment, so starting a new payment does not give new tries. The backend checks this before every payment (app/bank.py).
  - Limits: SMS and notification are only text. The PIN fallback helps when no SMS arrives, but a thief who knows the PIN can pass without the code. A scammer can also talk the user into giving the code.
  - The Pay screen does not use this yet; there, one wrong code still holds the payment.
- **E4-S4 (engine/blocked.py):** the question appears on the "Payment blocked" screen. "It was me" needs the one-time code AND the PIN (the PIN stands in for face until E3), then the payment is approved. "It wasn't me" freezes the account until a new password and PIN are set. Automated tests cover both.
  - "It wasn't me" also works while someone else is typing the code, because the owner and a thief may be on different devices.
  - Outcomes go to a list in memory; saving them is E5-S5.
  - Limits: a thief with both the phone and the PIN can still confirm. The reset does not check who is asking; a real bank must. Sending the question to the owner's registered phone is not built.
  - The Pay screen does not use this yet; there, "It was me" needs only the simulated code.
- **E4-S5 (engine/notify.py):** one simulated SMS/push message for each verify or block decision, none for approved payments. No links, risk score or one-time code in the text. Automated tests done.
  - Limits: nothing is really sent. A receiver name could still contain misleading words (it is only cut to one line of 40 characters).
  - The Pay screen does not use this yet; it shows its own fixed text.
- **Done:** E4-S1, E4-S2, E4-S3, E4-S4, E4-S5 (engine code and tests; connecting them to the app is E5)
- **Blocked:** (cleared) on 22 Dec 2026 Windows Smart App Control blocked TensorFlow, so DeepFace could not run; it was turned off on the development laptop.
- **What I learned (for the viva):**

## Sprint 3 (Week 3): E5 Web app + dashboard, E6 Extras, E7 Testing + report
- **Goal:**
- **Stories picked:** E5-S0 (React mock-up with dummy data)
- **E5-S0:** screens built (sign-up/consent, pay, messages with links, face check, blocked, settings, dashboard). All data, risk scores, link results, camera and SMS are simulated; no Python engine is connected. Clicked through in a browser on 22 Dec 2026.
- **E5-S2 (app/server.py, app/bank.py):** endpoints for check-url, score-transaction, decide, verify, it-was-me, it-wasnt-me, cancel, reset-account and dashboard, each with a test. The face endpoints wait for E3. A decision takes about 20 to 100 ms once the models are loaded (first use of the link scanner: 1.3 s).
  - Cancelling after a wrong code or PIN starts the hold, otherwise a thief could cancel and pay again for new tries.
  - Everything is in memory: a restart clears payments, holds and freezes. Saving is E5-S5. The Pay screen still uses fake scores (E5-S1).
  - The simulated code is sent back to the app so the demo can show it; a real bank must never do that.
  - Testing this story showed two mistakes in the simulated data of E1. Both are fixed and the model is retrained (see Sprint 1). The demo user now has 30 made-up earlier payments, one a day.
- **Done:**
- **Blocked:**
- **What I learned (for the viva):**
