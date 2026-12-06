# Hanbyul Coin (HBYL) — pre-launch technical review draft

**Status: local prototype only.** Hanbyul Coin is a proposal for an independent native proof-of-work asset. This repository draft does not contain that independent chain's finalized consensus source or a deployed network. Its executable example runs the upstream Bitcoin Core **regtest** mode and does not connect to Bitcoin mainnet or any public peer. This project is not Bitcoin (BTC), and local regtest output is neither spendable on Bitcoin nor evidence of Hanbyul issuance or circulating supply.

## Run the narrow reproducibility check

Requires Python 3.9+ and local, trusted Bitcoin Core 30.2 binaries (not bundled). Use the [official release](https://bitcoincore.org/en/releases/30.2/) and verify your platform's binary before running it. This program does not install anything or use your existing Bitcoin data directory.

```text
python3 scripts/regtest_review.py --bitcoind /path/to/bitcoind --bitcoin-cli /path/to/bitcoin-cli
```

It creates a fresh temporary data directory and new test wallet, mines only in that temporary regtest, and checks chain verification, maturity accounting, network isolation and consistency after a clean restart. Temporary test files are discarded. Only a small result JSON is printed; no keys, addresses or wallet files are exported. It carries out no transaction or real-asset transfer.

- [Protocol scope and known gaps](docs/PROTOCOL.md)
- [Disclosure and launch checklist](docs/REVIEW-CHECKLIST.md)
- [Security scope](SECURITY.md)
- [Observed test result](evidence/regtest-review.json)

Approval, public network deployment, issuance, wallet distribution, and listing are separate. Ticker HBYL is proposed, not a venue assignment. The intended production chain, launch terms and independent security review are not yet final.
