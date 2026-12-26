# face/

Layer 3 of the project: checks that the person at the camera is live and is the enrolled user.
It works on its own from the command line. It is **not connected to the app yet**: the app still asks
for a one-time code (see "Parked app parts" below).

## How it works

1. **Enrol** (`enroll.py`): after consent, the webcam takes 5 good pictures. Each face is turned into an
   embedding, a list of 512 numbers. The 5 embeddings are averaged and saved encrypted. No picture is saved.
2. **Liveness** (`liveness.py`): two checks, and both must pass.
   - Passive: a pretrained model scores how much the face looks real, not like a print or a screen.
   - Active: the user does one random action within 8 seconds: blink twice, turn left or turn right.
3. **Match** (`verify.py`): a picture from the same live session becomes an embedding and is compared with
   the saved one using cosine similarity. At 0.40 or more it counts as the same person.

The answer is `{passed, similarity, live_score, reason}`. The reason is one of `ok`, `no_face`,
`multiple_faces`, `not_live`, `challenge_failed`, `no_match`, `not_enrolled`. Retries and one-time codes
are the decision engine's job, not this module's.

Other files: `embedder.py` (face to embedding), `store.py` (encrypted saving), `config.py` (all settings),
`demo.py` (menu), `evaluate.py` (measures the matching), `antispoof.py` (older anti-spoofing trial, used
only by the parked app parts).

## How to run

From the project root, after installing `face/requirements.txt` and MediaPipe (the command is in that file):

    venv\Scripts\python -m face.demo          enrol, verify, delete
    venv\Scripts\python -m face.evaluate      about 4 minutes, needs photos in data/faces/<person>/
    venv\Scripts\python -m pytest face

## Results

Matching, measured by `evaluate.py` on 170 photos of 62 people. The limit was chosen on 31 people and the
errors were counted on the other 31.

| Model and limit | Strangers accepted | Real pairs rejected |
|---|---|---|
| ArcFace at 0.254 (chosen on the tuning group) | 0 of 3325 (0.00%) | 0 of 78 (0.00%) |
| **ArcFace at 0.40 (used)** | 0 of 3325 (0.00%) | 3 of 78 (3.85%) |
| Facenet512 at 0.622 (chosen on the tuning group) | 5 of 3325 (0.15%) | 34 of 78 (43.59%) |

- We use 0.40, not 0.254, on purpose. For payments a false accept is worse than a false reject, and this
  test is too small to trust the lower limit. 0.40 was picked by hand before the test, then measured.
- 0 errors in this test does not mean 0 errors in real life.
- Some test people had already been seen in an earlier trial run, so the test group was not fully fresh.
- Facenet512 got faces cut out by InsightFace's detector. It may do better with another set-up.

Liveness has **no measured error rate**. In informal tries, 2 of 2 video replays were rejected, one of them
because the picture could not be judged. That is far too few to claim that replays are stopped.

## Limitations

- **Small test group:** 62 people, photos only, compared one to one. The real check compares a webcam
  picture with an average of 5, which was not measured on a group.
- **No fairness test:** we did not measure whether errors differ by skin tone, age or gender.
- **Poor light, glasses and cheap cameras** can cause a real user to be rejected.
- **Deepfakes are not reliably stopped.** A live deepfake can follow the instructions. One fed in through a
  virtual camera never shows a screen at all.
- **Video replay:** a recording has about 1 chance in 3 of showing the right action. Then only the
  passive check is left.
- **Masks and identical twins** were not tested.
- **Biometrics are sensitive:** a face cannot be changed like a password. The embedding is encrypted, but the
  key is on the same computer, so it does not protect against someone who can use that account.
- **Licence:** the InsightFace pretrained models are for non-commercial research only, so a real payment
  app could not use them without a separate licence. The liveness add-on states no licence at all.

## Citations

Models:
- **ArcFace** (face recognition): J. Deng, J. Guo, N. Xue, S. Zafeiriou, "ArcFace: Additive Angular Margin Loss
  for Deep Face Recognition", CVPR 2019, pp. 4685-4694. https://doi.org/10.1109/CVPR.2019.00482
- **SCRFD** (face detection): J. Guo, J. Deng, A. Lattas, S. Zafeiriou, "Sample and Computation Redistribution for
  Efficient Face Detection", ICLR 2022. https://arxiv.org/abs/2105.04714
- **buffalo_l** (the pack holding both): InsightFace project. Non-commercial research only.
  https://github.com/deepinsight/insightface
- **InsightFace liveness add-on:** no licence stated.
  https://github.com/deepinsight/insightface-model-addons
- **Facenet512** (comparison only): F. Schroff, D. Kalenichenko, J. Philbin, "FaceNet: A Unified Embedding for Face
  Recognition and Clustering", CVPR 2015, pp. 815-823. https://arxiv.org/abs/1503.03832
- **MediaPipe Face Landmarker** (478 face points): Google.
  https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker
- **Eye Aspect Ratio** (blink method): T. Soukupova, J. Cech, "Real-Time Eye Blink Detection using Facial
  Landmarks", 21st Computer Vision Winter Workshop, 2016.
  https://vision.fe.uni-lj.si/cvww2016/proceedings/papers/05.pdf

Libraries (licences are for the code, not the models):

| Library | Version | Used for | Licence |
|---|---|---|---|
| InsightFace | 2.2 | detection, embeddings, passive liveness | MIT |
| ONNX Runtime | 1.32.0 | runs the InsightFace models | MIT |
| MediaPipe | 1.5.0 | face points for the active check | Apache 2.0 |
| OpenCV | 4.11.0.86 | webcam and pictures | Apache 2.0 |
| NumPy | 2.1.3 | calculations | BSD |
| cryptography | 51.0.1 | encrypts the embeddings | Apache 2.0 or BSD |
| DeepFace | 0.0.106 | runs Facenet512 for the comparison | MIT |
| TensorFlow, tf-keras | 2.19.1, 2.19.0 | needed by DeepFace | Apache 2.0 |
| pytest | 9.2.0 | tests | MIT |

- MediaPipe paper: C. Lugaresi et al., "MediaPipe: A Framework for Building Perception Pipelines", 2019.
  https://arxiv.org/abs/1906.08172
- DeepFace paper: S. Serengil, A. Ozpinar, "Boosted LightFace: A Hybrid DNN and GBM Model for Boosted Facial
  Recognition", Gazi University Journal of Science 39(1), pp. 452-466, 2026. https://doi.org/10.35378/gujs.1794891

Test photos: a folder named "AxonLabs_NIST_samples" (62 people, 3 photos each; 170 of 186 usable).
**The source link and licence are not confirmed yet.** Do not publish the results until they are.

## Parked app parts

`app_parts/` holds the pieces that were taken out of the app on 22 Dec 2026. They were written for the older
version of this module (for example, EnrollCamera takes 3 pictures but enrolment now needs 5), so they need
updating before use.
- face_routes.py, liveness_log.py: backend routes (how to plug them in is at the top of face_routes.py)
- FaceCheck, EnrollCamera, LivenessCamera, LivenessLog (.jsx): go back in app/frontend/src/components/
- camera.js: goes back in app/frontend/src/, and camera.css goes at the end of index.css there
- SignUp, Blocked, ConsentBoxes (.jsx): the old versions with face steps and security photo consent, to copy from
- Pay.jsx (medium risk), TestLab.jsx and the names in dummyData.js, api.js and Dashboard.jsx also need the face step again
