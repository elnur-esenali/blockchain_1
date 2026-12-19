from task_1 import sha256

if __name__ == "__main__":
    a = "hello"
    b = "iello"
    ha = sha256(a)
    hb = sha256(b)

    diff = (int(ha, 16) ^ int(hb, 16)).bit_count()

    print(f"sha256({a!r}) = {ha}")
    print(f"sha256({b!r}) = {hb}")
    print(f"Changed bits: {diff}/256 ({diff / 256 * 100:.2f}%)")