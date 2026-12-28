# OpenAI Codex assisted with this revision. See the local commit for the exact changes.
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR.parent / "assignment-1" / "src"

for path in (str(BASE_DIR), str(SRC_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from sha256 import sha256
from merkle_tree import MerkleTree
from signature import sign, verify
from transactions import apply_transaction, build_transaction, validate_transaction
from wallet import create_account, load_wallets

WALLET_FILE = str(BASE_DIR / "wallet.json")
GENESIS_STAKE = 50
BLOCK_REWARD = 10


def compute_block_header_hash(block_header: dict[str, Any]) -> str:
    unsigned_header = {
        "index": block_header["index"],
        "previous_hash": block_header["previous_hash"],
        "timestamp": block_header["timestamp"],
        "validator": block_header["validator"],
        "validator_address": block_header["validator_address"],
        "merkle_root": block_header["merkle_root"],
    }
    raw = json.dumps(unsigned_header, sort_keys=True, separators=(",", ":"))
    return sha256(raw)


def compute_merkle_root(transactions: list[dict[str, Any]]) -> str:
    if not transactions:
        return sha256("")
    tx_ids = [tx["id"] for tx in transactions]
    return MerkleTree(tx_ids).merkle_root()


def get_stakes(utxo_set: dict[str, dict[str, Any]]) -> dict[str, int]:
    stakes: dict[str, int] = {}

    for utxo in utxo_set.values():
        if utxo.get("locked", False):
            addr = utxo["address"]
            stakes[addr] = stakes.get(addr, 0) + utxo["amount"]

    return stakes


def get_validator_names(wallets: dict[str, Any]) -> dict[str, str]:
    return {info["address"]: name for name, info in wallets.items()}


def choose_validator(
    previous_hash: str,
    block_number: int,
    utxo_set: dict[str, dict[str, Any]],
) -> str:
    stakes = get_stakes(utxo_set)
    total_stake = sum(stakes.values())

    if total_stake <= 0:
        raise ValueError("No locked coins available for staking")

    seed_hex = sha256(f"{previous_hash}{block_number}")
    seed = int(seed_hex, 16)
    ticket = seed % total_stake

    running_total = 0
    for address in sorted(stakes.keys()):
        running_total += stakes[address]
        if running_total > ticket:
            return address

    return sorted(stakes.keys())[-1]


def create_genesis_block(
    starting_validator_name: str = "Victor_bot",
    wallet_path: str = WALLET_FILE,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    wallets = load_wallets(wallet_path)

    if starting_validator_name not in wallets:
        create_account(starting_validator_name, bits=512, filepath=wallet_path)
        wallets = load_wallets(wallet_path)

    validator_addr = wallets[starting_validator_name]["address"]

    genesis_tx = build_transaction(
        tx_type="genesis",
        inputs=[],
        outputs=[
            {
                "address": validator_addr,
                "amount": GENESIS_STAKE,
                "locked": True,
            }
        ],
        note="genesis stake",
        timestamp=time.time(),
    )

    utxo_set: dict[str, dict[str, Any]] = {}
    apply_transaction(genesis_tx, utxo_set)

    header = {
        "index": 0,
        "previous_hash": "0" * 64,
        "timestamp": time.time(),
        "validator": "GENESIS",
        "validator_address": "",
        "merkle_root": compute_merkle_root([genesis_tx]),
    }
    block_hash = compute_block_header_hash(header)
    header["signature"] = None

    block = {
        "header": header,
        "hash": block_hash,
        "transactions": [genesis_tx],
    }
    return block, utxo_set


def create_block(
    chain: list[dict[str, Any]],
    utxo_set: dict[str, dict[str, Any]],
    pending_txs: list[dict[str, Any]],
    wallets: dict[str, Any],
) -> dict[str, Any] | None:
    prev_block = chain[-1]
    block_number = prev_block["header"]["index"] + 1
    previous_hash = prev_block["hash"]

    chosen_address = choose_validator(previous_hash, block_number, utxo_set)
    address_to_name = get_validator_names(wallets)
    chosen_name = address_to_name.get(chosen_address, chosen_address[:16])

    if chosen_name not in wallets:
        print(f"Whose turn: {chosen_name} (private key not found in wallet)")
        return None

    validator_wallet = wallets[chosen_name]
    validator_priv = tuple(validator_wallet["private_key"])
    validator_pub = tuple(validator_wallet["public_key"])

    reward_tx = build_transaction(
        tx_type="reward",
        inputs=[],
        outputs=[
            {
                "address": chosen_address,
                "amount": BLOCK_REWARD,
                "locked": False,
            }
        ],
        note=f"block {block_number} reward",
        timestamp=time.time(),
    )

    valid_txs = [reward_tx]
    staged = utxo_set.copy()  # bot
    apply_transaction(reward_tx, staged)  # bot
    seen_ids = {reward_tx["id"]}  # bot
    for tx in pending_txs:  # bot
        if tx.get("type") not in {"faucet", "transfer", "stake", "unstake"}:  # bot
            continue  # bot
        if tx.get("id") in seen_ids:  # bot
            continue  # bot
        ok, _ = validate_transaction(tx, staged)  # bot
        if ok:  # bot
            valid_txs.append(tx)  # bot
            seen_ids.add(tx["id"])  # bot
            apply_transaction(tx, staged)  # bot

    header = {
        "index": block_number,
        "previous_hash": previous_hash,
        "timestamp": time.time(),
        "validator": chosen_name,
        "validator_address": chosen_address,
        "merkle_root": compute_merkle_root(valid_txs),
    }

    block_hash = compute_block_header_hash(header)
    signature = sign(block_hash, validator_priv)

    if not verify(block_hash, signature, validator_pub):
        print(f"Invalid signature for validator {chosen_name}")
        return None

    header["signature"] = signature

    utxo_set.clear()  # bot
    utxo_set.update(staged)  # bot

    block = {
        "header": header,
        "hash": block_hash,
        "transactions": valid_txs,
    }
    chain.append(block)
    pending_txs.clear()
    return block


def stake_coins(
    validator_name: str,
    amount: int,
    utxo_set: dict[str, dict[str, Any]],
    wallets: dict[str, Any],
    waiting_list: list[dict[str, Any]],
) -> bool:
    if validator_name not in wallets:  # bot
        print(f"REJECTED: unknown account {validator_name}")  # bot
        return False  # bot
    if type(amount) is not int or amount <= 0:  # bot
        print("REJECTED: amount must be a positive integer")  # bot
        return False  # bot
    account = wallets[validator_name]
    addr = account["address"]
    priv = tuple(account["private_key"])
    pub = tuple(account["public_key"])

    inputs = []
    gathered = 0
    reserved = {f"{i['txid']}:{i['out_index']}" for tx in waiting_list for i in tx["inputs"]}  # bot
    for key, utxo in utxo_set.items():
        if key in reserved:  # bot
            continue  # bot
        if utxo["address"] == addr and not utxo.get("locked", False):
            txid, out_index = key.split(":")
            inputs.append({"txid": txid, "out_index": int(out_index)})
            gathered += utxo["amount"]
            if gathered >= amount:
                break

    if gathered < amount:
        print(f"REJECTED: insufficient eligible coins (need {amount}, have {gathered})")  # bot
        return False

    outputs = [{"address": addr, "amount": amount, "locked": True}]
    change = gathered - amount

    if change > 0:
        outputs.append({"address": addr, "amount": change, "locked": False})

    tx = build_transaction(
        tx_type="stake",
        inputs=inputs,
        outputs=outputs,
        note="stake coins",
        sender_private_key=priv,
    )
    ok, _ = validate_transaction(tx, utxo_set, waiting_list, addr, pub)

    if not ok:
        return False

    waiting_list.append(tx)
    return True


def unstake_coins(
    validator_name: str,
    amount: int,
    utxo_set: dict[str, dict[str, Any]],
    wallets: dict[str, Any],
    waiting_list: list[dict[str, Any]],
) -> bool:
    if validator_name not in wallets:  # bot
        print(f"REJECTED: unknown account {validator_name}")  # bot
        return False  # bot
    if type(amount) is not int or amount <= 0:  # bot
        print("REJECTED: amount must be a positive integer")  # bot
        return False  # bot
    account = wallets[validator_name]
    addr = account["address"]
    priv = tuple(account["private_key"])
    pub = tuple(account["public_key"])

    inputs = []
    gathered = 0

    reserved = {f"{i['txid']}:{i['out_index']}" for tx in waiting_list for i in tx["inputs"]}  # bot
    for key, utxo in utxo_set.items():
        if key in reserved:  # bot
            continue  # bot

        if utxo["address"] == addr and utxo.get("locked", False):
            txid, out_index = key.split(":")
            inputs.append({"txid": txid, "out_index": int(out_index)})
            gathered += utxo["amount"]

            if gathered >= amount:
                break

    if gathered < amount:
        print(f"REJECTED: insufficient eligible coins (need {amount}, have {gathered})")  # bot
        return False

    outputs = [{"address": addr, "amount": amount, "locked": False}]
    remaining_locked = gathered - amount

    if remaining_locked > 0:
        outputs.append({"address": addr, "amount": remaining_locked, "locked": True})

    tx = build_transaction(
        tx_type="unstake",
        inputs=inputs,
        outputs=outputs,
        note="unstake coins",
        sender_private_key=priv,
    )
    ok, _ = validate_transaction(tx, utxo_set, waiting_list, addr, pub)

    if not ok:
        return False

    waiting_list.append(tx)
    return True


def run_experiment_bot(num_blocks: int = 100) -> None:  # bot
    wallets = load_wallets(WALLET_FILE)  # bot

    for name in ("Victor_bot", "Alice", "Bob"):  # bot
        if name not in wallets:  # bot
            create_account(name, bits=512, filepath=WALLET_FILE)  # bot

    wallets = load_wallets(WALLET_FILE)  # bot

    genesis_block, utxo_set = create_genesis_block("Victor_bot", WALLET_FILE)  # bot
    chain = [genesis_block]  # bot
    waiting_list: list[dict[str, Any]] = []  # bot

    # 1. Faucet транзакцияларын (әрқайсысына 100 монета) күту тізіміне қосып, блокқа жазу  # bot
    for name in ("Alice", "Bob"):  # bot
        faucet_tx = build_transaction(  # bot
            tx_type="faucet",  # bot
            inputs=[],  # bot
            outputs=[{"address": wallets[name]["address"], "amount": 100, "locked": False}],  # bot
            note="faucet",  # bot
        )  # bot
        waiting_list.append(faucet_tx)  # bot

    create_block(chain, utxo_set, waiting_list, wallets)  # bot

    # 2. Stake транзакцияларын жасау (Alice: 30, Bob: 20) және блокқа жазу  # bot
    for name, amount in (("Alice", 30), ("Bob", 20)):  # bot
        stake_coins(name, amount, utxo_set, wallets, waiting_list)  # bot

    create_block(chain, utxo_set, waiting_list, wallets)  # bot

    stakes = get_stakes(utxo_set)  # bot
    total_stake = sum(stakes.values())  # bot

    counts: dict[str, int] = {name: 0 for name in ("Victor_bot", "Alice", "Bob")}  # bot

    for _ in range(num_blocks):  # bot
        block = create_block(chain, utxo_set, waiting_list, wallets)  # bot
        if block is not None:  # bot
            v_name = block["header"]["validator"]  # bot
            counts[v_name] = counts.get(v_name, 0) + 1  # bot

    print(f"Total blocks created: {num_blocks}")  # bot
    print(f"{'Validator':<15} | {'Stake':<6} | {'Stake %':<8} | {'Blocks':<6} | {'Block %':<8}")  # bot
    print("-" * 55)  # bot

    for name in ("Victor_bot", "Alice", "Bob"):  # bot
        addr = wallets[name]["address"]  # bot
        stake_amt = stakes.get(addr, 0)  # bot
        stake_share = (stake_amt / total_stake) * 100  # bot
        block_amt = counts.get(name, 0)  # bot
        block_share = (block_amt / num_blocks) * 100  # bot
        print(f"{name:<15} | {stake_amt:<6} | {stake_share:>6.1f}% | {block_amt:<6} | {block_share:>6.1f}%")  # bot

if __name__ == "__main__":
    run_experiment_bot(100)
