"""
E4-S1 and E4-S2: The decision engine. Turns a risk score (0 to 1) into one action:

  approve : the payment goes through
  verify  : the user must prove who they are (a one-time code now, the face check later)
  block   : the payment is stopped

The score comes from fraud.predict.predict(). The limits are in engine/config.py.

Warned links (E4-S2): in many scams the user pays by themselves, from their own phone, after opening
a bad link. The fraud model cannot see that link, so the engine adds a fixed amount to the score.

Run a demo from the project root:
    venv\\Scripts\\python -m engine.decide
"""

from engine.config import APPROVE_BELOW, BLOCK_FROM, MIN_HISTORY, WARNED_LINK_BOOST


def decide(score, earlier_payments, from_warned_link=False):
    """Return {"action", "score", "reason"} for one payment.

    `earlier_payments` is how many payments this user made before this one.
    `from_warned_link` is True if the user opened a link that check_link() answered "warn" for,
    and then made this payment. The returned score includes the extra points.
    """
    # A broken score must never be approved by accident. This also catches "not a number" (NaN).
    if not 0 <= score <= 1:
        raise ValueError("score must be between 0 and 1")

    if from_warned_link:
        score = min(score + WARNED_LINK_BOOST, 1.0)   # a score never goes above 1

    if score < APPROVE_BELOW:
        action, reason = "approve", "Low risk"
    elif score < BLOCK_FROM:
        action, reason = "verify", "Medium risk"
    elif earlier_payments < MIN_HISTORY:
        action, reason = "verify", "High risk, but this user is too new to judge"
    else:
        action, reason = "block", "High risk"
    if from_warned_link:
        reason += ", came from a warned link"
    return {"action": action, "score": score, "reason": reason}


if __name__ == "__main__":
    # (model score, earlier payments, came from a warned link)
    for score, earlier, warned in [(0.05, 100, False), (0.5, 100, False), (0.97, 100, False), (0.97, 0, False),
                                   (0.05, 100, True), (0.2, 100, True), (0.9, 100, True)]:
        result = decide(score, earlier, warned)
        print(f"score {score:<5} after {earlier:>3} payments -> {result['action']:<8} ({result['reason']})")
