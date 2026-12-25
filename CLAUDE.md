# Project rules: Intelligent Fraud Detection for Online Payment Transactions

Final year project (CSE, DSCET). A prototype payment app with dummy money and a three-layer fraud engine:
phishing link scanner, ML fraud scoring (with location signals), and risk-based face verification with liveness.

## How to work
- Keep code simple and commented so a student can explain every file in a viva. Prefer plain code over clever tricks.
- One module at a time. After each module, explain it in plain words (what it does, why, how it works).
- Do not create extra files or documents unless asked.
- Do not start coding a story until the user picks it.
- Follow the agile files: backlog in docs/BACKLOG.md, sprint notes in docs/SPRINT_LOG.md.

## Front end
- React (Vite) in app/frontend/ for the demo UI and dashboard; the Python backend only serves JSON. Needs Node.js.
- Keep components small and commented, with dummy data in one clearly marked file.

## Folder layout
phishing/ fraud/ face/ engine/ app/ (Python packages), data/ (not in Git), notebooks/, docs/.

## Privacy rules
- No hidden photo capture. The user consents at sign-up, and the app tells them whenever a security photo is taken.
- Store face embeddings only, never enrollment photos. The only photo kept is the disclosed security photo on high-risk blocks, for a limited time.
- Location is opt-in and coarse, recorded only on app open and on payment (no background tracking).
- Delete old location data after a short retention period.
- Face data used for testing is either self-collected with consent, or a public dataset whose licence allows it, with the source cited.

## Safety rules
- Never open real phishing URLs. Treat them as text only (feature extraction, never fetch or visit).

## Honesty
- Be honest about limitations: dummy money, simulated location data, scanner sees only in-app links,
  deepfakes/poor light/false rejects, phishing changes constantly, biometrics and location are sensitive.
- Report real metrics only. Targets in the brief are targets, not results. Fraud is under 0.2%, so never use accuracy for it
  (use precision, recall, F1, PR-AUC).
- Say when something would not work in the real world.
