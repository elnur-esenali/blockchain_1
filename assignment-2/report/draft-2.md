# Assignment 2 · Accounts, signatures, UTXO and Proof of Stake

Yelnur Yessenali  |  Blockchain Technologies 1

## Statement of contribution

I developed the seven features in this project. Google Gemini helped review and correct Tasks 4–7. OpenAI Codex contributed to the final implementation of Tasks 4–7, wrote the regression tests, ran the demonstrations, captured the screenshots and prepared the documentation and report, including the excerpts and explanations.

## Repository and history

[Repository](https://github.com/elnur-esenali/blockchain_1) · [Branch assignment-2](https://github.com/elnur-esenali/blockchain_1/tree/assignment-2)

- Assignment 1 final commit `00508acc6b5d16fd7aa1b7e13646a940f1494e11`
- Assignment 2 local code and tests `955bfced89fa4a577b638b98aa32e94099a5c7ad`

| Commit | Author | Message | Module |
| --- | --- | --- | --- |
| 11c3215 | yelnur-yessenali | First task | RSA.py and RSA_math.py |
| 267953e | yelnur-yessenali | Second task | signature.py |
| ebb207e | yelnur-yessenali | Third task | wallet.py |
| 133b25e | yelnur-yessenali | Fourth task | transactions.py |
| de773bc | yelnur-yessenali | bot: fix pending_txs check and faucet in experiment | proof_of_stake.py |
| 15f3a6a | yelnur-yessenali | Sixth task | verify_chain.py |
| 9c5e909 | yelnur-yessenali | seventh task | client.py |
| d5f7ad2 | OpenAI Codex | generated / bot / llm / view by assistant: validate UTXO state, replay the chain and display verification results | Tasks 4–7 |
| 955bfce | OpenAI Codex | [AI] Add eleven ledger, client, RSA and Proof of Stake regression tests | test_assignment2.py |

## Gemini conversations

[Shared session 1](https://share.gemini.google/LMJ1zjoNtW8o) · [Shared session 2](https://share.gemini.google/MBzXExcTvD2N)

## Contributions

| Task | Student work | Review and tools | Commit |
| --- | --- | --- | --- |
| 1. RSA encryption | RSA arithmetic and encryption | None reported | 11c3215 |
| 2. Digital signatures | Signing and verification | None reported | 267953e |
| 3. Accounts and wallets | Wallet and addresses | None reported | ebb207e |
| 4. Transactions and UTXOs | Signed payments and UTXO handling | Gemini review and transaction checks | 133b25e |
| 5. Proof of Stake | Staking and block creation | Gemini review and experiment | de773bc |
| 6. Full chain verification | Replay, signatures and supply | Gemini review and validator checks | 15f3a6a |
| 7. Console client and explorer | Menu and explorer | Gemini review and console changes | 9c5e909 |

The final implementation and automated tests are recorded separately in the last two commits.

## Implementation

### Task 1. RSA encryption

RSA.py    /    lines 36–43 · 11c3215

```python
    ciphertext_blocks = []
    for i in range(0, len(data), max_chunk_size):
        chunk = data[i:i + max_chunk_size]
        message_int = int.from_bytes(chunk, byteorder='big')
        cipher_int = mod_pow(message_int, e, n)
        ciphertext_blocks.append(cipher_int)

    return ciphertext_blocks
```

**Contribution.** The student implemented UTF-8 message handling and the RSA operations.

The program encodes the message as UTF-8 and splits it into chunks that fit the modulus. Each chunk becomes an integer before the public-key operation. Decryption joins the decoded blocks before converting the bytes back to text. This allows one message to span several blocks.

**Check.** The example restored its original text. The automated test also recovered a long UTF-8 message split across multiple blocks.

### Task 2. Digital signatures

signature.py    /    lines 25–38 · 267953e

```python
def sign(message, private_key):

  d, n = private_key
  h = hash_to_int(message, n)

  return mod_pow(h, d, n)


def verify(message, signature, public_key):

  e, n = public_key
  h =   hash_to_int(message, n)

  return mod_pow(signature, e, n) == h
```

**Contribution.** The student wrote the digest conversion, signing function and verification function.

The signer hashes the message using SHA-256 from Assignment 1. It uses the private key to sign the resulting integer. The verifier computes the digest again and checks the signature with the public key. A change to the message changes the digest that the verifier expects.

**Check.** The signature example returned True for the original message, False for a changed message and False for a different public key.

### Task 3. Accounts and wallets

wallet.py    /    lines 38–47 · ebb207e

```python
    public_key, private_key = generate_key(bits=bits)
    address = _address_from_public_key(public_key)

    wallets[name] = {
        "address": address,
        "public_key": list(public_key),   # [e, n]
        "private_key": list(private_key), # [d, n]
    }
    save_wallets(wallets, filepath)
    return wallets[name]
```

**Contribution.** The student wrote the account creation and wallet storage functions.

Each account stores a public key, a private key and the address derived from its public key. The wallet file maps a readable name to these values. The client queues a 100-coin faucet payment for each new ordinary account. Only confirmed outputs contribute to the displayed balance.

**Check.** At height 1 Alice and Bob each held 100 coins. The initial validator held 50 locked coins and the first reward of 10.

### Task 4. Transactions and UTXOs

transactions.py    /    lines 161–173 · 133b25e

```python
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
```

**Contribution.** The student wrote these input checks. Gemini helped review transaction handling and comments.

An input identifies an output by its transaction ID and output number. The first set prevents a payment from listing the same input twice. The second set reserves inputs for payments already in the queue. Looking up the remaining reference in the UTXO set establishes that the output still exists.

**Check.** The first client queued a payment of 30. The second client could not spend the same input while the first payment waited for confirmation.

### Task 5. Proof of Stake

proof_of_stake.py    /    lines 74–82 · de773bc

```python
    seed_hex = sha256(f"{previous_hash}{block_number}")
    seed = int(seed_hex, 16)
    ticket = seed % total_stake

    running_total = 0
    for address in sorted(stakes.keys()):
        running_total += stakes[address]
        if running_total > ticket:
            return address
```

**Contribution.** The student wrote the selection loop. Gemini assisted with the separate experiment.

The previous hash and the new block number determine a ticket. Each address receives a range of tickets equal to its locked balance. Sorting the addresses lets two clients walk through the same ranges in the same order. A stake first affects selection after the block that confirms it.

**Check.** With 50, 30 and 20 locked coins, the validators produced 44, 36, 20 blocks respectively in the independent experiment.

### Task 6. Full chain verification

verify_chain.py    /    lines 103–111 · d5f7ad2

```python
        for tx in txs:  # llm
            if not isinstance(tx, dict) or not isinstance(tx.get("inputs"), list):  # llm
                return _fail(index, "invalid transaction format")  # llm
            try:  # llm
                expected_id = compute_tx_id(tx)  # llm
            except (KeyError, TypeError, ValueError, AttributeError):  # llm
                return _fail(index, "malformed transaction payload")  # llm
            if tx.get("id") != expected_id:  # llm
                return _fail(index, "transaction ID mismatch")  # llm
```

**Contribution.** The verification excerpt comes from the implementation commit d5f7ad2. Gemini reviewed validator checks.

The verifier reads each transaction before building the Merkle tree. It reconstructs the transaction ID from the signed fields and compares the result with the stored ID. A mismatch stops replay at the first affected block. The verifier then uses the checked IDs to compute the Merkle root.

**Check.** The second client accepted the original chain. The verifier rejected all four changed copies and reported the first affected block in each one.

### Task 7. Console client and explorer

client.py    /    lines 246–256 · 9c5e909

```python
    def va_find_transaction(self, tx_id: str) -> None:
        self.load_or_init()
        for block in self.chain:
            for tx in block.get("transactions", []):
                if tx.get("id") == tx_id:
                    print(f"Transaction: {tx_id}")
                    print("Status: confirmed")
                    print(f"Block: {block['header']['index']}")
                    self.va_show_io(tx)  # assistant
                    print("View: virtual assistant")
                    return
```

**Contribution.** The student and Gemini contributed the search view. The later implementation commit added the input and output details.

The explorer refreshes its local state from the shared file before searching. The transaction ID connects a confirmed payment to its block, inputs and outputs. If the search finds no match in the blocks, it checks the waiting list. A second client can see the payment move from waiting to confirmed.

**Check.** The second client located all three transfers by full ID. The account histories show the sender, recipient and balance changes.

## Two clients sharing a chain

The screenshots show live Python output in a temporary local browser viewer. Two Python processes opened the same chain and wallet. The process IDs identify each client. Client A submitted the transfers and created each block. Client B reloaded the files and verified the chain after each transfer.

| Block | Payment | Coins | Transaction ID | Block hash |
| --- | --- | --- | --- | --- |
| 2 | Alice -> Bob | 30 | 34368eb3c2c3a7bae51255fdecc3379f737894322b7e0ba9f6358aae9d70f198 | f5652ddb3fed0baff03b4bedb2c436e0b9587f7fd6502d7d85c1f5732faf6273 |
| 3 | Bob -> Victor_bot | 10 | f64daa269bf7e354b5aa38c96630efd5023fdcc20982ad98de4e992993c5f5b0 | c1e33b598b01b301d9d09ced88de7797243ab1b1a06e49f0f02377d58b4e7397 |
| 4 | Victor_bot -> Alice | 5 | 46553bda19a80ed09d92d7fc7447d075b146a822d53970cc9683709d98dab13d | 5e8f2b690bb118ace73f52b6afd918a4d3ebcc459c25211f9a8036152d7cb62b |

### Two clients reading one chain

![Two clients reading one chain](screenshots/accounts.png)

Genesis locks 50 coins for Victor_bot. Alice and Bob each receive 100 coins from the faucet in block 1. Block rewards add ten coins to the selected validator’s available balance. Both clients show the same account totals at height 4.

### Alice pays Bob 30 coins

![Alice pays Bob 30 coins](screenshots/block2.png)

Alice spends her 100-coin faucet output. The first output pays Bob 30 and the second returns 70 to Alice. Her history records a net debit of 30. Bob’s history records the matching credit.

### Bob pays the validator 10 coins

![Bob pays the validator 10 coins](screenshots/block3.png)

Bob spends his 100-coin faucet output. The transaction pays 10 to Victor_bot and returns 90 to Bob. He still owns the 30 coins from Alice. His two available outputs now add up to 120.

### The validator pays Alice 5 coins

![The validator pays Alice 5 coins](screenshots/block4.png)

Victor_bot sends 5 to Alice. Her balance rises from 70 to 75. The three transfers preserve the supply of 290 coins, which consists of the initial 50, two faucet payments of 100 and four rewards of 10.

### Balances after Bob locks 50 coins

![Balances after Bob locks 50 coins](screenshots/advance.png)


### Payment rejected against the available balance

![Payment rejected against the available balance](screenshots/stake.png)

Bob locks 50 of his 120 coins in block 5. His spendable balance falls to 70 and his total stays at 120. A payment of 130 exceeds the available outputs. The second client shows the same available and locked balances.

### Verification of the original and four copies

![Verification of the original and four copies](screenshots/verify.png)

Client B verified the original chain at height 5. Each check then used a separate in-memory copy. The verifier reported the first affected height and the reason for rejection in each case.

### 100 measured blocks

![100 measured blocks](screenshots/experiment.png)

The experiment used a separate chain and counted 100 blocks after two setup blocks. The largest difference between stake share and block share was 6 percentage points. Each new chain has a different initial hash and timestamps, so a later run can give different counts.

### Eleven automated tests

![Eleven automated tests](screenshots/tests.png)

The test suite used a separate wallet and chain files. It checked payments, signatures, staking, replay, the explorer and the output of menu option 9. The 100-block test also checked the final supply and total locked balance.

## Statement of contribution

I developed the seven features in this project. Google Gemini helped review and correct Tasks 4–7. OpenAI Codex contributed to the final implementation of Tasks 4–7, wrote the regression tests, ran the demonstrations, captured the screenshots and prepared the documentation and report, including the excerpts and explanations.
