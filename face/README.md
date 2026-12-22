# face/
Layer 3: face enrollment (embeddings only), liveness check (blink / head turn) and face verification.
No photos are stored, except the disclosed security photo on high-risk blocks.

**Parked on 22 Dec 2026:** face is added last, after the rest of the project works. The app does not
use this folder now. Extra packages: face/requirements.txt.

app_parts/ holds the pieces that were taken out of the app:
- face_routes.py, liveness_log.py: backend routes (how to plug them in is at the top of face_routes.py)
- FaceCheck, EnrollCamera, LivenessCamera, LivenessLog (.jsx): go back in app/frontend/src/components/
- camera.js: goes back in app/frontend/src/, and camera.css goes at the end of index.css there
- SignUp, Blocked, ConsentBoxes (.jsx): the old versions with face steps and security photo consent, to copy from
- Pay.jsx (medium risk), TestLab.jsx and the names in dummyData.js, api.js and Dashboard.jsx also need the face step again
