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
from signature import sign, verify

VALID_TYPES = {"genesis", "faucet", "reward", "transfer", "stake", "unstake"}
NO_INPUT_TYPES = {"genesis", "faucet", "reward"}


def utxo_key(txid: str, out_index: int) -> str:
    return f"{txid}:{out_index}"


def _canonical_payload(tx: dict[str, Any], include_id: bool = False) -> str:
    unsigned_inputs = [
        {"txid": inp["txid"], "out_index": inp["out_index"]}
        for inp in tx.get("inputs", [])
    ]
    payload: dict[str, Any] = {
        "type": tx["type"],
        "inputs": unsigned_inputs,
        "outputs": tx["outputs"],
        "note": tx.get("note", ""),
        "timestamp": tx["timestamp"],
    }
    if include_id and "id" in tx:
        payload["id"] = tx["id"]
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))


def compute_tx_id(tx: dict[str, Any]) -> str:
    return sha256(_canonical_payload(tx, include_id=False))


def _is_whole_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def build_transaction(
    tx_type: str,
    inputs: list[dict[str, Any]],
    outputs: list[dict[str, Any]],
    note: str = "",
    sender_private_key: tuple[int, int] | None = None,
    timestamp: float | None = None,
) -> dict[str, Any]:
    if tx_type not in VALID_TYPES:
        raise ValueError(f"Unknown transaction type: {tx_type}")

    normalized_outputs = [
        {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", tx_type == "stake")),
        }
        for out in outputs
    ]

    tx: dict[str, Any] = {
        "type": tx_type,
        "inputs": [
            {
                "txid": inp["txid"],
                "out_index": inp["out_index"],
                "signature": inp.get("signature"),
            }
            for inp in inputs
        ],
        "outputs": normalized_outputs,
        "note": note,
        "timestamp": time.time() if timestamp is None else timestamp,
    }

    if sender_private_key is not None and tx_type not in NO_INPUT_TYPES:
        sig_message = _canonical_payload(tx, include_id=False)
        sig = sign(sig_message, sender_private_key)
        for inp in tx["inputs"]:
            inp["signature"] = sig

    tx["id"] = compute_tx_id(tx)
    return tx


def _reject(reason: str) -> tuple[bool, str]:
    print(f"REJECTED: {reason}")
    return False, reason


def validate_transaction(
    tx: dict[str, Any],
    utxo_set: dict[str, dict[str, Any]],
    pending_txs: list[dict[str, Any]] | None = None,
    sender_address: str | None = None,
    sender_public_key: tuple[int, int] | None = None,
) -> tuple[bool, str]:
    pending_txs = pending_txs or []
    tx_type = tx.get("type")
    if not isinstance(tx_type, str) or tx_type not in VALID_TYPES:  # generated
        return _reject(f"invalid transaction type: {tx_type}")

    outputs = tx.get("outputs", [])
    if not isinstance(outputs, list) or not outputs:  # generated
        return _reject("transaction must have at least one output")

    for idx, out in enumerate(outputs):
        if not isinstance(out, dict) or not isinstance(out.get("address"), str) or not out["address"]:  # generated
            return _reject(f"output {idx} needs a recipient")  # generated
        if type(out.get("locked")) is not bool:  # generated
            return _reject(f"output {idx} needs a lock flag")  # generated
        if not _is_whole_positive_int(out.get("amount")):
            return _reject(f"output {idx} amount must be a positive whole integer")

    inputs = tx.get("inputs")  # generated
    if not isinstance(inputs, list):  # generated
        return _reject("invalid inputs")  # generated
    if any(not isinstance(inp, dict) or not isinstance(inp.get("txid"), str)  # generated
           or type(inp.get("out_index")) is not int or inp["out_index"] < 0 for inp in inputs):  # generated
        return _reject("invalid input reference")  # generated
    if type(tx.get("timestamp")) not in (int, float) or tx.get("id") != compute_tx_id(tx):  # generated
        return _reject("transaction ID mismatch")  # generated
    if any(ptx.get("id") == tx["id"] for ptx in pending_txs):  # generated
        return _reject("duplicate pending transaction")  # generated

    if tx_type in NO_INPUT_TYPES:
        if inputs or len(outputs) != 1 or outputs[0]["locked"] != (tx_type == "genesis"):  # generated
            return _reject("invalid system transaction")  # generated
        if tx_type == "faucet" and outputs[0]["amount"] != 100:  # generated
            return _reject("invalid faucet amount")  # generated
        return True, "OK"

    if not inputs:
        return _reject("non-system transaction must have inputs")
    if tx_type == "stake" and not any(out["locked"] for out in outputs):  # generated
        return _reject("stake requires a locked output")  # generated
    if tx_type == "transfer" and any(out["locked"] for out in outputs):  # generated
        return _reject("transfer cannot lock coins")  # generated

    seen_in_tx: set[str] = set()
    pending_spent: set[str] = set()
    for ptx in pending_txs:
        for pinp in ptx.get("inputs", []):
            pending_spent.add(utxo_key(pinp["txid"], pinp["out_index"]))

    input_sum = 0
    sig_message = _canonical_payload(tx, include_id=False)

    for idx, inp in enumerate(inputs):
        key = utxo_key(inp["txid"], inp["out_index"])

        if key in seen_in_tx:
            return _reject(f"duplicate input {key} in transaction")
        seen_in_tx.add(key)

        if key in pending_spent:
            return _reject(f"input {key} is already used in a waiting transaction")

        utxo = utxo_set.get(key)
        if utxo is None:
            return _reject(f"input {key} does not exist or is already spent")

        owner = utxo["address"]
        if sender_address is not None and owner != sender_address:
            return _reject(f"input {key} does not belong to sender")

        if tx_type in {"transfer", "stake"} and utxo.get("locked", False):
            return _reject(f"{tx_type} cannot spend locked output {key}")

        if tx_type == "unstake" and not utxo["locked"]:  # generated
            return _reject("unstake requires locked inputs")  # generated
        if tx_type in {"stake", "unstake"} and any(out["address"] != owner for out in outputs):  # generated
            return _reject("staking outputs must return to their owner")  # generated

        sig = inp.get("signature")
        pub_key = sender_public_key
        if pub_key is None and ":" in owner:
            parts = owner.split(":", 1)
            if parts[0].isdigit() and parts[1].isdigit():
                pub_key = (int(parts[0]), int(parts[1]))

        if type(sig) is not int or pub_key is None or not verify(sig_message, sig, pub_key):  # generated
            return _reject(f"invalid signature on input {key}")

        input_sum += utxo["amount"]

    output_sum = sum(out["amount"] for out in outputs)

    if input_sum != output_sum:
        return _reject(f"inputs sum ({input_sum}) != outputs sum ({output_sum})")

    if tx_type == "unstake":
        # Replay queued changes in the same order as block creation.
        projected = utxo_set.copy()  # generated
        for pending in pending_txs:  # generated
            apply_transaction(pending, projected)  # generated
        apply_transaction(tx, projected)  # generated
        if not any(out["locked"] for out in projected.values()):  # generated
            return _reject("unstake would leave no locked coins in the system")  # generated

    return True, "OK"


def add_to_waiting_list(
    tx: dict[str, Any],
    utxo_set: dict[str, dict[str, Any]],
    waiting_list: list[dict[str, Any]],
    sender_address: str | None = None,
    sender_public_key: tuple[int, int] | None = None,
) -> bool:
    ok, _ = validate_transaction(
        tx=tx,
        utxo_set=utxo_set,
        pending_txs=waiting_list,
        sender_address=sender_address,
        sender_public_key=sender_public_key,
    )
    if not ok:
        return False
    waiting_list.append(tx)
    return True


def apply_transaction(tx: dict[str, Any], utxo_set: dict[str, dict[str, Any]]) -> None:
    if tx["type"] not in NO_INPUT_TYPES:
        for inp in tx.get("inputs", []):
            utxo_set.pop(utxo_key(inp["txid"], inp["out_index"]), None)

    for idx, out in enumerate(tx.get("outputs", [])):
        utxo_set[utxo_key(tx["id"], idx)] = {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", tx["type"] == "stake")),
        }


if __name__ == "__main__":
    from wallet import create_account, create_faucet_transaction, get_balance, load_wallets

    wallet_path = BASE_DIR / "wallet.json"
    wallets = load_wallets(str(wallet_path))
    for name in ("Alice", "Bob"):
        if name not in wallets:
            create_account(name, bits=512, filepath=str(wallet_path))
    wallets = load_wallets(str(wallet_path))

    alice = wallets["Alice"]
    bob = wallets["Bob"]
    utxo_set: dict[str, dict[str, Any]] = {}
    waiting_list: list[dict[str, Any]] = []

    faucet = create_faucet_transaction(alice["address"], amount=100)
    faucet_tx = build_transaction(
        tx_type="faucet",
        inputs=[],
        outputs=faucet["outputs"],
        note="faucet",
        timestamp=time.time(),
    )
    apply_transaction(faucet_tx, utxo_set)

    alice_priv = tuple(alice["private_key"])
    alice_pub = tuple(alice["public_key"])
    tx_valid = build_transaction(
        tx_type="transfer",
        inputs=[{"txid": faucet_tx["id"], "out_index": 0}],
        outputs=[
            {"address": bob["address"], "amount": 30, "locked": False},
            {"address": alice["address"], "amount": 70, "locked": False},
        ],
        note="for lunch",
        sender_private_key=alice_priv,
    )
    print("Valid transfer added:", add_to_waiting_list(tx_valid, utxo_set, waiting_list, alice["address"], alice_pub))

    tx_double = build_transaction(
        tx_type="transfer",
        inputs=[{"txid": faucet_tx["id"], "out_index": 0}],
        outputs=[{"address": bob["address"], "amount": 100, "locked": False}],
        note="double spend",
        sender_private_key=alice_priv,
    )
    print("Double spend added:", add_to_waiting_list(tx_double, utxo_set, waiting_list, alice["address"], alice_pub))

    apply_transaction(tx_valid, utxo_set)
    print("Alice balance:", get_balance(alice["address"], utxo_set))
    print("Bob balance:", get_balance(bob["address"], utxo_set))
