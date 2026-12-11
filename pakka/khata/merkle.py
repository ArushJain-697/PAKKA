"""Merkle tree over ledger rows, shaped like RFC 6962 (0x00 leaf prefix, 0x01 node prefix).

A worker keeps one row plus its audit path. With only the published root, anyone can check that
the row was in the ledger, without being shown any other worker's rows.
"""
import hashlib

EMPTY = hashlib.sha256(b"").digest()


def _sha(data):
    return hashlib.sha256(data).digest()


def leaf(data):
    return _sha(b"\x00" + data)


def node(left, right):
    return _sha(b"\x01" + left + right)


def _split(n):
    """Largest power of two strictly below n."""
    return 1 << ((n - 1).bit_length() - 1)


def root(leaves):
    n = len(leaves)
    if n == 0:
        return EMPTY
    if n == 1:
        return leaves[0]
    k = _split(n)
    return node(root(leaves[:k]), root(leaves[k:]))


def path(index, leaves):
    """Sibling hashes from the leaf up to the root, deepest first."""
    n = len(leaves)
    if not 0 <= index < n:
        raise ValueError("no such leaf")
    if n == 1:
        return []
    k = _split(n)
    if index < k:
        return path(index, leaves[:k]) + [root(leaves[k:])]
    return path(index - k, leaves[k:]) + [root(leaves[:k])]


def _rebuild(h, index, n, proof):
    if n == 1:
        return h if not proof else None
    if not proof:
        return None
    k = _split(n)
    sibling, rest = proof[-1], proof[:-1]
    if index < k:
        inner = _rebuild(h, index, k, rest)
        return None if inner is None else node(inner, sibling)
    inner = _rebuild(h, index - k, n - k, rest)
    return None if inner is None else node(sibling, inner)


def verify(leaf_hash, index, size, proof, expected_root):
    """True only if the leaf at `index` of a tree of `size` leaves hashes up to `expected_root`."""
    if not 0 <= index < size or any(len(p) != 32 for p in proof):
        return False
    return _rebuild(leaf_hash, index, size, list(proof)) == expected_root


def row_leaf(row):
    """A ledger row is committed by its own chained hash, which already covers its entry."""
    return leaf(bytes.fromhex(row["hash"]))


def ledger_root(book, size=None):
    rows = book.rows if size is None else book.rows[:size]
    return root([row_leaf(r) for r in rows])
