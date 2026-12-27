# Blockchain Technologies 1 - Assignment 1

A small Python blockchain with a SHA-256 implementation, Merkle trees, simple Proof of Work mining and verification. Two console clients can share the same JSON file.

**Learning project only.** This implementation is simplified and has not been audited. It must never be used for real data or real money.

## Requirements and launch

- Python 3.14 or newer.
- No external Python packages are needed.

From the project directory, open two terminals and run one command in each:

```powershell
python main.py Miner1
python main.py Miner2
```

Both clients use `chain.json` by default. To use a separate file for a demonstration, pass the same `--file` argument to both clients:

```powershell
python main.py Miner1 --file demo_chain.json
python main.py Miner2 --file demo_chain.json
```

Choose a menu option to add or list waiting records, mine a block, verify the blockchain, show block details, or verify a record with a Merkle proof. Enter `0` to exit. Enter records as text, for example `Alice -> Bob: 30`.

## Project structure

| File | Purpose |
| --- | --- |
| `task_1.py` | SHA-256 from scratch, used by every other task |
| `merkle_tree.py` | Merkle root, Merkle proof and proof verification |
| `blockchain.py` | Genesis block, JSON storage, mining and chain verification |
| `main.py` | Console menu and the avalanche effect demonstration |
| `chain.json` | Shared blockchain and waiting records |
| `test_hash.py`, `test_MerkleTree.py` | SHA-256 and Merkle tree tests |
| `test_mining.py`, `test_verification.py` | Mining and verification tests |

## Tests

```powershell
python -m unittest discover -v
python main.py --avalanche
```

The first command runs 20 unit tests. The second demonstrates the avalanche effect by changing one character and counting the changed bits in the hash.

## Known limits

- SHA-256 is used for the records and headers. Mining uses a fixed difficulty of two leading hexadecimal zeros.
- Records are plain text. The program does not check signatures, balances or ownership.
- Clients share a local JSON file. Concurrent mining and networking are outside this project.
- Someone who changes a block and recalculates the following blocks may produce a chain that passes verification.

## Contributions and tools

The original hash implementation, Merkle tree, block storage and mining loop were written by the student. Claude provided conceptual explanations, feedback and suggestions for test cases. Additional AI coding assistance changed the reward format, added chain verification and its tests, and produced the console client and mining tests. The `auto_` function names in `main.py` identify generated console functions.

Files containing AI-assisted code: `blockchain.py`, `main.py`, `test_mining.py`, `test_verification.py`.

The documentation was prepared with AI assistance. See [PROMPTS.md](assignment-1/report/PROMPTS.md) for the shared Claude conversation.
