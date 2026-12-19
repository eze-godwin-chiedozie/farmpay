# 🌱 FarmPay — Cooperative Savings & Supplier Payments on Stellar

**Author:** Eze Godwin Chiedozie
**Built for:** Stellar Hacks: Full Orbit (deadline 29 Dec 2026)

FarmPay helps small poultry/farm cooperatives in Nigeria save together and
pay suppliers safely. Members contribute XLM toward a shared supplier order
(e.g. 50 bags of layer feed) into an escrow account. The supplier is paid
only after the cooperative confirms delivery — a simple milestone-release
flow that protects farmers from paying for goods that never arrive, and
gives suppliers a transparent, on-chain record of pooled funds.

## Why Stellar

- Fast, cheap payments members can verify on a public explorer
- Memos tag every contribution/release to its order (`farmpay-order-5`)
- Testnet friendbot lets a cooperative trial the flow at zero cost

## How it works

1. **Members** join the cooperative and set personal savings goals
   (e.g. "200 day-old chicks — 500 XLM").
2. **Supplier order** is created with a target amount. Status: `open`.
3. **Contributions** from members land in the escrow account on Stellar
   testnet. When the target is met, status becomes `funded`.
4. **Delivery**: supplier delivers; cooperative marks `delivered`.
5. **Release**: cooperative confirms and escrow pays the supplier on-chain.
   Status: `released`. Refund path exists if delivery fails.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Offline demo (no network)
.venv/bin/python -m farmpay.demo

# Real Stellar testnet flow (friendbot-funded demo wallets, no real money)
.venv/bin/python -m farmpay.demo --testnet

# Web dashboard
.venv/bin/python -m farmpay.web   # http://localhost:8765

# Tests
.venv/bin/python -m unittest discover -s tests -v
```

## Testnet proof (19 Dec 2026 run)

Escrow: `GASPHXJUYCLD3FJDSVX3BF2F3CB2QZDX5E3FUYMDCVPYMZ7X4CW447R5`
Supplier: `GDTCRW5XV2SJ3G7LHVWOMKIFKPMJLLT77T45UW2F2URE6LU2FGA623L7`

| Step | Tx hash |
|---|---|
| Contribution — Eze (150 XLM) | `a48f876147f128ae7784ceee07083508b3c67d1d876aba87e7c64b1e9d10f0e6` |
| Contribution — Ada (100 XLM) | `af3e10574090407d7b187a1f2e0d555c7bfd9a2e133c8043575a273d09a66b1c` |
| Contribution — Musa (50 XLM) | `1b5fdc1230e26e2f41a76787a29b07eb198d03aac21f11d58da19f7f85092ec5` |
| Release to supplier (300 XLM) | `af38967f868d497669ea32fe706112d05c2f18eb3de71aa9408e58b66b6eef81` |

Verify any hash at https://stellar.expert/explorer/testnet/tx/<hash>
Full run output: `testnet-run.json`.

## Project layout

```
farmpay/core.py            Cooperative, goals, orders, escrow state machine
farmpay/stellar_client.py  Testnet client (friendbot, payments, balances)
farmpay/demo.py            Offline + testnet end-to-end demo
farmpay/web.py             Stdlib web dashboard + /api/summary JSON
tests/test_core.py         Unit tests (7, all passing)
```

## Roadmap

- Soroban escrow contract with multi-member release approval
- Stablecoin (USDC) orders priced in naira at contribution time
- SMS/USSD contribution receipts for members without smartphones
- Fish and crop cooperative templates after poultry

## AI disclosure

This project was built with AI assistance (Muse) directed by the author,
Eze Godwin Chiedozie, during the hackathon period. All code, tests and the
testnet run above are in this repository and reproducible with the commands
shown.
