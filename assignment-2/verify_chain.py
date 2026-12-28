# OpenAI Codex assisted with this revision. See the local commit for the exact changes.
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

from proof_of_stake import (
    BLOCK_REWARD,
    GENESIS_STAKE,
    WALLET_FILE,
    choose_validator,
    compute_block_header_hash,
    compute_merkle_root,
    get_validator_names,
)
from signature import verify
from transactions import compute_tx_id, apply_transaction, utxo_key, validate_transaction  # llm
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
    if type(signature) is not int or not verify(block["hash"], signature, pub_key):  # llm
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
    confirmed_ids: set[str] = set()  # llm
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
        if not isinstance(txs, list) or not txs:  # llm
            return _fail(index, "invalid transactions list")

        if type(header.get("index")) is not int or header["index"] != index:
            return _fail(index, "wrong block number")

        if index == 0:
            if header.get("previous_hash") != "0" * 64:
                return _fail(index, "wrong previous hash")
        else:
            if header.get("previous_hash") != previous_hash:
                return _fail(index, "wrong previous hash")

        seen_inputs_in_block: set[str] = set()  # llm
        for tx in txs:  # llm
            if not isinstance(tx, dict) or not isinstance(tx.get("inputs"), list):  # llm
                return _fail(index, "invalid transaction format")  # llm
            try:  # llm
                expected_id = compute_tx_id(tx)  # llm
            except (KeyError, TypeError, ValueError, AttributeError):  # llm
                return _fail(index, "malformed transaction payload")  # llm
            if tx.get("id") != expected_id:  # llm
                return _fail(index, "transaction ID mismatch")  # llm
            if not isinstance(tx["type"], str):  # llm
                return _fail(index, "invalid transaction type")  # llm
            for inp in tx["inputs"]:  # llm
                key = utxo_key(inp["txid"], inp["out_index"])  # llm
                if key in seen_inputs_in_block:  # llm
                    return _fail(index, "double spend in block")  # llm
                seen_inputs_in_block.add(key)  # llm
            if expected_id in confirmed_ids:  # llm
                return _fail(index, "duplicate transaction ID")  # llm
            confirmed_ids.add(expected_id)  # llm
            if tx.get("type") in {"genesis", "faucet", "reward"}:  # llm
                ok, reason = validate_transaction(tx, utxo_set)  # llm
                if not ok:  # llm
                    return _fail(index, reason)  # llm
                if tx["type"] == "genesis" and index != 0:  # llm
                    return _fail(index, "genesis outside block zero")  # llm

        expected_merkle = compute_merkle_root(txs)
        if header.get("merkle_root") != expected_merkle:
            return _fail(index, "wrong Merkle root")

        try:  # llm
            expected_hash = compute_block_header_hash(header)  # llm
        except (KeyError, TypeError):  # llm
            return _fail(index, "incomplete block header")  # llm
        if block.get("hash") != expected_hash:
            return _fail(index, "wrong block hash")

        if index == 0:
            if len(txs) != 1 or txs[0].get("type") != "genesis":
                return _fail(index, "invalid genesis transactions")
            g_out = txs[0].get("outputs", [])
            if (
                len(g_out) != 1
                or g_out[0].get("address") != starting_addr  # llm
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
    if not path.exists():  # llm
        from client import BlockchainClient  # llm
        from uuid import uuid4  # llm

        scratch = BASE_DIR / f"checks-{uuid4().hex}"  # llm
        scratch.mkdir()  # llm
        try:  # llm
            sample = BlockchainClient(str(scratch / "sample.json"), str(scratch / "wallet.json"))  # llm
            sample.create_user_account("Alice")  # llm
            sample.create_user_account("Bob")  # llm
            sample.create_new_block()  # llm
            sample.send_coins("Alice", "Bob", 30)  # llm
            sample.create_new_block()  # llm
            run_verification_checks(sample.chain, sample.wallet_file, sample.starting_validator)  # llm
        finally:  # llm
            (scratch / "sample.json").unlink(missing_ok=True)  # llm
            (scratch / "wallet.json").unlink(missing_ok=True)  # llm
            scratch.rmdir()  # llm
        return  # llm

    with open(path, "r", encoding="utf-8") as f:  # llm
        data = json.load(f)  # llm
    chain = data["chain"] if isinstance(data, dict) else data  # llm
    run_verification_checks(chain, WALLET_FILE)  # llm


def run_verification_checks(chain, wallet_path, starting_validator="Victor_bot"):  # llm
    """Run each check on a separate in-memory copy of the same chain."""  # llm
    print("Original chain")  # llm
    ok, message = verify_blockchain(chain, wallet_path, starting_validator)  # llm
    if not ok:  # llm
        raise ValueError(message)  # llm
    print(message)  # llm
    wallets = load_wallets(wallet_path)  # llm
    for label in ("Changed amount", "Double spend", "Forged signature", "Wrong validator"):  # llm
        candidate = copy.deepcopy(chain)  # llm
        print(label)  # llm
        if len(candidate) < 2:  # llm
            print("Skipped: create a block first")  # llm
            continue  # llm
        block = candidate[1]  # llm
        header = block["header"]  # llm
        if label == "Changed amount":  # llm
            block["transactions"][0]["outputs"][0]["amount"] += 500  # llm
        elif label == "Double spend":  # llm
            payment = next(((b, tx) for b in candidate for tx in b["transactions"]  # llm
                            if tx["type"] == "transfer"), None)  # llm
            if payment is None:  # llm
                print("Skipped: confirm a transfer first")  # llm
                continue  # llm
            containing_block, transfer = payment  # llm
            containing_block["transactions"].append(copy.deepcopy(transfer))  # llm
        elif label == "Forged signature":  # llm
            header["signature"] += 1  # llm
        else:  # llm
            other = next((name for name in wallets if name != header["validator"]), None)  # llm
            if other is None:  # llm
                print("Skipped: add another account first")  # llm
                continue  # llm
            header["validator"] = other  # llm
            header["validator_address"] = wallets[other]["address"]  # llm
            block["hash"] = compute_block_header_hash(header)  # llm
        accepted, _ = verify_blockchain(candidate, wallet_path, starting_validator)  # llm
        if accepted:  # llm
            raise AssertionError(f"Unexpected acceptance: {label}")  # llm


if __name__ == "__main__":
    run_attack_tests()
