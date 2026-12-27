from __future__ import annotations

import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR.parent / "assignment-1" / "src"

for path in (str(BASE_DIR), str(SRC_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from proof_of_stake import (
    WALLET_FILE,
    compute_block_header_hash,
    compute_merkle_root,
    create_block,
    create_genesis_block,
    get_validator_names,
    stake_coins,
    unstake_coins,
)
from transactions import apply_transaction, build_transaction, utxo_key, validate_transaction
from verify_chain import verify_blockchain
from wallet import create_account, load_wallets

DEFAULT_CHAIN_FILE = str(BASE_DIR / "chain_pos.json")


class BlockchainClient:
    def __init__(
        self,
        chain_file: str = DEFAULT_CHAIN_FILE,
        wallet_file: str = WALLET_FILE,
        starting_validator: str = "Victor_bot",
    ) -> None:
        self.chain_file = chain_file
        self.wallet_file = wallet_file
        self.starting_validator = starting_validator
        self.chain: list[dict[str, Any]] = []
        self.pending_txs: list[dict[str, Any]] = []
        self.utxo_set: dict[str, dict[str, Any]] = {}
        self.wallets: dict[str, Any] = {}
        self.load_or_init()

    def load_or_init(self) -> None:
        self.wallets = load_wallets(self.wallet_file)
        path = Path(self.chain_file)
        if not path.exists():
            genesis, self.utxo_set = create_genesis_block(
                self.starting_validator, self.wallet_file
            )
            self.chain = [genesis]
            self.pending_txs = []
            self.wallets = load_wallets(self.wallet_file)
            self.save()
            return

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            self.chain = data.get("chain", [])
            self.pending_txs = data.get("pending_txs", [])
        else:
            self.chain = data
            self.pending_txs = []

        self.rebuild_utxo_set()

    def save(self) -> None:
        payload = {
            "chain": self.chain,
            "pending_txs": self.pending_txs,
        }
        with open(self.chain_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

    def rebuild_utxo_set(self) -> None:
        utxo_set: dict[str, dict[str, Any]] = {}
        for block in self.chain:
            for tx in block.get("transactions", []):
                apply_transaction(tx, utxo_set)
        self.utxo_set = utxo_set

    def _has_faucet_for_address(self, address: str) -> bool:
        for block in self.chain:
            for tx in block.get("transactions", []):
                if tx.get("type") == "faucet":
                    for out in tx.get("outputs", []):
                        if out.get("address") == address:
                            return True
        for tx in self.pending_txs:
            if tx.get("type") == "faucet":
                for out in tx.get("outputs", []):
                    if out.get("address") == address:
                        return True
        return False

    def create_user_account(self, name: str) -> dict[str, Any]:
        self.load_or_init()
        if name not in self.wallets:
            create_account(name, bits=512, filepath=self.wallet_file)
            self.wallets = load_wallets(self.wallet_file)
        account = self.wallets[name]
        addr = account["address"]
        if name != self.starting_validator and not self._has_faucet_for_address(addr):
            faucet_tx = build_transaction(
                tx_type="faucet",
                inputs=[],
                outputs=[
                    {
                        "address": addr,
                        "amount": 100,
                        "locked": False,
                    }
                ],
                note=f"faucet for {name}",
            )
            ok, _ = validate_transaction(faucet_tx, self.utxo_set, self.pending_txs)
            if ok:
                self.pending_txs.append(faucet_tx)
                self.save()
        return account

    def available_balance(self, address: str) -> int:
        return sum(
            u["amount"]
            for u in self.utxo_set.values()
            if u["address"] == address and not u.get("locked", False)
        )

    def locked_balance(self, address: str) -> int:
        return sum(
            u["amount"]
            for u in self.utxo_set.values()
            if u["address"] == address and u.get("locked", False)
        )

    def send_coins(self, sender_name: str, recipient_name: str, amount: int) -> tuple[bool, str]:
        self.load_or_init()
        if sender_name not in self.wallets or recipient_name not in self.wallets:
            return False, "Unknown account"

        sender = self.wallets[sender_name]
        recipient = self.wallets[recipient_name]
        addr = sender["address"]
        priv = tuple(sender["private_key"])
        pub = tuple(sender["public_key"])

        pending_spent = {
            utxo_key(inp["txid"], inp["out_index"])
            for ptx in self.pending_txs
            for inp in ptx.get("inputs", [])
        }

        inputs = []
        gathered = 0
        for key, utxo in self.utxo_set.items():
            if key in pending_spent:
                continue
            if utxo["address"] == addr and not utxo.get("locked", False):
                txid, out_index = key.split(":")
                inputs.append({"txid": txid, "out_index": int(out_index)})
                gathered += utxo["amount"]
                if gathered >= amount:
                    break

        if gathered < amount:
            reason = f"insufficient available balance (need {amount}, have {gathered})"
            print(f"REJECTED: {reason}")
            return False, reason

        outputs = [{"address": recipient["address"], "amount": amount, "locked": False}]
        change = gathered - amount
        if change > 0:
            outputs.append({"address": addr, "amount": change, "locked": False})

        tx = build_transaction(
            tx_type="transfer",
            inputs=inputs,
            outputs=outputs,
            note=f"{sender_name} -> {recipient_name}",
            sender_private_key=priv,
        )
        ok, reason = validate_transaction(tx, self.utxo_set, self.pending_txs, addr, pub)
        if not ok:
            return False, reason

        self.pending_txs.append(tx)
        self.save()
        return True, "OK"

    def stake(self, name: str, amount: int) -> bool:
        self.load_or_init()
        ok = stake_coins(name, amount, self.utxo_set, self.wallets, self.pending_txs)
        if ok:
            self.save()
        return ok

    def unstake(self, name: str, amount: int) -> bool:
        self.load_or_init()
        ok = unstake_coins(name, amount, self.utxo_set, self.wallets, self.pending_txs)
        if ok:
            self.save()
        return ok

    def create_new_block(self) -> dict[str, Any] | None:
        self.load_or_init()
        block = create_block(self.chain, self.utxo_set, self.pending_txs, self.wallets)
        if block is not None:
            self.save()
        return block

    def va_show_block(self, block_number: int) -> None:
        self.load_or_init()
        if block_number < 0 or block_number >= len(self.chain):
            print("Block not found")
            print("View: virtual assistant")
            return
        block = self.chain[block_number]
        header = block["header"]
        ts = datetime.fromtimestamp(header["timestamp"], tz=timezone.utc).isoformat()
        print(f"Block: {header['index']}")
        print(f"Time: {ts}")
        print(f"Hash: {block['hash']}")
        print(f"Previous hash: {header['previous_hash']}")
        print(f"Merkle root: {header['merkle_root']}")
        print(f"Validator: {header['validator']}")
        print(f"Transactions: {len(block['transactions'])}")
        for tx in block["transactions"]:
            print(f"  - {tx['id'][:16]}... ({tx['type']})")
        print("View: virtual assistant")

    def va_find_transaction(self, tx_id: str) -> None:
        self.load_or_init()
        for block in self.chain:
            for tx in block.get("transactions", []):
                if tx.get("id") == tx_id:
                    print(f"Transaction: {tx_id}")
                    print("Status: confirmed")
                    print(f"Block: {block['header']['index']}")
                    print(f"Inputs: {len(tx.get('inputs', []))}")
                    print(f"Outputs: {len(tx.get('outputs', []))}")
                    print("View: virtual assistant")
                    return
        for tx in self.pending_txs:
            if tx.get("id") == tx_id:
                print(f"Transaction: {tx_id}")
                print("Status: waiting")
                print(f"Inputs: {len(tx.get('inputs', []))}")
                print(f"Outputs: {len(tx.get('outputs', []))}")
                print("View: virtual assistant")
                return
        print("Transaction not found")
        print("View: virtual assistant")

    def va_show_accounts(self, focus_name: str | None = None) -> None:
        self.load_or_init()
        addr_to_name = get_validator_names(self.wallets)
        print(f"{'Account':<14} {'Address':<18} {'Available':<10} {'Locked':<8}")
        for name, info in self.wallets.items():
            addr = info["address"]
            short_addr = f"{addr[:6]}...{addr[-4:]}" if len(addr) > 12 else addr
            avail = self.available_balance(addr)
            locked = self.locked_balance(addr)
            print(f"{name:<14} {short_addr:<18} {avail:<10} {locked:<8}")

        if focus_name and focus_name in self.wallets:
            f_addr = self.wallets[focus_name]["address"]
            print(
                f"\nAccount: {focus_name} ({f_addr[:6]}...{f_addr[-4:]})  "
                f"Available: {self.available_balance(f_addr)}  "
                f"Locked: {self.locked_balance(f_addr)}"
            )
            print(f"{'Block':<6} {'Type':<10} {'From / To':<20} {'Amount':<8}")
            for block in self.chain:
                b_idx = block["header"]["index"]
                for tx in block.get("transactions", []):
                    tx_type = tx.get("type", "")
                    in_amt = 0
                    out_amt = 0
                    external_recipients = []
                    for out in tx.get("outputs", []):
                        if out["address"] == f_addr:
                            out_amt += out["amount"]
                        else:
                            external_recipients.append(
                                addr_to_name.get(out["address"], out["address"][:10])
                            )
                    if tx_type not in {"genesis", "faucet", "reward"}:
                        for inp in tx.get("inputs", []):
                            prev_tx = self._find_tx_by_id(inp["txid"])
                            if prev_tx:
                                outs = prev_tx.get("outputs", [])
                                if inp["out_index"] < len(outs):
                                    prev_out = outs[inp["out_index"]]
                                    if prev_out["address"] == f_addr:
                                        in_amt += prev_out["amount"]
                    delta = out_amt - in_amt
                    if tx_type in {"genesis", "faucet", "reward"}:
                        counterparty = f"from {tx_type}"
                    elif external_recipients:
                        counterparty = f"to {', '.join(external_recipients)}"
                    else:
                        counterparty = "self"
                    if in_amt > 0 or out_amt > 0:
                        sign_amt = f"+{delta}" if delta > 0 else str(delta)
                        print(f"{b_idx:<6} {tx_type:<10} {counterparty:<20} {sign_amt:<8}")
        print("View: virtual assistant")

    def _find_tx_by_id(self, txid: str) -> dict[str, Any] | None:
        for block in self.chain:
            for tx in block.get("transactions", []):
                if tx.get("id") == txid:
                    return tx
        return None


def _recompute_block(block: dict[str, Any]) -> None:
    block["header"]["merkle_root"] = compute_merkle_root(block["transactions"])
    block["hash"] = compute_block_header_hash(block["header"])


def _read_int(prompt: str) -> int | None:
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError:
        print("Invalid integer input")
        return None


def run_demo(cleanup_existing: bool = False) -> None:
    chain_path = BASE_DIR / "demo_chain.json"
    wallet_path = BASE_DIR / "demo_wallet.json"
    if cleanup_existing:
        for p in (chain_path, wallet_path):
            if p.exists():
                p.unlink()

    client_1 = BlockchainClient(str(chain_path), str(wallet_path), "Victor_bot")
    client_1.create_user_account("Alice")
    client_1.create_user_account("Bob")
    client_1.create_new_block()

    client_2 = BlockchainClient(str(chain_path), str(wallet_path), "Victor_bot")
    client_2.va_show_accounts("Alice")

    client_1.send_coins("Alice", "Bob", 30)
    client_1.create_new_block()
    client_2.load_or_init()
    client_2.va_show_accounts("Alice")

    client_1.send_coins("Alice", "Bob", 500)

    client_1.stake("Bob", 50)
    client_1.create_new_block()
    client_1.send_coins("Bob", "Alice", 130)

    validators_seen = set()
    for _ in range(15):
        blk = client_1.create_new_block()
        if blk:
            validators_seen.add(blk["header"]["validator"])
    print("Validators chosen:", sorted(validators_seen))

    client_2.load_or_init()
    verify_blockchain(client_2.chain, str(wallet_path), "Victor_bot")

    attack_amount = copy.deepcopy(client_2.chain)
    if len(attack_amount) > 1 and attack_amount[1]["transactions"]:
        tx = next(
            (t for t in attack_amount[1]["transactions"] if t.get("type") != "reward"),
            attack_amount[1]["transactions"][0],
        )
        tx["outputs"][0]["amount"] += 500
        _recompute_block(attack_amount[1])
    verify_blockchain(attack_amount, str(wallet_path), "Victor_bot")

    attack_double = copy.deepcopy(client_2.chain)
    if len(attack_double) > 2:
        spent_tx = next(
            (t for t in attack_double[1]["transactions"] if t.get("type") != "reward"),
            None,
        )
        if spent_tx is None and attack_double[1]["transactions"]:
            spent_tx = attack_double[1]["transactions"][0]
        if spent_tx is not None:
            attack_double[2]["transactions"].append(copy.deepcopy(spent_tx))
            _recompute_block(attack_double[2])
    verify_blockchain(attack_double, str(wallet_path), "Victor_bot")

    attack_sig = copy.deepcopy(client_2.chain)
    if len(attack_sig) > 1:
        sig = attack_sig[1]["header"].get("signature")
        attack_sig[1]["header"]["signature"] = (sig + 1) if isinstance(sig, int) else "forged"
    verify_blockchain(attack_sig, str(wallet_path), "Victor_bot")

    attack_val = copy.deepcopy(client_2.chain)
    if len(attack_val) > 1:
        wallets = load_wallets(str(wallet_path))
        other = next((n for n in wallets if n != attack_val[1]["header"].get("validator")), None)
        if other:
            attack_val[1]["header"]["validator"] = other
            attack_val[1]["header"]["validator_address"] = wallets[other]["address"]
            _recompute_block(attack_val[1])
    verify_blockchain(attack_val, str(wallet_path), "Victor_bot")


def interactive_menu() -> None:
    client = BlockchainClient()
    while True:
        print("\n1. Create account")
        print("2. Show accounts and balances")
        print("3. Send coins")
        print("4. Stake coins")
        print("5. Unstake coins")
        print("6. Create block")
        print("7. Show block")
        print("8. Find transaction by ID")
        print("9. Verify chain")
        print("0. Exit")
        choice = input("> ").strip()
        if choice == "1":
            name = input("Name: ").strip()
            if name:
                client.create_user_account(name)
        elif choice == "2":
            name = input("Focus account (or empty): ").strip() or None
            client.va_show_accounts(name)
        elif choice == "3":
            s = input("From: ").strip()
            r = input("To: ").strip()
            amt = _read_int("Amount: ")
            if amt is not None:
                client.send_coins(s, r, amt)
        elif choice == "4":
            name = input("Account: ").strip()
            amt = _read_int("Amount: ")
            if amt is not None:
                client.stake(name, amt)
        elif choice == "5":
            name = input("Account: ").strip()
            amt = _read_int("Amount: ")
            if amt is not None:
                client.unstake(name, amt)
        elif choice == "6":
            client.create_new_block()
        elif choice == "7":
            num = _read_int("Block number: ")
            if num is not None:
                client.va_show_block(num)
        elif choice == "8":
            tx_id = input("Tx ID: ").strip()
            client.va_find_transaction(tx_id)
        elif choice == "9":
            client.load_or_init()
            verify_blockchain(client.chain, client.wallet_file, client.starting_validator)
        elif choice == "0":
            break


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_demo(cleanup_existing="--reset" in sys.argv)
    else:
        interactive_menu()