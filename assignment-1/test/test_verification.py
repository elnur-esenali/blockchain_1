import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from blockchain import Blockchain


class TestVerification(unittest.TestCase):
    def setUp(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as chain_file:
            self.path = Path(chain_file.name)
        self.addCleanup(self.path.unlink)
        self.blockchain = Blockchain(self.path)
        self.verifier = Blockchain(self.path)

        self.blockchain.add_record("Alice -> Bob: 30")
        with redirect_stdout(io.StringIO()):
            self.blockchain.mine_block("Miner1")
            self.blockchain.mine_block("Miner2")

    def assert_verification(self, valid, message):
        output = io.StringIO()
        with redirect_stdout(output):
            result = self.verifier.verify_chain()
        self.assertEqual(result, valid)
        self.assertEqual(output.getvalue().strip(), message)

    def test_valid_chain_reloads_shared_file(self):
        self.assertEqual(len(self.verifier.chain), 1)
        self.assert_verification(True, "Blockchain is valid")
        self.assertEqual(len(self.verifier.chain), 3)

    def test_wrong_block_number(self):
        self.blockchain.chain[1]["header"]["index"] = 5
        self.blockchain.save()
        self.assert_verification(False, "Block 1: wrong block number")

    def test_wrong_previous_hash(self):
        self.blockchain.chain[2]["header"]["prev_hash"] = "0" * 64
        self.blockchain.save()
        self.assert_verification(False, "Block 2: wrong previous hash")

    def test_changed_record_reports_first_error(self):
        self.blockchain.chain[1]["body"][1] = "Alice -> Bob: 999"
        self.blockchain.chain[2]["header"]["index"] = 5
        self.blockchain.save()
        self.assert_verification(False, "Block 1: wrong Merkle root")

    def test_wrong_block_hash(self):
        self.blockchain.chain[1]["hash"] = "0" * 64
        self.blockchain.save()
        self.assert_verification(False, "Block 1: wrong block hash")

    def test_invalid_proof_of_work(self):
        block = self.blockchain.chain[-1]
        header = block["header"]
        header["nonce"] += 1
        block_hash = Blockchain.header_hash(header)
        while block_hash.startswith("00"):
            header["nonce"] += 1
            block_hash = Blockchain.header_hash(header)
        block["hash"] = block_hash
        self.blockchain.save()
        self.assert_verification(False, "Block 2: invalid Proof of Work")

    def test_genesis_is_exempt_from_proof_of_work(self):
        genesis = self.blockchain.chain[0]
        genesis["header"]["timestamp"] = "2026-12-20T00:00:00+00:00"
        genesis["hash"] = Blockchain.header_hash(genesis["header"])
        self.assertFalse(genesis["hash"].startswith("00"))
        self.blockchain.chain = [genesis]
        self.blockchain.save()
        self.assert_verification(True, "Blockchain is valid")

    def test_missing_genesis(self):
        self.blockchain.chain = []
        self.blockchain.save()
        self.assert_verification(False, "Block 0: missing genesis block")


if __name__ == "__main__":
    unittest.main()
