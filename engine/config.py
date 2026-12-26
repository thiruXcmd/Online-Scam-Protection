"""
All the limits of the decision engine in one place. Change a number here and the engine follows.

How they were chosen: engine/tune_thresholds.py, results in docs/SPRINT_LOG.md (E4-S1).
"""

APPROVE_BELOW = 0.3   # a score below this is approved
BLOCK_FROM = 0.96     # a score from here is blocked; anything in between must be verified

# With fewer earlier payments than this, the model knows too little about the user and most
# of its blocks are wrong. Such a payment is verified instead of blocked.
MIN_HISTORY = 5

# E4-S2: added to the score when the payment follows a link our scanner warned about.
# Chosen by hand: no dataset links scam messages to payments, so it cannot be tuned.
WARNED_LINK_BOOST = 0.2

# E4-S3: verification tries. All chosen by hand as sensible starting values.
FACE_TRIES = 3      # tries at the face check, if the user has set up their face
CODE_TRIES = 3      # tries at the one-time code
PIN_TRIES = 2       # then tries at the PIN
CODE_MINUTES = 5    # a one-time code stops working after this
HOLD_MINUTES = 30   # then the user cannot pay for this long

# E4-S4: rules for the new password and PIN after "It wasn't me".
MIN_PASSWORD_LENGTH = 8
PIN_LENGTH = 4
