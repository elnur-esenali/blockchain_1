import json
import os
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "assignment-1" / "src"
sys.path.insert(0, str(SRC_DIR))

from RSA import generate_key
from sha256 import sha256

WALLET_FILE = os.path.join(os.path.dirname(__file__), "wallet.json")


def _address_from_public_key(public_key):
    e, n = public_key
    return f"{e}:{n}"


def load_wallets(filepath=WALLET_FILE):
    if not os.path.exists(filepath):
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_wallets(wallets, filepath=WALLET_FILE):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(wallets, f, indent=4)


def create_account(name, bits=512, filepath=WALLET_FILE):

    wallets = load_wallets(filepath)
    if name in wallets:
        raise ValueError(f"'{name}' аккаунты бұрыннан бар!")

    public_key, private_key = generate_key(bits=bits)
    address = _address_from_public_key(public_key)

    wallets[name] = {
        "address": address,
        "public_key": list(public_key),   # [e, n]
        "private_key": list(private_key), # [d, n]
    }
    save_wallets(wallets, filepath)
    return wallets[name]


def create_faucet_transaction(recipient_address, amount=100):


    tx = {
        "type": "faucet",
        "inputs": [],
        "outputs": [
            {
                "address": recipient_address,
                "amount": amount,
            }
        ],
    }
    tx_data = json.dumps(tx, sort_keys=True)
    tx["txid"] = sha256(tx_data)
    return tx


def get_balance(address, utxo_set):

    balance = 0
    for utxo in utxo_set.values():
        if utxo["address"] == address:
            balance += utxo["amount"]
    return balance


def apply_transaction_to_utxo(tx, utxo_set):

    for inp in tx.get("inputs", []):
        utxo_key = (inp["txid"], inp["out_index"])
        utxo_set.pop(utxo_key, None)

    for idx, out in enumerate(tx.get("outputs", [])):
        utxo_set[(tx["txid"], idx)] = {
            "address": out["address"],
            "amount": out["amount"],
        }


if __name__ == "__main__":
    utxo_set = {}

    name = "Alice"
    try:
        alice = create_account(name, bits=512)
        print(f"Жаңа аккаунт жасалды: {name}")
    except ValueError:
        alice = load_wallets()[name]
        print(f"Аккаунт wallet.json файлынан оқылды: {name}")

    print(f"Адрес (алғашқы 40 символ): {alice['address'][:40]}...")

    faucet_tx = create_faucet_transaction(alice["address"], amount=100)
    print(f"Faucet txid: {faucet_tx['txid']}")

    apply_transaction_to_utxo(faucet_tx, utxo_set)
    balance = get_balance(alice["address"], utxo_set)
    print(f"{name} балансы: {balance} coins")