"""
E4-S3: What happens when the engine answers "verify".

  face set up:      face check (3 tries). If it fails or is skipped (no camera): code AND PIN.
  no face set up:   one-time code (3 tries). If it fails: PIN (3 tries).

The app asks for the PIN before EVERY payment (app/bank.py), so it says pin_given=True and the PIN is
not asked a second time. What is left is short:
  verify:           face, or the code if the face fails or is skipped
  blocked payment:  face AND code; without a face set up, the code
Running out of tries leads to a temporary hold (30 minutes). The user is never stuck: the hold ends
by itself. Without the face, the code alone is not enough: a thief who holds the unlocked phone
could skip the face and read the code on that same phone.

Blocked payments are stricter (need_both=True, see engine/blocked.py). Two proofs must be right,
and running out of tries at either one leads to the hold:
  face set up:      face AND code
  no face set up:   code AND PIN

This file does not look at any face. The app runs the check (face/) and reports the result here.
The numbers are in engine/config.py.

LIMIT: a thief who has the unlocked phone AND knows the PIN gets through a "verify" payment, because
the code arrives on that same phone. Only blocked payments insist on the face, if it is set up.

How the app uses it:
    check = Verification(pin_hash, now, face=True)
    check.submit_face(passed, message, now) # once for each face check
    # When check.code changes, the app "sends" the new code. It is None during the face step.
    check.submit("123456", now)             # once for each answer the user types
    check.on_hold(now)                      # ask this before the SAME USER's next payment, or a
                                            # thief could start a new payment to get new tries

SIMULATED: no SMS is sent. In real life the code must never be shown in the app itself.

Run a demo from the project root:
    venv\\Scripts\\python -m engine.verify
"""

import hmac
import secrets
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash   # comes with Flask

from engine.config import CODE_MINUTES, CODE_TRIES, FACE_TRIES, HOLD_MINUTES, PIN_TRIES


class Verification:
    """Remembers how far one user is in one verification."""

    def __init__(self, pin_hash, now, need_both=False, face=False, pin_given=False):
        self.pin_hash = pin_hash      # a hash: the PIN itself is never stored
        self.need_both = need_both    # True: two proofs are needed, and no step can be skipped
        self.face_passed = False
        self.pin_given = pin_given    # True: the right PIN was already typed for this payment
        self.failed = 0               # wrong answers so far, in all steps
        self.held_until = None
        self.code = None              # made when the code step starts
        # step: face -> code -> pin -> held, or passed
        if face:
            self.step, self.tries_left = "face", FACE_TRIES
        else:
            self.start_code(now)

    def start_code(self, now):
        self.step, self.tries_left = "code", CODE_TRIES
        self.new_code(now)

    def new_code(self, now):
        # "secrets" is made for security; the numbers from "random" can be predicted.
        self.code = f"{secrets.randbelow(1_000_000):06d}"
        self.code_ends = now + timedelta(minutes=CODE_MINUTES)

    def submit_face(self, passed, message, now):
        """One finished face check. `message` tells the user what went wrong, if it failed."""
        if self.step != "face":
            raise ValueError("There is no face check to finish.")
        if passed:
            self.face_passed = True
            if self.need_both:
                self.start_code(now)
                return self.reply("Your face matches. Now enter the code we sent you too.")
            self.step, self.tries_left = "passed", 0
            return self.reply("Thank you, it is confirmed.")
        self.failed += 1
        self.tries_left -= 1
        if self.tries_left == 0:
            return self.next_step(now)
        return self.reply(f"{message} Tries left: {self.tries_left}.")

    def skip_face(self, now):
        """The user has no camera or does not want to use it: go to the code."""
        if self.step != "face":
            raise ValueError("There is no face check to skip.")
        if self.need_both:
            raise ValueError("A blocked payment needs the face check.")
        self.replace_face(now)
        return self.reply(self.code_text())

    def code_text(self):
        return "Enter the code we sent you." if self.pin_given else "Enter the code we sent you, then your PIN."

    def replace_face(self, now):
        """No face proof, so ask for two others: the code AND the PIN."""
        self.need_both = True
        self.start_code(now)

    def submit(self, answer, now):
        """Check one answer (text). Returns {"step", "tries_left", "message"}."""
        if self.step not in ("code", "pin"):
            raise ValueError("This verification is already finished.")

        expired = self.step == "code" and now >= self.code_ends
        if not expired and self.is_right(answer):
            if self.step == "code" and self.need_both and not (self.face_passed or self.pin_given):
                self.step, self.tries_left = "pin", PIN_TRIES
                return self.reply("The code is right. Now enter your PIN too.")
            self.step, self.tries_left = "passed", 0
            return self.reply("Thank you, it is confirmed.")

        self.failed += 1
        self.tries_left -= 1          # an expired code also uses up a try
        if self.tries_left == 0:
            return self.next_step(now)
        if expired:
            self.new_code(now)
            return self.reply(f"That code was too old. We sent a new one. Tries left: {self.tries_left}.")
        name = "code" if self.step == "code" else "PIN"
        return self.reply(f"That {name} is not right. Check it and try again. Tries left: {self.tries_left}.")

    def is_right(self, answer):
        if self.step == "pin":
            return check_password_hash(self.pin_hash, answer)
        # compare_digest takes equally long for every wrong code, so timing gives no hints.
        return hmac.compare_digest(answer.encode(), self.code.encode())

    def next_step(self, now):
        """No tries left: go to the next way to prove it, if that is allowed, otherwise to a hold."""
        if self.step == "face" and not self.need_both:
            self.replace_face(now)
            return self.reply(f"The face check did not work. {self.code_text()}")
        if self.step == "code" and not self.need_both and not self.pin_given:
            self.step, self.tries_left = "pin", PIN_TRIES
            return self.reply("The code did not work. Enter your PIN instead.")
        self.start_hold(now)
        return self.reply(f"Payment on hold. No money has moved. You can pay again after "
                          f"{self.held_until:%H:%M}. If this was not you, change your PIN.")

    def start_hold(self, now):
        self.step = "held"
        self.held_until = now + timedelta(minutes=HOLD_MINUTES)
        return self.held_until

    def on_hold(self, now):
        return self.held_until is not None and now < self.held_until

    def reply(self, message):
        return {"step": self.step, "tries_left": self.tries_left, "message": message}


if __name__ == "__main__":
    now = datetime.now()
    check = Verification(generate_password_hash("4821"), now)
    print(f"Simulated SMS: your code is {check.code}")
    for answer in ("wrong", "wrong", "wrong", "0000", "0000"):
        result = check.submit(answer, now)
        print(f"typed {answer:<6} -> {result['step']:<5} {result['message']}")
    print("On hold now:", check.on_hold(now))
    print("On hold after the wait:", check.on_hold(now + timedelta(minutes=HOLD_MINUTES)))
