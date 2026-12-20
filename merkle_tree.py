from task_1 import sha256


class MerkleTree(object):
    def __init__(self, records):
        self.records = records


    def merkle_root(self):
        if not self.records:
            return ""

        level = []

        for i in self.records:
            level.append(sha256(i))

        while len(level) > 1:
            if len(level) % 2 != 0:
                level.append(level[-1])

            next_level = []

            for i in range(0, len(level), 2):
                next_level.append(sha256(level[i] + level[i + 1]))

            level = next_level


        return level[0]

    def merkle_proof(self, ind):

        if not self.records:
            return []

        if ind < 0 or ind >= len(self.records):
            raise IndexError("index out of range")

        level = []
        for i in self.records:
            level.append(sha256(i))

        proof = []
        idx = ind

        while len(level) > 1:
            if len(level) % 2 != 0:
                level.append(level[-1])

            if idx % 2 == 0:
                proof.append(("right", level[idx + 1]))
            else:
                proof.append(("left", level[idx - 1]))

            next_level = []

            for i in range(0, len(level), 2):
                next_level.append(sha256(level[i] + level[i + 1]))

            level = next_level
            idx //= 2

        return proof





    def verify_proof(self, record, proof, root):

        current = sha256(record)

        for side, sibl in proof:
            if side == "left":
                current = sha256(sibl + current)
            elif side == "right":
                current = sha256(current + sibl)
            else:
                raise ValueError(f"unknown proof side: {side}")

        return current == root

