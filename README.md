# Blockchain Technologies 1

## Assignment 2 · Signed transactions and Proof of Stake

The console client stores a local chain in JSON. A transfer consumes unspent transaction outputs (UTXOs) and returns change to the sender. Validators lock coins to participate in block creation. Two clients can read the same files on one computer.

**Learning project only.** The wallet stores private keys in plain text. The RSA implementation uses small keys and textbook operations. Never use this project for real data or real money.

### Run from the repository root

Use Python 3.14 as specified in [pyproject.toml](pyproject.toml). All application imports use the standard library or files in this repository. Keep `assignment-1/src` alongside `assignment-2` so the hash and Merkle tree imports resolve.

```powershell
python -X utf8 -B assignment-2/client.py
```

Run this command in two terminals for the shared-file scenario. Take turns writing to the chain. Both clients use `assignment-2/chain_pos.json` and `assignment-2/wallet.json`. The latter contains private keys. Keep wallet files local, including `demo_wallet.json`. The client reads and rewrites the JSON files without a cross-process lock.

### Reproduce the demonstration

Start with a fresh checkout for the balances below. Use **6** after each group of changes to confirm them. In the second terminal, select **2** and press Enter at the account prompt to refresh all balances.

| Step | Action in the first client | What to check |
| --- | --- | --- |
| 1 | Use **1** twice to create Alice and Bob, then **6**. | Both receive 100. Victor_bot has 10 available and 50 locked. |
| 2 | Use **3** to send 30 from Alice to Bob, then **6**. | Alice has 70, Bob has 130, and Victor_bot has 20 available and 50 locked. |
| 3 | Try sending 500 from Alice to Bob. | The client reports insufficient funds. |
| 4 | Use **4** to stake 50 for Bob, then **6**. Try sending 130 from Bob. | Bob has 80 available and 50 locked. The client rejects the payment. |
| 5 | Create more blocks with **6**. Inspect them with **7**. | Check the validator and the reward. Use **5** and **6** to release part of a stake. |
| 6 | Choose **9** in the second client. Use **0** to exit. | A valid chain prints `Blockchain is valid`. For a rejected chain, the verifier prints the block number and reason. |

Use **2** with an account name to see its history. **7** shows a block by height, starting at zero. Copy a full transaction ID from **7** and paste it into **8** to inspect its inputs, outputs and confirmation status. Pending IDs are also available in the local chain file.

### Checks and experiments

The automated suite creates isolated chains and wallets, then removes them at the end. Run from the repository root.

```powershell
python -X utf8 -B -m unittest discover -s assignment-2 -p "test_*.py" -v
```

The 11 tests cover RSA, signatures, UTXO spending, two clients, stake changes, 100 consecutive blocks, verification, account history and the menu. The negative cases print rejection reasons. The final unittest status is `OK` when all checks pass.

Run the following examples in a clean copy to keep the demonstration separate from any existing data. The experiment can add accounts to the default wallet.

```powershell
python -X utf8 -B assignment-2/RSA.py
python -X utf8 -B assignment-2/signature.py
python -X utf8 -B assignment-2/transactions.py
python -X utf8 -B assignment-2/proof_of_stake.py
python -X utf8 -B assignment-2/client.py --demo
```

- The RSA example prints the round-trip result. The signature example should print `True`, `False`, `False` for the original message, a changed message and another key.
- The transaction example checks a payment and a conflicting pending spend. The stake experiment counts 100 blocks after two setup blocks. The stake split is 50, 30 and 20 coins.
- The demo creates two client objects sharing `demo_chain.json` and `demo_wallet.json`. It tests invalid copies in memory. Adding `--reset` to `--demo` deletes those two demo files before starting.

The demo prints the result for the original chain and four separate copies. The checks cover an altered amount, a repeated transfer, an invalid signature and a different validator. To inspect the default chain independently, run the verifier. If there is no saved chain, it builds an isolated sample. A saved chain needs a confirmed payment to demonstrate repeated spending.

```powershell
python -X utf8 -B assignment-2/verify_chain.py
```

### Source map

| Module | Role |
| --- | --- |
| [RSA_math.py](assignment-2/RSA_math.py) and [RSA.py](assignment-2/RSA.py) | Integer arithmetic, Miller-Rabin prime checks, RSA key generation and UTF-8 message blocks |
| [signature.py](assignment-2/signature.py) | Signs and verifies a SHA-256 digest using the RSA operations |
| [wallet.py](assignment-2/wallet.py) | Stores key pairs by account name and formats the public address as `e:n` |
| [transactions.py](assignment-2/transactions.py) | Defines transaction IDs, checks input ownership and amounts, and updates unspent outputs |
| [proof_of_stake.py](assignment-2/proof_of_stake.py) | Creates genesis, selects validators, signs blocks, issues rewards and runs the experiment |
| [verify_chain.py](assignment-2/verify_chain.py) | Replays the chain and checks block links, signatures, rewards and total supply |
| [client.py](assignment-2/client.py) | Runs the menu, explorer, persistence and demo |

The signature code reduces the digest modulo the RSA modulus. If the modulus is smaller than the digest range, several digest values can map to the same integer. The default keys here use two 512-bit prime candidates, so the 256-bit digest already fits. SHA-256 and the Merkle tree come from [Assignment 1](assignment-1/src/).

### Storage and contributions

Each client verifies the saved blocks before it rebuilds balances. The local wallet supplies the validator public keys. The console supports sequential access to the same files from two processes. Keep both the chain and its matching wallet when moving a local session.

I used Google Gemini to review and correct Tasks 4–7. OpenAI Codex contributed to the ledger checks, block construction, verifier, client, automated tests and documentation. The code history records these revisions separately.

[PDF report](assignment-2/report/Assignment_2_Report.pdf) · [Editable report](assignment-2/report/draft-2.md) · [Screenshots](assignment-2/report/screenshots/) · [Prompt record](PROMPTS.md)

## Assignment 1 · Proof of Work

The original instructions below use the [assignment-1 branch](https://github.com/elnur-esenali/blockchain_1/tree/assignment-1) directory layout.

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
