from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent.parent / "assignment-1" / "src"
sys.path.insert(0, str(SRC_DIR))

from sha256 import sha256
from RSA import generate_key
from RSA_math import mod_pow

def hash_to_int(message, n):

  digest = sha256(message)

  if isinstance(digest, str):
    h = int(digest, 16)
  elif isinstance(digest, (bytes, bytearray)):
    h = int.from_bytes(digest, byteorder="big")
  else:
    h = int(digest)

  return h % n


def sign(message, private_key):

  d, n = private_key
  h = hash_to_int(message, n)

  return mod_pow(h, d, n)


def verify(message, signature, public_key):

  e, n = public_key
  h =   hash_to_int(message, n)

  return mod_pow(signature, e, n) == h


if __name__ == "__main__":
  pub_key, priv_key = generate_key(bits=512)
  wrong_pub_key, _ = generate_key(bits=512)

  message = "Blockchain assignment 2 digital signature test"
  signature = sign(message, priv_key)

  print("1. Valid signature:", verify(message, signature, pub_key))

  tampered_message = message + "!"
  print(
      "2. Changed message:", verify(tampered_message, signature, pub_key)
  )

  print("3. Wrong public key:", verify(message, signature, wrong_pub_key))