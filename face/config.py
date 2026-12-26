"""
All the settings of the face module in one place. Change a number here and the module follows.
"""

# The pretrained InsightFace model pack: a face finder (SCRFD) and a face recogniser (ArcFace).
# For non-commercial research only.
MODEL_PACK = "buffalo_l"

# Two faces count as the same person when their cosine similarity is at least this.
# Picked by hand, then measured with face/evaluate.py on 31 test people: 0 of 3325 stranger pairs
# accepted, 3 of 78 same-person pairs rejected. The tuning group suggested 0.254, but we keep the
# stricter 0.40: the test is small, and for payments accepting a stranger is the worse error.
MATCH_THRESHOLD = 0.40

# Enrollment. The two picture checks are sensible starting values chosen by hand.
ENROLL_PICTURES = 5          # good pictures needed; their embeddings are averaged
MIN_FACE_WIDTH = 100         # pixels; a smaller face means the user is too far away
BRIGHTNESS_RANGE = (50, 220) # average brightness of the face, from 0 (black) to 255 (white)

# Liveness.
# Passive check: InsightFace's own "standard" limit. relaxed = 0.80, strict = 0.99.
LIVENESS_THRESHOLD = 0.95
# The face before, during and after the action must be the same person. Lower than
# MATCH_THRESHOLD because a turned head looks less alike. Chosen by hand, not measured.
SAME_FACE_THRESHOLD = 0.25
LOOK_LIMIT = 10     # seconds to get one face looking straight at the camera
TIME_LIMIT = 8      # seconds to do the action
RETURN_LIMIT = 4    # seconds to look straight again afterwards

# Evaluation (face/evaluate.py).
# The threshold is chosen so that at most this share of stranger pairs is accepted in the
# tuning group. 0.001 = 1 in 1000. Strict, because for payments a false accept is the worse error.
MAX_FALSE_ACCEPT_RATE = 0.001
SPLIT_SEED = 42     # fixes the random split, so everyone gets the same groups
