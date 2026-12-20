import json
import os
from datetime import datetime, timezone

from task_1 import sha256
from merkle_tree import MerkleTree

DIFFICULTY_PREFIX = "00"

class Blockchain(object):
    def __init__(self, path = "chain.json", genesis_message = "Genesis block"):
        self.path = path
        self.genesis_message = genesis_message
        self.chain = []
        self.pending_records = []
        self.load()


    @staticmethod
    def header_hash(header):
        canon = json.dumps(header, sort_keys=True, separators = (",",":"), ensure_ascii = False)
        return sha256(canon)

    def create_genesis(self, miner = "genesis"):

        body = [self.genesis_message]
        merkle_root = MerkleTree(body).merkle_root()

        header = {
            "index": 0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "prev_hash": "",
            "merkle_root": merkle_root,
            "miner": miner,
            "nonce": 0,
        }

        return {
            "header": header,
            "body": body,
            "hash": self.header_hash(header),
        }

    def save(self):
        data = {
            "chain": self.chain,
            "pending_records": self.pending_records,
        }
        with open(self.path, "w", encoding = "utf-8") as f:
            json.dump(data, f, indent = 2, ensure_ascii= False)

    def load(self):
        if not os.path.exists(self.path):
            self.chain = [self.create_genesis()]
            self.pending_records = []
            self.save()
            return

        with open(self.path, "r", encoding="utf-8") as f:
            content = f.read()

        if not content.strip():
            self.chain = [self.create_genesis()]
            self.pending_records = []
            self.save()
            return

        data = json.loads(content)
        self.chain = data.get("chain") or [self.create_genesis()]
        self.pending_records = data.get("pending_records", [])

    def add_record(self, record):
        self.load()
        self.pending_records.append(record)
        self.save()
        return len(self.pending_records)

    def mine_block(self, miner, reward_amount=50):
        self.load()

        reward_record = f"REWARD:{miner}:{reward_amount}"
        body = [reward_record] + list(self.pending_records)
        merkle_root = MerkleTree(body).merkle_root()

        last_block = self.chain[-1]
        timestamp = datetime.now(timezone.utc).isoformat()
        nonce = 0

        header = {
            "index": last_block["header"]["index"] + 1,
            "timestamp": timestamp,
            "prev_hash": last_block["hash"],
            "merkle_root": merkle_root,
            "miner": miner,
            "nonce": nonce,
        }

        block_hash = self.header_hash(header)
        while not block_hash.startswith(DIFFICULTY_PREFIX):
            nonce += 1
            header["nonce"] = nonce
            block_hash = self.header_hash(header)

        block = {
            "header": header,
            "body": body,
            "hash": block_hash,
        }

        self.chain.append(block)
        self.pending_records = []
        self.save()

        print(
            f"Block #{header['index']} mined | records: {len(body)} | "
            f"merkle_root: {merkle_root} | nonce: {nonce} | "
            f"hash: {block_hash}"
        )
        return block