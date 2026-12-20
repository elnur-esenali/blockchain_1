import argparse
from pathlib import Path

from blockchain import Blockchain
from merkle_tree import MerkleTree
from task_1 import sha256


AUTHOR = "Yelnur Yessenali"
DEFAULT_CHAIN = Path(__file__).resolve().with_name("chain.json")


def show_avalanche():
    a = "hello"
    b = "iello"
    ha = sha256(a)
    hb = sha256(b)

    diff = (int(ha, 16) ^ int(hb, 16)).bit_count()

    print(f"sha256({a!r}) = {ha}")
    print(f"sha256({b!r}) = {hb}")
    print(f"Changed bits: {diff}/256 ({diff / 256 * 100:.2f}%)")


def auto_show_menu(blockchain, miner):
    print(f"\n=== My Blockchain ===   author: {AUTHOR}   interface: automatic")
    print(f"Miner: {miner}   file: {blockchain.path}   blocks: {len(blockchain.chain)}")
    print("1. Add a record")
    print("2. Show waiting records")
    print("3. Mine")
    print("4. Verify")
    print("5. Show blocks and block details")
    print("6. Check a record with a Merkle proof")
    print("0. Exit")


def auto_add_record(blockchain):
    record = input("Enter a record: ").strip()
    if not record:
        print("Record cannot be empty.")
        return
    count = blockchain.add_record(record)
    print(f"Record added. Waiting records: {count}")


def auto_show_records(records):
    for index, record in enumerate(records):
        print(f"  [{index}] {record}")


def auto_show_waiting_records(blockchain):
    if not blockchain.pending_records:
        print("No waiting records.")
        return
    print("Waiting records:")
    auto_show_records(blockchain.pending_records)


def auto_read_index(prompt, length):
    value = input(prompt).strip()
    if not value:
        return None

    try:
        index = int(value)
    except ValueError:
        print("Please enter a number.")
        return None

    if not 0 <= index < length:
        print("Number out of range.")
        return None

    return index


def auto_select_block(blockchain):
    if not blockchain.chain:
        print("No blocks available.")
        return None

    for index, block in enumerate(blockchain.chain):
        header = block["header"]
        print(
            f"Block #{index} | miner: {header['miner']} | "
            f"records: {len(block['body'])} | hash: {block['hash']}"
        )

    index = auto_read_index("Block number (Enter to go back): ", len(blockchain.chain))
    if index is None:
        return None
    return blockchain.chain[index]


def auto_show_block_details(blockchain):
    block = auto_select_block(blockchain)
    if block is None:
        return

    print("Block header:")
    for field, value in block["header"].items():
        print(f"  {field}: {value}")
    print(f"  hash: {block['hash']}")
    print("Block records:")
    auto_show_records(block["body"])


def auto_check_merkle_proof(blockchain):
    block = auto_select_block(blockchain)
    if block is None:
        return

    records = block["body"]
    if not records:
        print("Block has no records.")
        return

    auto_show_records(records)
    index = auto_read_index("Record index (Enter to go back): ", len(records))
    if index is None:
        return

    tree = MerkleTree(records)
    proof = tree.merkle_proof(index)
    root = block["header"]["merkle_root"]

    print(f"Record: {records[index]}")
    print(f"Merkle root: {root}")
    print("Merkle proof:")
    for side, sibling in proof:
        print(f"  {side}: {sibling}")
    if not proof:
        print("  No sibling hashes (single record).")

    if tree.verify_proof(records[index], proof, root):
        print("Merkle proof is valid")
    else:
        print("Merkle proof is invalid")


def auto_run_client(blockchain, miner):
    while True:
        try:
            blockchain.load()
        except (OSError, ValueError) as error:
            print(f"Cannot read blockchain: {error}")

        auto_show_menu(blockchain, miner)
        choice = input("Choose an option: ").strip()

        if choice == "0":
            print("Goodbye!")
            return
        if choice == "4":
            blockchain.verify_chain()
            continue

        try:
            blockchain.load()
            if choice == "1":
                auto_add_record(blockchain)
            elif choice == "2":
                auto_show_waiting_records(blockchain)
            elif choice == "3":
                blockchain.mine_block(miner)
            elif choice == "5":
                auto_show_block_details(blockchain)
            elif choice == "6":
                auto_check_merkle_proof(blockchain)
            else:
                print("Invalid option. Try again.")
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            print(f"Command failed: {error}")


def main():
    parser = argparse.ArgumentParser(description="Console blockchain client")
    parser.add_argument("miner", nargs="?", help="Miner name")
    parser.add_argument("--file", type=Path, default=DEFAULT_CHAIN, help="Shared blockchain JSON file")
    parser.add_argument("--avalanche", action="store_true", help="Show the Task 1 avalanche effect")
    args = parser.parse_args()

    if args.avalanche:
        show_avalanche()
        return

    miner = args.miner if args.miner is not None else input("Miner name: ")
    miner = miner.strip()
    if not miner:
        parser.error("Miner name cannot be empty.")

    try:
        blockchain = Blockchain(args.file)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    auto_run_client(blockchain, miner)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
