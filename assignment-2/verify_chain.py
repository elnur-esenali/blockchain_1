from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
SRC_DIR = BASE_DIR.parent / "assignment-1" / "src"

for path in (str(BASE_DIR), str(SRC_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from merkle_tree import MerkleTree
from proof_of_stake import (
    BLOCK_REWARD,
    GENESIS_STAKE,
    WALLET_FILE,
    choose_validator,
    compute_block_header_hash,
    compute_merkle_root,
    create_genesis_block,
    get_validator_names,
)
from sha256 import sha256
from signature import verify
from transactions import apply_transaction, utxo_key, validate_transaction
from wallet import load_wallets


def _fail(block_number: int, reason: str) -> tuple[bool, str]:
    msg = f"Block {block_number}: {reason}"
    print(msg)
    return False, msg


def check_validator_and_signature_llm(
    block: dict[str, Any],
    block_number: int,
    previous_hash: str,
    utxo_set: dict[str, dict[str, Any]],
    wallets: dict[str, Any],
) -> tuple[bool, str]:
    header = block["header"]  # llm
    expected_addr = choose_validator(previous_hash, block_number, utxo_set)  # llm
    if header.get("validator_address") != expected_addr:  # llm
        return _fail(block_number, "wrong validator (llm)")  # llm
    address_to_name = get_validator_names(wallets)  # llm
    expected_name = address_to_name.get(expected_addr)  # llm
    if expected_name and header.get("validator") != expected_name:  # llm
        return _fail(block_number, "wrong validator name (llm)")  # llm
    account = wallets.get(expected_name or "")  # llm
    if not account:  # llm
        return _fail(block_number, "missing validator wallet (llm)")  # llm
    pub_key = tuple(account["public_key"])  # llm
    signature = header.get("signature")  # llm
    if not signature or not verify(block["hash"], signature, pub_key):  # llm
        return _fail(block_number, "wrong signature (llm)")  # llm
    return True, "OK"  # llm


def verify_blockchain(
    chain: list[dict[str, Any]],
    wallet_path: str = WALLET_FILE,
    starting_validator_name: str = "Victor_bot",
) -> tuple[bool, str]:
    wallets = load_wallets(wallet_path)
    if not isinstance(chain, list) or not chain:
        return _fail(0, "missing genesis block")

    utxo_set: dict[str, dict[str, Any]] = {}
    faucet_accounts: set[str] = set()
    previous_hash = ""
    blocks_after_genesis = 0

    starting_addr = (
        wallets[starting_validator_name]["address"]
        if starting_validator_name in wallets
        else None
    )

    for index, block in enumerate(chain):
        if not isinstance(block, dict) or not isinstance(block.get("header"), dict):
            return _fail(index, "invalid block header")

        header = block["header"]
        txs = block.get("transactions")
        if not isinstance(txs, list):
            return _fail(index, "invalid transactions list")

        if type(header.get("index")) is not int or header["index"] != index:
            return _fail(index, "wrong block number")

        if index == 0:
            if header.get("previous_hash") != "0" * 64:
                return _fail(index, "wrong previous hash")
        else:
            if header.get("previous_hash") != previous_hash:
                return _fail(index, "wrong previous hash")

        expected_merkle = compute_merkle_root(txs)
        if header.get("merkle_root") != expected_merkle:
            return _fail(index, "wrong Merkle root")

        expected_hash = compute_block_header_hash(header)
        if block.get("hash") != expected_hash:
            return _fail(index, "wrong block hash")

        if index == 0:
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return _fail(index, "invalid genesis transactions")
            g_out = txs[0].get("outputs", [])
            if (
                len(g_out) != 1
                or g_out[0].get("amount") != GENESIS_STAKE
                or not g_out[0].get("locked", False)
            ):
                return _fail(index, "invalid genesis stake output")
            apply_transaction(txs[0], utxo_set)
            previous_hash = expected_hash
            continue

        blocks_after_genesis += 1

        ok_val, val_msg = check_validator_and_signature_llm(
            block, index, previous_hash, utxo_set, wallets
        )
        if not ok_val:
            return False, val_msg

        reward_count = 0
        seen_inputs_in_block: set[str] = set()
        block_tx_ids = [tx.get("id", "") for tx in txs]
        if MerkleTree(block_tx_ids).merkle_root() != expected_merkle:
            return _fail(index, "wrong Merkle root")

        for tx in txs:
            tx_type = tx.get("type")
            if tx_type == "reward":
                reward_count += 1
                outs = tx.get("outputs", [])
                if len(outs) != 1 or outs[0].get("amount") != BLOCK_REWARD:
                    return _fail(index, "invalid reward amount")
                if outs[0].get("address") != header.get("validator_address"):
                    return _fail(index, "reward recipient mismatch")
                apply_transaction(tx, utxo_set)
                continue

            if tx_type == "faucet":
                outs = tx.get("outputs", [])
                if len(outs) != 1 or outs[0].get("amount") != 100:
                    return _fail(index, "invalid faucet amount")
                addr = outs[0].get("address")
                if starting_addr and addr == starting_addr:
                    return _fail(index, "starting validator cannot receive faucet")
                if addr in faucet_accounts:
                    return _fail(index, "duplicate faucet for account")
                faucet_accounts.add(addr)
                apply_transaction(tx, utxo_set)
                continue

            for inp in tx.get("inputs", []):
                key = utxo_key(inp["txid"], inp["out_index"])
                if key in seen_inputs_in_block:
                    return _fail(index, "double spend in block")
                seen_inputs_in_block.add(key)
                utxo = utxo_set.get(key)
                if utxo is None:
                    return _fail(index, "double spend or missing input")
                if tx_type in {"transfer", "stake"} and utxo.get("locked", False):
                    return _fail(index, "spending locked coins")

            inputs = tx.get("inputs", [])  # llm
            if not inputs:  # llm
                return _fail(index, "missing inputs (llm)")  # llm
            sender_name = get_validator_names(wallets).get(  # llm
                utxo_set.get(  # llm
                    utxo_key(inputs[0]["txid"], inputs[0]["out_index"]),  # llm
                    {},  # llm
                ).get("address", "")  # llm
            )  # llm

            sender_pub = (
                tuple(wallets[sender_name]["public_key"])
                if sender_name and sender_name in wallets
                else None
            )
            sender_addr = (
                wallets[sender_name]["address"]
                if sender_name and sender_name in wallets
                else None
            )

            valid_tx, reason = validate_transaction(
                tx=tx,
                utxo_set=utxo_set,
                pending_txs=[],
                sender_address=sender_addr,
                sender_public_key=sender_pub,
            )
            if not valid_tx:
                return _fail(index, f"invalid transaction ({reason})")

            apply_transaction(tx, utxo_set)

        if reward_count != 1:
            return _fail(index, "expected exactly one reward transaction")

        total_coins = sum(u["amount"] for u in utxo_set.values())
        expected_total = (
            GENESIS_STAKE
            + 100 * len(faucet_accounts)
            + BLOCK_REWARD * blocks_after_genesis
        )
        if total_coins != expected_total:
            return _fail(
                index,
                f"total coins mismatch ({total_coins} != {expected_total})",
            )

        previous_hash = expected_hash

    return True, "Blockchain is valid"


def run_attack_tests(chain_file: str = "chain_pos.json") -> None:
    path = BASE_DIR / chain_file
    if not path.exists():
        genesis, utxo_set = create_genesis_block("Victor_bot", WALLET_FILE)
        chain = [genesis]
        wallets = load_wallets(WALLET_FILE)
        from proof_of_stake import create_block
        from transactions import build_transaction
        from wallet import create_account


        pending = []
        for name in ("Alice", "Bob"):
            if name not in wallets:
                create_account(name, bits=512, filepath=WALLET_FILE)
        wallets = load_wallets(WALLET_FILE)
        for name in ("Alice", "Bob"):
            pending.append(
                build_transaction(
                    tx_type="faucet",
                    inputs=[],
                    outputs=[{"address": wallets[name]["address"], "amount": 100, "locked": False}],
                    note="faucet",
                )
            )
        create_block(chain, utxo_set, pending, wallets)
    else:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        chain = data["chain"] if isinstance(data, dict) else data

    verify_blockchain(chain)

    attack_amount = copy.deepcopy(chain)
    if len(attack_amount) > 1 and attack_amount[1]["transactions"]:
        attack_amount[1]["transactions"][0]["outputs"][0]["amount"] += 500
        attack_amount[1]["header"]["merkle_root"] = compute_merkle_root(
            attack_amount[1]["transactions"]
        )
        attack_amount[1]["hash"] = compute_block_header_hash(attack_amount[1]["header"])
    verify_blockchain(attack_amount)

    attack_double = copy.deepcopy(chain)
    if len(attack_double) > 2:
        spent_tx = next(
            (tx for tx in attack_double[1]["transactions"] if tx.get("type") != "reward"),
            None,
        )
        if spent_tx:
            attack_double[2]["transactions"].append(copy.deepcopy(spent_tx))
            attack_double[2]["header"]["merkle_root"] = compute_merkle_root(
                attack_double[2]["transactions"]
            )
    verify_blockchain(attack_double)

    attack_sig = copy.deepcopy(chain)
    if len(attack_sig) > 1:
        sig = attack_sig[1]["header"].get("signature")
        attack_sig[1]["header"]["signature"] = (sig + 1) if isinstance(sig, int) else "forged"
    verify_blockchain(attack_sig)

    attack_validator = copy.deepcopy(chain)
    if len(attack_validator) > 1:
        wallets = load_wallets(WALLET_FILE)
        other_name = next((n for n in wallets if n != attack_validator[1]["header"].get("validator")), None)
        if other_name:
            attack_validator[1]["header"]["validator"] = other_name
            attack_validator[1]["header"]["validator_address"] = wallets[other_name]["address"]
            attack_validator[1]["hash"] = compute_block_header_hash(attack_validator[1]["header"])
    verify_blockchain(attack_validator)


if __name__ == "__main__":
    run_attack_tests()