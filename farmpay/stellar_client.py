"""Stellar testnet client: friendbot funding + XLM payments with memos.

Testnet only by default. Secret keys are generated in-memory / stored in a
local .env-style file that is gitignored; never commit real secrets.
"""
from __future__ import annotations

import json
import urllib.request

HORIZON_TESTNET = "https://horizon-testnet.stellar.org"
FRIENDBOT = "https://friendbot.stellar.org"


class StellarTestnet:
    def __init__(self, horizon_url: str = HORIZON_TESTNET):
        from stellar_sdk import Server
        self.server = Server(horizon_url)
        self.horizon_url = horizon_url

    @staticmethod
    def new_keypair():
        from stellar_sdk import Keypair
        return Keypair.random()

    def fund_with_friendbot(self, public_key: str) -> dict:
        req = urllib.request.Request(f"{FRIENDBOT}/?addr={public_key}", headers={"User-Agent": "FarmPay/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())

    def balance_xlm(self, public_key: str) -> str:
        acct = self.server.accounts().account_id(public_key).call()
        for b in acct["balances"]:
            if b["asset_type"] == "native":
                return b["balance"]
        return "0"

    def pay(self, source_secret: str, destination: str, amount_xlm: str,
            memo: str = "") -> str:
        """Send XLM payment, return transaction hash."""
        from stellar_sdk import Asset, Keypair, Network, TransactionBuilder
        source = Keypair.from_secret(source_secret)
        account = self.server.load_account(source.public_key)
        builder = TransactionBuilder(
            source_account=account,
            network_passphrase=Network.TESTNET_NETWORK_PASSPHRASE,
            base_fee=100,
        ).append_payment_op(destination=destination, asset=Asset.native(),
                            amount=str(amount_xlm))
        if memo:
            builder.add_text_memo(memo[:28])
        tx = builder.set_timeout(60).build()
        tx.sign(source)
        resp = self.server.submit_transaction(tx)
        return resp["hash"]
