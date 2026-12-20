import unittest
from merkle_tree import MerkleTree
from task_1 import sha256


class TestMerkleTree(unittest.TestCase):
    def test_empty_records(self):
        tree = MerkleTree([])
        self.assertEqual(tree.merkle_root(), "")
        self.assertEqual(tree.merkle_proof(0), [])

    def test_single_record(self):
        tree = MerkleTree(["a"])
        root = tree.merkle_root()
        self.assertEqual(root, sha256("a"))
        self.assertEqual(tree.merkle_proof(0), [])
        self.assertTrue(tree.verify_proof("a", [], root))

    def test_known_roots(self):
        tree_ab = MerkleTree(["a", "b"])
        self.assertEqual(
            tree_ab.merkle_root(),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )

        tree_abc = MerkleTree(["a", "b", "c"])
        self.assertEqual(
            tree_abc.merkle_root(),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_valid_proofs(self):
        for records in [["a", "b"], ["a", "b", "c"], ["a", "b", "c", "d"], ["a", "b", "c", "d", "e"]]:
            tree = MerkleTree(records)
            root = tree.merkle_root()
            for i, rec in enumerate(records):
                proof = tree.merkle_proof(i)
                self.assertTrue(tree.verify_proof(rec, proof, root))

    def test_invalid_record_or_proof(self):
        tree = MerkleTree(["a", "b", "c"])
        root = tree.merkle_root()
        proof = tree.merkle_proof(0)

        self.assertFalse(tree.verify_proof("x", proof, root))
        self.assertFalse(tree.verify_proof("a", proof, "0" * 64))

    def test_index_out_of_range(self):
        tree = MerkleTree(["a", "b", "c"])
        with self.assertRaises(IndexError):
            tree.merkle_proof(-1)
        with self.assertRaises(IndexError):
            tree.merkle_proof(3)


if __name__ == "__main__":
    unittest.main()