"""Tests for phishing/rules.py. All links are made up and only read as text.
Run:  venv\\Scripts\\python -m pytest phishing
"""

from phishing.rules import add_points, check_rules, is_blocklisted, load_blocklist


def make_blocklist(tmp_path):
    path = tmp_path / "blocklist.txt"
    path.write_text("# comment\n\nbad.example\n192.0.2.9\nhost.example/fake/login\n", encoding="utf-8")
    return load_blocklist(path)


def test_blocklisted_domain_link_and_subdomain(tmp_path):
    blocklist = make_blocklist(tmp_path)
    for url in ["bad.example", "HTTPS://WWW.Bad.example/any/page?x=1", "http://login.bad.example",
                "https://hdfcbank.com@bad.example/", "http://%62ad.example", "http://192.0.2.9/a",
                "https://host.example/fake/login/"]:
        assert is_blocklisted(url, blocklist), url


def test_similar_links_are_not_blocklisted(tmp_path):
    blocklist = make_blocklist(tmp_path)
    for url in ["notbad.example", "bad.example.safe.example", "host.example", "host.example/other",
                "safe.example/bad.example"]:
        assert not is_blocklisted(url, blocklist), url


def test_blocklisted_link_is_blocked(tmp_path):
    assert check_rules("https://bad.example", make_blocklist(tmp_path))["verdict"] == "block"


def test_rules_add_points():
    clean = check_rules("https://www.hdfcbank.com", set())
    assert clean == {"verdict": None, "points": 0, "reasons": []}
    worst = check_rules("http://sbi-kyc.example/verify", set())
    assert len(worst["reasons"]) == 2 and abs(worst["points"] - 0.25) < 1e-9
    assert check_rules("https://192.0.2.44/login", set())["points"] == 0.4
    # No written scheme, so the http rule stays quiet.
    assert check_rules("shop.example/item", set())["points"] == 0


def test_add_points_stops_at_one():
    assert add_points(0.9, 0.45) == 1.0


def test_shipped_blocklist_loads():
    assert is_blocklisted("free-gift.example", load_blocklist())
