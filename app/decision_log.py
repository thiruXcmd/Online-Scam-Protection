"""
E5-S5: The decision log. One row per payment, saved in a small SQLite database, so it is still
there after a restart. SQLite is a database in a single file and comes with Python.

A row is written BEFORE any money moves (as "waiting") and updated when the payment is finished.
So a payment can never happen without being in the log.

Location: only yes/no flags are stored (for example "new city"), never the city or coordinates.
Without location consent the flags stay empty, which is not the same as "no".
E6-S4: after LOCATION_DAYS the location flags are deleted. The rest of the row stays.

For retraining later: the outcome is NOT proof of fraud. "It wasn't me" is a strong sign and
'It was me' a strong sign of the opposite, but an approved payment may still be a fraud nobody
reported. The exact distances the model uses are missing on purpose (privacy).

LIMIT: the file is not encrypted, and someone with access to this computer can change it.

Show the last rows from the project root:
    venv\\Scripts\\python -m app.decision_log
"""

import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

DB_PATH = Path("data/decisions.db")   # data/ is not in Git

# Yes/no answers from the fraud features. The first four need location consent.
# LOCATION_DAYS is also written in the consent text (app/frontend/src/components/ConsentBoxes.jsx).
LOCATION_DAYS = 30
LOCATION_FLAGS = ["away_from_home", "new_city", "new_country", "impossible_travel"]

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS decisions (
    id INTEGER PRIMARY KEY,
    time TEXT NOT NULL,
    receiver TEXT NOT NULL,
    amount REAL NOT NULL,
    link TEXT,                  -- scanner result: open, warn, block; empty = no link opened
    risk REAL NOT NULL,         -- final score, including the extra points for a warned link
    action TEXT NOT NULL,       -- what the engine decided: approve, verify, block
    reason TEXT NOT NULL,
    new_receiver INTEGER,       -- flags: 1 = yes, 0 = no
    new_device INTEGER,
    travel_mode INTEGER,
    location_shared INTEGER,
    away_from_home INTEGER,     -- these four are empty if location was not shared
    new_city INTEGER,
    new_country INTEGER,
    impossible_travel INTEGER,
    face_result TEXT,           -- each face check in order, e.g. "not_live, ok" or "skipped"; empty = none
    status TEXT NOT NULL,       -- waiting, approved, held, frozen, cancelled
    outcome TEXT NOT NULL,      -- the same in words
    finished TEXT               -- time of the outcome; empty while waiting
)"""


def make_flags(features, location_shared):
    """Turn one row of fraud features into the yes/no flags of the log."""
    flags = {name: int(features[name]) for name in
             ("new_receiver", "new_device", "travel_mode", "new_city", "new_country", "impossible_travel")}
    flags["away_from_home"] = int(features["dist_from_home_km"] > 0)   # below 50 km counts as 0
    flags["location_shared"] = int(location_shared)
    if not location_shared:
        flags.update(dict.fromkeys(LOCATION_FLAGS))   # empty: we do not know
    return flags


class DecisionLog:
    def __init__(self, path=DB_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.run(CREATE_TABLE)

    def run(self, sql, values=()):
        """Run one SQL command. Returns (rows, id of the new row)."""
        # closing() closes the file; "with db" saves the change, or undoes it after an error.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            cursor = db.execute(sql, values)
            return [dict(row) for row in cursor.fetchall()], cursor.lastrowid

    def add(self, row):
        """Save a new decision and return its id. The keys of `row` are column names from our own code."""
        columns = ", ".join(row)
        marks = ", ".join("?" * len(row))   # "?" keeps typed text (the receiver) out of the SQL itself
        return self.run(f"INSERT INTO decisions ({columns}) VALUES ({marks})", list(row.values()))[1]

    def finish(self, payment_id, status, outcome, now):
        self.run("UPDATE decisions SET status = ?, outcome = ?, finished = ? WHERE id = ?",
                 (status, outcome, now.isoformat(timespec="seconds"), payment_id))

    def set_face(self, payment_id, face_result):
        """Only words such as "ok" or "no_match" are saved, nothing about the face itself."""
        self.run("UPDATE decisions SET face_result = ? WHERE id = ?", (face_result, payment_id))

    def cancel_waiting(self, now):
        """After a restart nobody can answer the old waiting payments any more. No money had moved."""
        self.run("UPDATE decisions SET status = 'cancelled', finished = ?, "
                 "outcome = 'Cancelled, the backend was restarted' WHERE status = 'waiting'",
                 (now.isoformat(timespec="seconds"),))

    def forget_locations(self, now):
        """Delete what old rows say about where the user was. Travel mode goes too: it shows when
        the user was away. "location_shared" stays, it only says that there was consent."""
        limit = (now - timedelta(days=LOCATION_DAYS)).isoformat(timespec="seconds")
        clear = ", ".join(f"{name} = NULL" for name in [*LOCATION_FLAGS, "travel_mode"])
        self.run(f"UPDATE decisions SET {clear} WHERE time < ?", (limit,))

    def all(self):
        """Every decision, oldest first."""
        return self.run("SELECT * FROM decisions ORDER BY id")[0]


if __name__ == "__main__":
    rows = DecisionLog().all()
    print(f"{len(rows)} decisions in {DB_PATH}")
    for row in rows[-10:]:
        print(row)
