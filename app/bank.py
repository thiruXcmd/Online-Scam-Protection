"""
E5-S2: The pretend bank behind the demo app. It joins the modules for one payment:

  opened link -> phishing scanner \\
                                   -> decide() -> message -> code / PIN -> approved, held or frozen
  payment     -> fraud model      /

ALL DATA HERE IS FAKE: one demo user, dummy money, made-up earlier payments and no real SMS.
Every decision is saved (app/decision_log.py). The balance, holds and freezes are only in memory, so
restarting the server resets those. A real bank must save them too.

LIMIT: the device, city and opened link are what the app reports. A real bank cannot trust that alone.
"""

import math
from datetime import date, timedelta

from app.decision_log import LOCATION_DAYS, make_flags
from engine.blocked import Account, BlockedPayment
from engine.decide import decide
from engine.notify import notify
from engine.verify import Verification
from fraud.location_sim import CITIES
from fraud.predict import features_for, predict
from phishing.predict import check_link

HOME_CITY = "Chennai"
START_BALANCE = 50000
PASSWORD, PIN = "demo-password", "4821"
REGULAR_RECEIVERS = ["amma@demobank", "grocer@demobank", "rent@demobank"]
PHONE = "my-phone"
LOCATION_FIELDS = ["city", "country", "lat", "lon", "ip_lat", "ip_lon"]
MAX_TRIP_DAYS = 60   # travel mode ends by itself, so nobody can leave it on for ever


def place(city):
    """City name -> the location fields the fraud model needs. The IP location is made up to match."""
    for name, country, lat, lon in CITIES:
        if name == city:
            return {"city": name, "country": country, "lat": lat, "lon": lon, "ip_lat": lat, "ip_lon": lon}
    raise ValueError("Unknown city.")


def fake_history(now, count=30):
    """Made-up earlier payments: one a day, the last one an hour ago.

    The amounts are large because the model learned from PaySim, where small transfers are rare.
    """
    return [{**place(HOME_CITY), "device_id": PHONE, "time": now - timedelta(days=i, hours=1),
             "amount": 40000 + 1000 * (i % 5), "receiver_id": REGULAR_RECEIVERS[i % 3]}
            for i in reversed(range(count))]


class DemoBank:
    """The demo user's account, payments and messages. `score` and `scan` are only replaced in tests."""

    def __init__(self, now, log, score=predict, scan=check_link):
        self.score, self.scan = score, scan
        self.account = Account(PASSWORD, PIN)
        self.balance = START_BALANCE
        self.history = fake_history(now)   # approved payments, what the model compares with
        self.log = log                     # every decision, saved on disk
        self.log.cancel_waiting(now)       # left over from before a restart
        self.inbox = []                    # simulated SMS and push messages
        self.answers = []                  # log of "It was me / It wasn't me" answers
        self.held_until = None
        self.trip = None                   # travel mode: (first day, last day), or None = off
        # The one payment that waits for the user, with its check or its "was this you?" question.
        self.open = self.check = self.blocked = None
        self.forget_old_locations(now)

    # --- a new payment ---------------------------------------------------------------------

    def pay(self, data, now):
        """Score one payment and decide. `data` is the JSON from the app."""
        self.forget_old_locations(now)
        if self.account.frozen:
            raise ValueError("Your account is frozen. Set a new password and PIN first.")
        if self.held_until and now < self.held_until:
            raise ValueError(f"Your payments are on hold until {self.held_until:%H:%M}.")
        if self.open:
            raise ValueError("Finish or cancel the payment that is waiting first.")

        amount, receiver = float(data.get("amount") or 0), str(data.get("receiver") or "").strip()
        if not receiver or len(receiver) > 100:
            raise ValueError("Enter a receiver.")
        if not (math.isfinite(amount) and amount > 0):
            raise ValueError("Enter an amount above zero.")
        if amount > self.balance:
            raise ValueError("Not enough dummy balance.")

        payment = {"time": now, "amount": amount, "receiver_id": receiver,
                   "device_id": str(data.get("device") or "unknown"),
                   "travel_mode": self.travelling(now)}
        if data.get("city"):               # only sent if the user agreed to share location
            payment.update(place(data["city"]))

        # The server scans the link again itself, so the app cannot call a bad link safe.
        link = str(data.get("openedLink") or "").strip()
        link_result = self.scan(link)["action"] if link else None

        decision = decide(self.score(payment, self.history, HOME_CITY), len(self.history),
                          from_warned_link=link_result in ("warn", "block"))
        record = {"time": now.isoformat(timespec="seconds"),
                  "receiver": receiver, "amount": amount, "link": link_result,
                  "risk": round(decision["score"], 3), "action": decision["action"],
                  "reason": decision["reason"], "status": "waiting", "outcome": "Waiting for the user"}
        features = features_for(payment, self.history, HOME_CITY).iloc[0]
        flags = make_flags(features, location_shared="city" in payment)
        # Saved first: if this fails, the payment does not happen.
        record["id"] = self.log.add({**record, **flags})
        self.open, self.paying = record, payment
        notify(decision, amount, receiver, now, self.inbox)

        if decision["action"] == "approve":
            self.close("approved", "Approved", now)
        elif decision["action"] == "verify":
            self.check = Verification(self.account.pin_hash, now)
            self.send_code(now)
        else:
            self.blocked = BlockedPayment(record["id"], self.account, self.answers)
        return self.reply(record, decision["reason"])

    # --- the user's answers ----------------------------------------------------------------

    def find_open(self, payment_id):
        if not self.open or self.open["id"] != payment_id:
            raise ValueError("That payment is not waiting for an answer.")
        return self.open

    def it_was_me(self, payment_id, now):
        record = self.find_open(payment_id)
        if not self.blocked:
            raise ValueError("That payment was not blocked.")
        self.blocked.it_was_me(now)
        self.check = self.blocked.check
        self.send_code(now)
        return self.reply(record, "Enter the code we sent you, then your PIN.")

    def it_wasnt_me(self, payment_id, now):
        record = self.find_open(payment_id)
        if not self.blocked:
            raise ValueError("That payment was not blocked.")
        self.blocked.it_wasnt_me(now)
        self.close("frozen", self.answers[-1]["outcome"], now)
        return self.reply(record, "Account frozen. Set a new password and PIN.")

    def verify(self, payment_id, answer, now):
        """One typed code or PIN."""
        record = self.find_open(payment_id)
        if not self.check:
            raise ValueError("There is nothing to verify yet.")
        old_code = self.check.code
        result = (self.blocked or self.check).submit(str(answer), now)
        if self.check.code != old_code:    # the old one had expired
            self.send_code(now)

        if result["step"] == "passed":
            self.close("approved", self.answers[-1]["outcome"] if self.blocked else "Approved after verification", now)
        elif result["step"] == "held":
            self.held_until = self.check.held_until
            self.close("held", self.answers[-1]["outcome"] if self.blocked else "Held after failed verification", now)
        return self.reply(record, result["message"], result)

    def cancel(self, payment_id, now):
        """Stop a waiting payment. After a wrong answer this starts the hold, otherwise a thief
        could cancel and pay again to get new tries."""
        record = self.find_open(payment_id)
        if self.check and self.check.failed:
            self.held_until = self.check.start_hold(now)
            self.close("held", "Held, cancelled after a wrong answer", now)
            return self.reply(record, f"Cancelled. You can pay again after {self.held_until:%H:%M}.")
        self.close("cancelled", "Cancelled by the user", now)
        return self.reply(record, "Cancelled. No money has moved.")

    def reset(self, password, pin):
        """New password and PIN after a freeze."""
        if not self.account.frozen:
            raise ValueError("Your account is not frozen.")
        self.account.reset(str(password), str(pin))
        return {"message": "Password and PIN changed. You can pay again."}

    # --- travel mode (E6-S1) ------------------------------------------------------------------

    def set_travel(self, first, last, now):
        """Switch travel mode on for these days (text like "2026-12-24"), or off with two empty values.

        LIMIT: no PIN is asked, so a thief holding the unlocked phone could switch it on. The demo
        also does not ask where the user is going: any city counts as the trip.
        """
        if not first and not last:
            self.trip = None
            return self.travel_state(now)
        try:
            first, last = date.fromisoformat(str(first)), date.fromisoformat(str(last))
        except ValueError:
            raise ValueError("Choose both dates.")
        if last < first:
            raise ValueError("The last day cannot be before the first day.")
        if last < now.date():
            raise ValueError("That trip is already over.")
        if (last - first).days >= MAX_TRIP_DAYS:
            raise ValueError(f"A trip can be at most {MAX_TRIP_DAYS} days.")
        self.trip = (first, last)
        return self.travel_state(now)

    def travelling(self, now):
        """Is today one of the travel days? Both the first and the last day count."""
        return self.trip is not None and self.trip[0] <= now.date() <= self.trip[1]

    def travel_state(self, now):
        first, last = self.trip or (None, None)
        return {"from": first and first.isoformat(), "to": last and last.isoformat(),
                "active": self.travelling(now)}

    # --- helpers -----------------------------------------------------------------------------

    def forget_old_locations(self, now):
        """E6-S4: delete location data older than LOCATION_DAYS, everywhere we keep it. Runs at the
        start, before every payment and whenever the app asks for the dashboard data."""
        self.log.forget_locations(now)
        limit = now - timedelta(days=LOCATION_DAYS)
        for payment in self.history:       # the cities the fraud model compares with
            if payment["time"] < limit:
                for field in LOCATION_FIELDS:
                    payment.pop(field, None)
                payment["travel_mode"] = False
        if self.trip and self.trip[1] < now.date():
            self.trip = None               # the dates of a finished trip are not needed any more

    def send_code(self, now):
        """SIMULATED SMS. In real life the code must go to the phone only, never back to the app."""
        self.inbox.append({"time": now.isoformat(timespec="seconds"), "channel": "SMS (simulated)",
                           "text": f"SafePay: your code is {self.check.code}. Never share it with anyone."})

    def close(self, status, outcome, now):
        """The waiting payment is finished. Money only moves here, and only when approved."""
        self.log.finish(self.open["id"], status, outcome, now)
        self.open.update(status=status, outcome=outcome)
        if status == "approved":
            self.balance -= self.open["amount"]
            self.history.append(self.paying)
        self.open = self.check = self.blocked = None

    def reply(self, record, message, step=None):
        """What the app gets back about one payment."""
        step = step or ({"step": "code", "tries_left": self.check.tries_left} if self.check else {})
        return {**record, "message": message, "step": step.get("step"), "tries_left": step.get("tries_left"),
                "balance": self.balance, "inbox": self.inbox[-5:]}

    def waiting(self):
        """The payment that waits for the user and the step it is at (never the code itself), or None."""
        if not self.open:
            return None
        step = {"step": self.check.step, "tries_left": self.check.tries_left} if self.check else {"step": None}
        return {**self.open, **step, "message": self.open["reason"]}

    def dashboard(self, now):
        """Counts and the saved decision log."""
        self.forget_old_locations(now)
        payments = self.log.all()

        def count(column, value):
            return sum(p[column] == value for p in payments)

        return {
            "counts": {
                "payments": len(payments),
                # What the engine decided. These three add up to all payments.
                "approve": count("action", "approve"),
                "verify": count("action", "verify"),
                "block": count("action", "block"),
                "waiting": count("status", "waiting"),
                # Blocked, but the user proved it was them: the engine was wrong to block.
                "false_positives": sum(p["action"] == "block" and p["status"] == "approved" for p in payments),
            },
            "payments": payments,
            "balance": self.balance,
            "frozen": self.account.frozen,
            "on_hold": bool(self.held_until and now < self.held_until),
            "travel": self.travel_state(now),
            "open_payment": self.waiting(),   # so the app can continue after a page reload
        }
