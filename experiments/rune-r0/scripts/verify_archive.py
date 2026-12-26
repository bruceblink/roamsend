#!/usr/bin/env python3
"""Verify an R0 CI archive against independently obtained Git/GitHub identities.

This checks evidence integrity and completeness, not native platform acceptance.
"""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import zipfile

PROBE = "experiments/rune-r0"
SOURCE_FILES = ("Cargo.toml", "rust-toolchain.toml", "scripts/toggle.json", "Cargo.lock")
LOCALES = ("en", "zh-Hans")
STATES = ("unknown", "measured_zero", "measured_partial", "awaiting_verification",
          "verified", "reset_unknown")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git_at(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def source_identity(repo, commit):
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "expected full Git commit SHA")
    actual_commit = git_at(repo, "rev-parse", f"{commit}^{{commit}}").decode().strip()
    require(actual_commit == commit, "commit identity mismatch")
    tree = git_at(repo, "rev-parse", f"{commit}^{{tree}}").decode().strip()
    hashes = {name: digest(git_at(repo, "show", f"{commit}:{PROBE}/{name}"))
              for name in SOURCE_FILES}
    return tree, hashes


def verify_archive(path, expected_digest, commit, tree, source_hashes):
    require(re.fullmatch(r"[0-9a-f]{64}", expected_digest), "expected SHA-256 archive digest")
    # Read once: validate the same immutable bytes that are then parsed.
    data = path.read_bytes()
    require(digest(data) == expected_digest, "archive SHA-256 does not match GitHub digest")
    with zipfile.ZipFile(BytesIO(data)) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "archive contains duplicate entries")

        def read(name):
            require(name in names, f"missing evidence: {name}")
            return archive.read(name)

        provenance = read("environment.txt").decode("utf-8").splitlines()
        require(provenance[:3] == [commit, tree, "sha1"], "checkout identity mismatch")
        for name, sha in source_hashes.items():
            matching = [line for line in provenance
                        if re.fullmatch(r"[0-9a-f]{64}\s+" + re.escape(name), line)]
            require(len(matching) == 1 and matching[0].split()[0] == sha,
                    f"source file hash mismatch: {name}")

        receipt = json.loads(read("headless-result.json"))
        require(isinstance(receipt, dict), "invalid headless receipt")
        pairs = [(name, receipt.get(name)) for name in ("initial", "toggled")]
        cycles = receipt.get("progress_cycles")
        require(isinstance(cycles, dict) and set(cycles) == set(LOCALES),
                "missing or unexpected progress locales")
        for locale in LOCALES:
            rows = cycles[locale]
            require(isinstance(rows, list) and len(rows) == len(STATES),
                    f"incomplete progress cycle: {locale}")
            for state, row in zip(STATES, rows):
                require(isinstance(row, dict) and row.get("locale") == locale
                        and row.get("state") == state,
                        f"progress identity/order mismatch: {locale}/{state}")
                pairs.append((f"progress-{locale}-{state}", row))

        for name, row in pairs:
            require(isinstance(row, dict), f"missing receipt: {name}")
            for suffix, field in ((".png", "png_sha256"), (".json", "tree_sha256")):
                filename = name + suffix
                require(digest(read(filename)) == row.get(field),
                        f"evidence hash mismatch: {filename}")
        return {
            "archive_sha256": expected_digest,
            "checkout_commit": commit,
            "checkout_tree": tree,
            "source_hashes": source_hashes,
            "headless_pairs": len(pairs),
            "scope": "archive integrity and headless evidence completeness only",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--sha256", required=True, help="digest from GitHub artifacts API")
    parser.add_argument("--checkout", required=True, help="actual CI checkout SHA from job log")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    tree, source_hashes = source_identity(args.repo, args.checkout)
    result = verify_archive(args.archive, args.sha256, args.checkout, tree, source_hashes)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
