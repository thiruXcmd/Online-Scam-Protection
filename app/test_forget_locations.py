"""E6-S4: old location data must really disappear. Run: venv\\Scripts\\python -m pytest app"""

from datetime import date, datetime, timedelta

from app.bank import LOCATION_FIELDS, PIN, DemoBank
from app.decision_log import LOCATION_DAYS, LOCATION_FLAGS, DecisionLog
from app.test_bank import bank, pay, risk   # noqa: F401
from fraud.predict import features_for

PLACE_FLAGS = [*LOCATION_FLAGS, "travel_mode"]


def later(days):
    return datetime.now() + timedelta(days=days)


def test_old_flags_are_deleted_and_the_rest_stays(bank):
    pay(city="Dubai")
    before = bank.log.all()[0]
    bank.log.forget_locations(later(LOCATION_DAYS - 1))
    assert bank.log.all()[0] == before                          # not old enough yet
    bank.log.forget_locations(later(LOCATION_DAYS + 1))
    after = bank.log.all()[0]
    assert all(after[flag] is None for flag in PLACE_FLAGS)
    changed = {name for name in before if before[name] != after[name]}
    assert changed == set(PLACE_FLAGS)                          # amount, risk, outcome... are untouched


def test_newer_rows_keep_their_flags(bank):
    pay(city="Dubai")
    bank.pay({"amount": 10, "receiver": "shop", "city": "Delhi", "pin": PIN}, later(LOCATION_DAYS + 1))
    old, new = bank.log.all()
    assert old["away_from_home"] is None and new["away_from_home"] == 1
    # Every earlier city is deleted by now, so nobody can say whether Delhi is new.
    assert new["new_city"] == 0


def test_old_cities_leave_the_history_too(bank):
    pay(city="Dubai")
    bank.dashboard(later(LOCATION_DAYS + 1))                    # only looking is enough to clean up
    assert not any(field in payment for payment in bank.history for field in LOCATION_FIELDS)


def test_the_model_still_works_with_half_a_history(bank):
    bank.forget_old_locations(later(15))                        # about half of the history is now too old
    with_city = [p for p in bank.history if "city" in p]
    assert 0 < len(with_city) < len(bank.history)
    payment = {**with_city[-1], "time": later(15)}
    row = features_for(payment, bank.history, "Chennai").iloc[0]
    assert row["new_city"] == 0 and row["new_receiver"] == 0 and row.notna().all()


def test_old_rows_are_cleaned_at_the_start(bank):
    pay(city="Dubai")
    DemoBank(later(LOCATION_DAYS + 1), DecisionLog(bank.log.path))
    assert bank.log.all()[0]["new_city"] is None


def test_dates_of_a_finished_trip_are_deleted(bank):
    bank.trip = (date.today(), date.today())
    bank.forget_old_locations(datetime.now())
    assert bank.trip                                            # the last day still counts
    bank.forget_old_locations(later(1))
    assert bank.trip is None
