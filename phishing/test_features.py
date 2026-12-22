"""Tests for phishing/features.py. All URLs are made up and are only read as text.
Run:  venv\\Scripts\\python -m pytest phishing
"""

import socket

from phishing.features import FEATURE_COLUMNS, extract_features, looks_like_brand


def test_ip_and_no_https():
    f = extract_features("http://192.0.2.44/login")
    assert f["has_ip"] == 1 and f["no_https"] == 1 and f["subdomain_count"] == 0
    assert extract_features("http://3221225991/")["has_ip"] == 1  # same kind of address as one number


def test_subdomains_and_two_part_endings():
    assert extract_features("https://www.sbi.co.in")["subdomain_count"] == 0
    assert extract_features("https://a.b.c.example.com")["subdomain_count"] == 3


def test_lookalike_brands():
    for host in ["hdfcbank-kyc.example", "paypa1.example", "paytrn.example", "1cicibank.example",
                 "sbi-reward.example", "onlinesbi.com.evil.example", "phonpe.example"]:
        assert looks_like_brand(host), host


def test_real_and_unrelated_hosts_are_not_lookalikes():
    for host in ["netbanking.hdfcbank.com", "www.onlinesbi.sbi", "hdfc.bank.in", "paypal.com",
                 "frisbie.example", "wikipedia.org"]:
        assert not looks_like_brand(host), host


def test_at_sign_shows_the_real_host():
    f = extract_features("https://paytm.com@reward.example/refund")
    assert f["has_at"] == 1 and f["host_length"] == len("reward.example")


def test_broken_input_does_not_crash():
    for url in ["", "http://[abc", "not a url", "://"]:
        assert list(extract_features(url)) == FEATURE_COLUMNS


def test_never_touches_the_network(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("feature extraction used the network")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    extract_features("http://phishing-site.example/login")
