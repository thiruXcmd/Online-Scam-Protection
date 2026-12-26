"""
E4-S4: "It was me" / "It wasn't me" on a blocked payment.

Where the user sees it: on the "Payment blocked" screen, right after pressing Pay. A real bank would
also send the question to the owner's registered phone, in case a thief is paying from another one.

  "It was me"     anyone can press this, so it proves nothing. The face check AND the one-time code
                  are both needed, then the payment goes through. A user who has not set up their
                  face needs the code AND the PIN.
  "It wasn't me"  the account is frozen at once, until a new password and PIN are set.

Every outcome is added to `log`, a plain list for now (saving it to a database is E5-S5).

Run a demo from the project root:
    venv\\Scripts\\python -m engine.blocked
"""

from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash   # comes with Flask

from engine.config import MIN_PASSWORD_LENGTH, PIN_LENGTH
from engine.verify import Verification


class Account:
    """The security part of one user's account. Only hashes are kept, never the PIN or password."""

    def __init__(self, password, pin):
        self.password_hash = generate_password_hash(password)
        self.pin_hash = generate_password_hash(pin)
        self.frozen = False   # the app must refuse every payment while this is True

    def reset(self, new_password, new_pin):
        """Set a new password and PIN, and unfreeze. Both must really change: a thief may know the old ones.

        LIMIT: a real bank must first check who is asking (for example with an ID card). This demo does not.
        """
        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise ValueError(f"The password needs at least {MIN_PASSWORD_LENGTH} characters.")
        if len(new_pin) != PIN_LENGTH or not (new_pin.isascii() and new_pin.isdigit()):
            raise ValueError(f"The PIN must be {PIN_LENGTH} digits.")
        if check_password_hash(self.password_hash, new_password) or check_password_hash(self.pin_hash, new_pin):
            raise ValueError("Choose a password and a PIN that are different from the old ones.")
        self.password_hash = generate_password_hash(new_password)
        self.pin_hash = generate_password_hash(new_pin)
        self.frozen = False


class BlockedPayment:
    """One payment that the engine blocked, waiting for the user's answer."""

    def __init__(self, payment_id, account, log):
        self.payment_id = payment_id
        self.account = account
        self.log = log
        self.status = "waiting"   # waiting -> checking -> approved or held; or frozen
        self.check = None         # the Verification, once "It was me" is pressed

    def it_was_me(self, now, face=False, pin_given=False):
        """Start the check. `face` = this user has set up their face. `pin_given` = the right PIN was
        already typed for this payment. See engine/verify.py."""
        if self.status != "waiting" or self.account.frozen:
            raise ValueError("This payment cannot be confirmed any more.")
        self.status = "checking"
        self.check = Verification(self.account.pin_hash, now, need_both=True, face=face,
                                  pin_given=pin_given)

    def submit(self, answer, now):
        """Check one typed answer. The payment goes through only when status becomes "approved"."""
        self.must_be_checking()
        return self.after(self.check.submit(answer, now), now)

    def submit_face(self, passed, message, now):
        """The same for one finished face check."""
        self.must_be_checking()
        return self.after(self.check.submit_face(passed, message, now), now)

    def must_be_checking(self):
        if self.status != "checking" or self.account.frozen:
            raise ValueError("This payment cannot be confirmed any more.")

    def after(self, result, now):
        """Finish the payment if this was the last step."""
        if result["step"] == "passed":
            self.finish("approved", 'Approved after "It was me"', now)
        elif result["step"] == "held":
            self.finish("held", 'Held after "It was me"', now)
        return result

    def it_wasnt_me(self, now):
        """Freeze the account. Also works while someone else is busy with the "It was me" check."""
        if self.status in ("approved", "frozen"):
            raise ValueError("This payment is already finished.")
        self.account.frozen = True
        self.finish("frozen", "Blocked, account frozen", now)

    def finish(self, status, outcome, now):
        self.status = status
        self.log.append({"time": now.isoformat(timespec="seconds"), "payment_id": self.payment_id,
                         "outcome": outcome})


if __name__ == "__main__":
    now, log = datetime.now(), []
    account = Account("old-password", "4821")

    print('Payment 1: the user presses "It was me"')
    payment = BlockedPayment(1, account, log)
    payment.it_was_me(now)
    print("  code:", payment.submit(payment.check.code, now)["message"])
    print("  PIN: ", payment.submit("4821", now)["message"], "->", payment.status)

    print('Payment 2: the user presses "It wasn\'t me"')
    BlockedPayment(2, account, log).it_wasnt_me(now)
    print("  frozen:", account.frozen)
    account.reset("new-password", "7306")
    print("  frozen after the reset:", account.frozen)

    print("Log:")
    for row in log:
        print(" ", row)
