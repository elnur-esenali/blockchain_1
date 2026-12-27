from RSA_math import generate_prime, gcd, modinv, mod_pow

def generate_key(bits=512):

    p = generate_prime(bits)
    q = generate_prime(bits)

    while q == p:
        q = generate_prime(bits)

    n = p * q
    phi = (p - 1) * (q - 1)

    e = 65537
    if gcd(e, phi) != 1:
        e = 3
        while gcd(e, phi) != 1:
            e += 2

    d = modinv(e, phi)

    public_key = (e, n)
    private_key = (d, n)

    return public_key, private_key

def encrypt(message, public_key):

    e, n = public_key
    data = message.encode('utf-8')

    max_chunk_size = (n.bit_length() - 1) // 8
    if max_chunk_size <= 0:
        raise ValueError("Кілт өлшемі (n) шифрлау үшін тым кішкентай")

    ciphertext_blocks = []
    for i in range(0, len(data), max_chunk_size):
        chunk = data[i:i + max_chunk_size]
        message_int = int.from_bytes(chunk, byteorder='big')
        cipher_int = mod_pow(message_int, e, n)
        ciphertext_blocks.append(cipher_int)

    return ciphertext_blocks


def decrypt(ciphertext_blocks, private_key):

    d, n = private_key
    decrypted_bytes = bytearray()

    for cipher_int in ciphertext_blocks:
        message_int = mod_pow(cipher_int, d, n)
        byte_len = (message_int.bit_length() + 7) // 8
        chunk = message_int.to_bytes(byte_len, byteorder='big') if byte_len > 0 else b'\x00'

        decrypted_bytes.extend(chunk)

    return decrypted_bytes.decode('utf-8')



if __name__ == "__main__":
    pub, priv = generate_key(bits=512)
    print(f"n биттік ұзындығы: {pub[1].bit_length()} бит")

    text = "RSA тесті"
    encrypted = encrypt(text, pub)
    decrypted = decrypt(encrypted, priv)

    print(f"Блоктар саны: {len(encrypted)}")
    print(f"Сәйкестік: {text == decrypted}")