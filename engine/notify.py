"""
E4-S5: Tell the user when a payment is being checked or was blocked.

  approve : no message (too many messages and people stop reading them)
  verify  : "is being checked"
  block   : "was blocked. Was this you?"

What is left out on purpose:
  - links: scam messages contain links, so users should learn that ours never do
  - the risk score and reasons: they would help a thief stay under the limit
  - the one-time code: it is sent separately (engine/verify.py)

SIMULATED: nothing is sent. The message is added to `inbox`, a plain list the app can show. A real
bank would send it to the owner's registered phone, not only to the device that is paying.

Run a demo from the project root:
    venv\\Scripts\\python -m engine.notify
"""

from datetime import datetime

from engine.decide import decide

MAX_NAME = 40   # the receiver's name was typed by someone, so keep it short

TEXTS = {
    "verify": "is being checked. Finish the check in the app. We never ask for your code or PIN by "
              "phone or message.",
    "block": 'was blocked. No money has moved. Was this you? Open the app and choose "It was me" or '
             '"It wasn\'t me".',
}


def notify(decision, amount, receiver, now, inbox):
    """Add a message to `inbox` for a "verify" or "block" decision. Returns it, or None for "approve".

    `decision` is the answer of engine.decide.decide().
    """
    if decision["action"] == "approve":
        return None
    name = " ".join(receiver.split())[:MAX_NAME]   # one line only
    message = {
        "time": now.isoformat(timespec="seconds"),
        "channel": "SMS and push (simulated)",
        "text": f"SafePay: your payment of Rs {amount:,.2f} to {name} at {now:%H:%M} "
                f"{TEXTS[decision['action']]}",
    }
    inbox.append(message)
    return message


if __name__ == "__main__":
    inbox = []
    for score in (0.05, 0.5, 0.97):
        decision = decide(score, earlier_payments=100)
        message = notify(decision, 9000, "prize.claim@demobank", datetime.now(), inbox)
        print(f"score {score} -> {decision['action']}: {message['text'] if message else '(no message)'}")
