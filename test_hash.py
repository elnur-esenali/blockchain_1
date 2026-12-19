import unittest
from task_1 import sha256



class test_sha256(unittest.TestCase):
    def test_empty(self):
        expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        self.assertEqual(sha256(""), expected)
        self.assertEqual(sha256(b""), expected)

    def test_abc(self):
        expected = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        self.assertEqual(sha256("abc"), expected)
        self.assertEqual(sha256(b"abc"), expected)

    def test_two_blocks_fips(self):
        message = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"
        expected = "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        self.assertEqual(sha256(message), expected)

    def test_utf8_and_determinism(self):
        first = sha256("Менің атым Елнур")
        second = sha256("Менің атым Елнур".encode("utf-8"))
        self.assertEqual(first, second)
        self.assertEqual(sha256("Менің атым Елнур"), first)

if __name__ == "__main__":
    unittest.main()
