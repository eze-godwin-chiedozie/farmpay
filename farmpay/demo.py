"""End-to-end demo.

Offline:  python -m farmpay.demo
Testnet:  python -m farmpay.demo --testnet   (friendbot funds demo wallets,
          member contributions + supplier release are real testnet txs)
"""
from __future__ import annotations

import argparse
import json

from .core import Cooperative, to_xlm


def seed() -> tuple[Cooperative, dict]:
    coop = Cooperative("Lagos Poultry Cooperative")
    eze = coop.add_member("Eze")
    ada = coop.add_member("Ada")
    musa = coop.add_member("Musa")
    goal = coop.add_goal(eze.id, "200 day-old chicks", "500")
    coop.save_to_goal(goal.id, "120")
    order = coop.create_order("50 bags layer feed", "AgroFeed Supplies", "300")
    return coop, {"eze": eze, "ada": ada, "musa": musa, "order": order}


def run_offline() -> dict:
    coop, ctx = seed()
    o = ctx["order"]
    coop.contribute(o.id, ctx["eze"].id, "150")
    coop.contribute(o.id, ctx["ada"].id, "100")
    coop.contribute(o.id, ctx["musa"].id, "50")
    coop.mark_delivered(o.id)
    coop.confirm_and_release(o.id, tx_hash="offline-demo")
    return coop.summary()


def run_testnet() -> dict:
    from .stellar_client import StellarTestnet
    client = StellarTestnet()
    coop, ctx = seed()
    o = ctx["order"]

    escrow = client.new_keypair()
    supplier = client.new_keypair()
    o.supplier_address = supplier.public_key
    client.fund_with_friendbot(escrow.public_key)
    client.fund_with_friendbot(supplier.public_key)

    hashes = {}
    for name, amount in [("eze", "150"), ("ada", "100"), ("musa", "50")]:
        member_kp = client.new_keypair()
        client.fund_with_friendbot(member_kp.public_key)
        ctx[name].stellar_address = member_kp.public_key
        tx = client.pay(member_kp.secret, escrow.public_key, amount,
                        memo=f"farmpay-order-{o.id}")
        hashes[f"contribution_{name}"] = tx
        coop.contribute(o.id, ctx[name].id, amount, tx_hash=tx)

    coop.mark_delivered(o.id)
    release_tx = client.pay(escrow.secret, supplier.public_key,
                            to_xlm(o.target_stroops), memo=f"farmpay-release-{o.id}")
    coop.confirm_and_release(o.id, tx_hash=release_tx)
    hashes["release_to_supplier"] = release_tx

    result = coop.summary()
    result["testnet"] = {
        "escrow_address": escrow.public_key,
        "supplier_address": supplier.public_key,
        "supplier_balance_xlm": client.balance_xlm(supplier.public_key),
        "tx_hashes": hashes,
        "explorer": "https://stellar.expert/explorer/testnet/tx/",
    }
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--testnet", action="store_true")
    args = p.parse_args()
    result = run_testnet() if args.testnet else run_offline()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
