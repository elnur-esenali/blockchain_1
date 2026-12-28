import random


def mod_pow(base, exp, mod):
    if mod == 1:
        return 0

    result = 1
    base = base % mod

    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod

    return result

def gcd(a, b):
    while b != 0:
        a, b = b, a % b

    return a

def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1

    g, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1

    return g, x, y

def modinv(e, phi):
    g, x, _ = extended_gcd(e, phi)

    if g != 1:
        raise ValueError("e мен phi жай сандар емес")

    return x % phi

def is_prime(n, k=5):

    if n < 2:
        return False

    if n in (2, 3):
        return True

    if n % 2 == 0:
        return False

    r = 0
    s = n - 1
    while s % 2 == 0:
        r += 1
        s //= 2
    

    for i in range(k):
        a = random.randrange(2, n - 1)
        x = mod_pow(a, s, n)
        if x in (1, n - 1):
            continue

        for j in range(r - 1):
            x = mod_pow(x, 2, n)

            if x == n - 1:
                break

        else:
            return False

    return True

def generate_prime(bits=512):
    min_val = 2 ** (bits - 1)
    max_val = (2**bits) - 1

    while True:
        p = random.randint(min_val, max_val)

        if p % 2 == 0:
            p += 1

        if is_prime(p):
            return p