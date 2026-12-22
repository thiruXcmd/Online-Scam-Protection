"""
E2-S3: Blocklist and rule checks, which work even when the model is unsure.

Two checks, in this order:
  1. Blocklist: is the link in phishing/blocklist.txt? If yes the answer is "block" straight away.
  2. Rules: simple warning signs (IP address, lookalike bank name, plain http). Each one that
     hits adds some points to the model's probability.

!! SAFETY: the link is NEVER opened, fetched or looked up. We only read the characters in it.

The points are chosen by hand, not learned from data. E2-S4 decides what score means warn or block.

Run a demo from the project root:
    venv\\Scripts\\python -m phishing.rules
"""

from pathlib import Path
from urllib.parse import unquote

from phishing.features import is_ip, looks_like_brand, split_url

BLOCKLIST_PATH = Path(__file__).resolve().parent / "blocklist.txt"

# Points added to the model's probability (0 to 1). An IP address alone reaches the warn level (0.4).
# A lookalike name gets less: on validation data 0.4 added false alarms and caught almost nothing
# extra (E2-S4, phishing/tune_thresholds.py). Plain http is only a weak hint.
IP_POINTS = 0.4
LOOKALIKE_POINTS = 0.2
NO_HTTPS_POINTS = 0.05


def host_and_path(url):
    """Write a link one standard way, so "HTTPS://WWW.Bad.example/x/" equals "bad.example/x"."""
    _, host, path = split_url(url)
    host = unquote(host).removeprefix("www.")  # "%62ad.example" is another way to write bad.example
    return host, path.rstrip("?/")


def load_blocklist(path=BLOCKLIST_PATH):
    """Read the blocklist: one domain or link per line, "#" starts a comment line.

    Returns a set of (host, path) pairs. A line with no path blocks the whole domain.
    A missing file raises an error on purpose: silently blocking nothing would be unsafe.
    """
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    entries = {host_and_path(line) for line in lines if line and not line.startswith("#")}
    return {(host, page) for host, page in entries if host}


def is_blocklisted(url, blocklist):
    """True if the exact link, its domain, or a parent of its domain is on the list."""
    host, path = host_and_path(url)
    if (host, path) in blocklist:
        return True
    # For a.b.bad.example also try b.bad.example and bad.example (but never just "example").
    labels = host.split(".")
    parents = [host] if is_ip(host) else [".".join(labels[i:]) for i in range(len(labels) - 1)]
    return any((parent, "") in blocklist for parent in parents)


def rule_hits(url):
    """Return a list of (reason, points) for every rule this link breaks."""
    host = split_url(url)[1]
    hits = []
    if is_ip(host):
        hits.append(("uses a number (IP address) instead of a website name", IP_POINTS))
    if looks_like_brand(host):
        hits.append(("uses a bank or payment name on a website that is not theirs", LOOKALIKE_POINTS))
    # Only when "http://" is really written. A link with no scheme tells us nothing either way.
    if url.strip().lower().startswith("http://"):
        hits.append(("not encrypted (http, not https)", NO_HTTPS_POINTS))
    return hits


def check_rules(url, blocklist):
    """Run both checks. "verdict" is "block" for a blocklisted link, otherwise None (undecided)."""
    if is_blocklisted(url, blocklist):
        return {"verdict": "block", "points": 1.0, "reasons": ["on the blocklist of known bad links"]}
    hits = rule_hits(url)
    return {"verdict": None,
            "points": sum(points for _, points in hits),
            "reasons": [reason for reason, _ in hits]}


def add_points(probability, points):
    """Model probability plus rule points, never more than 1."""
    return min(1.0, probability + points)


if __name__ == "__main__":
    # All made-up examples. 192.0.2.x and .example are reserved and lead nowhere.
    samples = [
        "https://www.hdfcbank.com/personal",
        "http://192.0.2.44/sbi/login.php",
        "https://hdfcbank-kyc-update.example/verify-account",
        "https://pay.free-gift.example/claim",
    ]
    blocklist = load_blocklist()
    for url in samples:
        print(url)
        print("  ", check_rules(url, blocklist))
