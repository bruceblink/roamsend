"""Read-only predicates for observing asynchronously persisted native UI state."""

import json
import tomllib


def preferences_match(profile, expected):
    # Rust fs::write may truncate the existing file before writing its contents.
    # An incomplete read is not a match; callers retain their bounded deadlines.
    try:
        observed = json.loads((profile / "config/preferences.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    return isinstance(observed, dict) and all(key in observed and observed[key] == value for key, value in expected.items())


def display_preferences_match(profile, *, locale, theme):
    try:
        return ((profile / "config/locale").read_text(encoding="utf-8") == locale
                and (profile / "config/theme").read_text(encoding="utf-8") == theme)
    except (OSError, UnicodeError):
        return False


def locked_sendmer_version(lockfile):
    # The current direct dependency resolves to a unique Cargo.lock package.
    # Ambiguous or absent packages must not make this native check pass.
    with lockfile.open("rb") as handle:
        lock = tomllib.load(handle)
    versions = [package["version"] for package in lock["package"] if package["name"] == "sendmer"]
    if len(versions) != 1 or not versions[0]:
        raise ValueError("Cargo.lock must contain exactly one resolved sendmer version")
    return versions[0]


def sendmer_version_matches(report, expected_version):
    fields = [field for field in report.split(" | ") if field.startswith("sendmer=")]
    return fields == [f"sendmer={expected_version}"]
