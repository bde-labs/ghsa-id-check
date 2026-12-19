A GHSA identifier is easy to mistype, and only one exact 19-character shape is accepted.

[![Checks](https://github.com/bde-labs/ghsa-id-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/ghsa-id-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-green)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

```sh
uvx --from git+https://github.com/bde-labs/ghsa-id-check ghsa-id-check samples/clean.txt
pipx install git+https://github.com/bde-labs/ghsa-id-check
python3 -B -m ghsa_id_check samples/clean.txt
```

Output:

```text
ghsa GHSA-2222-2222-2222
```

## What it checks

The file contains `GHSA`, followed by a hyphen and four characters from `23456789cfghjmpqrvwx`, three times. One trailing LF is allowed. The checker reads at most 65 bytes and rejects files of 65 bytes or more.

## Scope and non-goals

This offline syntax check performs no issuance lookup, reads no CVSS text or advisory body, and makes no CVE join. It does no case folding, accepts no second identifier, and does not read standard input.

## Contributing

Issues, fixtures, and pull requests are welcome. Run `bash check` to check changes.
