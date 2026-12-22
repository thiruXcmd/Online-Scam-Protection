"""
E2-S1: Turn a URL (as plain text) into numbers that hint whether it is a phishing link.

!! SAFETY: the link is NEVER opened, fetched or looked up. We only read the characters in it.
!! That also means we cannot see the page, the certificate or how old the domain is.

Parts of a URL, using http://login.hdfcbank.example.com/verify :
  scheme = http      host = login.hdfcbank.example.com      path = /verify
  registered domain = example.com  (the part someone actually bought; it decides who owns the link)

Run a demo from the project root:
    venv\\Scripts\\python -m phishing.features
"""

import ipaddress
import re
from urllib.parse import urlsplit

# Brand names scammers copy, and the domains those brands really use. This list is small on purpose:
# it only protects the brands written here.
BRANDS = ["sbi", "onlinesbi", "hdfc", "icici", "axisbank", "kotak", "pnb", "canarabank",
          "bankofbaroda", "paytm", "phonepe", "paypal"]
OFFICIAL_DOMAINS = {"sbi.co.in", "onlinesbi.com", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com",
                    "axisbank.com", "kotak.com", "pnbindia.in", "canarabank.com",
                    "bankofbaroda.in", "paytm.com", "phonepe.com", "paypal.com"}

# Endings made of two parts, so that "sbi.co.in" is read as one domain and not as "co.in".
TWO_PART_ENDINGS = {"co.in", "net.in", "org.in", "gov.in", "ac.in", "bank.in", "co.uk", "com.au"}

SHORTENERS = {"bit.ly", "tinyurl.com", "goo.gl", "t.co", "is.gd", "cutt.ly", "rb.gy", "ow.ly"}
SUSPICIOUS_WORDS = ["login", "verify", "secure", "update", "kyc", "otp", "account", "reward",
                    "refund", "blocked", "suspend", "password"]


def clean_url(url):
    """Remove "http(s)://", "www." and a final "/" before the model sees a URL.

    The training dataset writes these much more often for phishing links than for safe ones, so
    a model would learn how the data was collected instead of what phishing looks like.
    """
    text = re.sub(r"^\s*https?://", "", url.strip(), flags=re.IGNORECASE)
    return re.sub(r"^www\.", "", text, flags=re.IGNORECASE).rstrip("/")


def split_url(url):
    """Return (scheme, host, path_and_query) in lower case. Broken URLs give an empty host."""
    text = url.strip().lower().replace("\\", "/")  # browsers treat \ like /
    if "://" not in text:
        text = "http://" + text  # many datasets store links without the scheme
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").rstrip(".")  # hostname drops "user@" and ":port"
    except ValueError:
        return "", "", ""
    return parts.scheme, host, parts.path + "?" + parts.query


def is_ip(host):
    """True for 192.0.2.7, IPv6, and disguised forms such as 3221225991 or 0xC0.0x0.0x2.0x7."""
    if re.fullmatch(r"(0x[0-9a-f]+|\d+)(\.(0x[0-9a-f]+|\d+)){0,3}", host):
        return True
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def registered_domain(host):
    """login.secure.example.co.in -> example.co.in"""
    labels = host.split(".")
    size = 3 if ".".join(labels[-2:]) in TWO_PART_ENDINGS else 2
    return ".".join(labels[-size:])


def is_official(host):
    """Real bank domain? In India only verified banks can register a name ending in .bank.in."""
    return registered_domain(host) in OFFICIAL_DOMAINS or host.endswith(".bank.in")


def one_letter_apart(a, b):
    """True if a becomes b by changing, adding or removing exactly one letter."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1  # skip the matching start
    # Now compare what is left after the first difference.
    return (a[i + 1:] == b[i + 1:]       # one letter changed
            or a[i + 1:] == b[i:]        # a has one extra letter
            or a[i:] == b[i + 1:])       # a has one missing letter


def looks_like_brand(host):
    """True if a NON-official host uses a bank/payment name, or something that looks like one."""
    if not host or is_official(host):
        return False
    # Undo common visual tricks: paypa1 -> paypal, paytrn -> paytm, ph0nepe -> phonepe
    cleaned = host.replace("0", "o").replace("rn", "m").replace("vv", "w")
    for text in (host, cleaned.replace("1", "l"), cleaned.replace("1", "i")):  # "1" can fake l or i
        words = re.split(r"[.\-_]", text)
        for brand in BRANDS:
            if len(brand) <= 3:
                if brand in words:  # short names must be a whole word, or "sbi" matches "frisbie"
                    return True
            elif brand in text:
                return True
            elif len(brand) >= 5 and any(one_letter_apart(word, brand) for word in words):
                return True
    return False


def extract_features(url):
    """Return a dictionary of numbers describing the URL text."""
    scheme, host, path = split_url(url)
    ip = is_ip(host)
    domain = registered_domain(host)

    # Subdomains are the labels in front of the registered domain ("www" is normal, so not counted).
    extra = [] if ip else host[: -len(domain)].split(".")
    subdomains = [label for label in extra if label and label != "www"]

    path_words = sum(word in host + path for word in SUSPICIOUS_WORDS)
    brand_in_path = not is_official(host) and any(len(b) > 3 and b in path for b in BRANDS)

    return {
        "url_length": len(url.strip()),             # phishing links are often very long
        "host_length": len(host),                   # long host names can hide the real domain
        "has_ip": int(ip),                          # a number instead of a name
        "no_https": int(scheme != "https"),         # https is NOT proof of safety, only a weak hint
        "dot_count": host.count("."),               # many dots
        "subdomain_count": len(subdomains),         # bank.com.evil.example has the bank up front
        "hyphen_count": host.count("-"),            # e.g. hdfc-bank-kyc-update
        "digit_count": sum(c.isdigit() for c in host),  # random-looking or letter-swapping digits
        "has_at": int("@" in url),                  # text before @ is ignored by the browser
        "has_punycode": int("xn--" in host),        # foreign letters that look like English ones
        "non_ascii_host": int(not host.isascii()),  # the same trick written directly
        "is_shortener": int(domain in SHORTENERS),  # hides where the link really goes
        "suspicious_words": path_words,             # login, verify, kyc, ...
        "lookalike_brand": int(looks_like_brand(host)),  # bank name on a domain the bank does not own
        "brand_in_path": int(brand_in_path),        # bank name after the "/", on someone else's site
    }


FEATURE_COLUMNS = list(extract_features("http://example.com"))


if __name__ == "__main__":
    # All made-up examples. 192.0.2.x and .example are reserved and lead nowhere.
    samples = [
        "https://www.hdfcbank.com/personal",
        "http://192.0.2.44/sbi/login.php",
        "http://hdfcbank-kyc-update.example/verify-account",
        "https://paypa1.example/signin",
        "http://onlinesbi.com.secure.session.example/otp",
        "https://paytm.com@reward.example/refund",
    ]
    for url in samples:
        print("\n" + url)
        # Print only the features that are not zero, to keep the output short.
        print("  ", {name: value for name, value in extract_features(url).items() if value})
