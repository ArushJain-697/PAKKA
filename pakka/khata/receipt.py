"""Worker-held receipt: ledger rows plus Merkle proofs that anyone can check offline.

The checking half of this file uses only hashlib and json, so a labour officer, an NGO or the
worker's cousin can copy this one file and verify a receipt without PAKKA's code or servers:

    python3 receipt.py receipt.json anchors.txt

A receipt alone proves only that its rows are consistent with each other. It is checked against
the outside world when each row's (size, root) pair appears in anchors published somewhere
PAKKA cannot rewrite. Without anchors the result says so and never claims a pass.
"""
import hashlib
import json
import sys

FORMAT = "pakka-receipt/1"


def _sha(data):
    return hashlib.sha256(data).digest()


def _digest(entry, previous):
    body = json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256((previous + body).encode()).hexdigest()


def _node(left, right):
    return _sha(b"\x01" + left + right)


def _split(n):
    return 1 << ((n - 1).bit_length() - 1)


def _rebuild(h, index, n, proof):
    if n == 1:
        return h if not proof else None
    if not proof:
        return None
    k = _split(n)
    sibling, rest = proof[-1], proof[:-1]
    if index < k:
        inner = _rebuild(h, index, k, rest)
        return None if inner is None else _node(inner, sibling)
    inner = _rebuild(h, index - k, n - k, rest)
    return None if inner is None else _node(sibling, inner)


def parse_anchors(text):
    """Lines of 'day size root'. Older two-field chain-head lines are ignored here."""
    found = set()
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1].isdigit():
            found.add((int(parts[1]), parts[2]))
    return found


def check(receipt, anchors=()):
    """{'problems': [...], 'rows': n, 'anchored': k}. No problems and anchored == rows means verified."""
    known = {(int(size), root) for size, root in anchors}
    if not isinstance(receipt, dict) or receipt.get("format") != FORMAT or not isinstance(receipt.get("rows"), list):
        return {"problems": ["this is not a PAKKA receipt"], "rows": 0, "anchored": 0}
    problems, anchored, seen = [], 0, set()
    for position, row in enumerate(receipt["rows"]):
        label = f"row {position}"
        try:
            index, size = row["index"], row["size"]
            if type(index) is not int or type(size) is not int or not 0 <= index < size:
                raise ValueError("index outside the tree")
            if index in seen:
                raise ValueError("the same ledger entry is listed twice")
            seen.add(index)
            if _digest(row["entry"], row["prev"]) != row["hash"]:
                raise ValueError("the entry does not match its hash")
            proof = [bytes.fromhex(p) for p in row["proof"]]
            if any(len(p) != 32 for p in proof):
                raise ValueError("a proof step is not a SHA-256 value")
            top = _rebuild(_sha(b"\x00" + bytes.fromhex(row["hash"])), index, size, proof)
            if top is None or top.hex() != row["root"]:
                raise ValueError("the proof does not lead to the stated root")
            if (size, row["root"]) in known:
                anchored += 1
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            problems.append(f"{label}: {error}")
    return {"problems": problems, "rows": len(receipt["rows"]), "anchored": anchored}


def build(book, indices, sizes=()):
    """Rows of `book` with proofs under the smallest published size that already contains each row."""
    from . import merkle
    leaves = [merkle.row_leaf(r) for r in book.rows]
    published = sorted(set(sizes))
    rows = []
    for i in indices:
        size = next((s for s in published if i < s <= len(leaves)), len(leaves))
        tree = leaves[:size]
        row = book.rows[i]
        rows.append({"index": i, "entry": row["entry"], "prev": row["prev"], "hash": row["hash"], "size": size,
                     "root": merkle.root(tree).hex(), "proof": [p.hex() for p in merkle.path(i, tree)]})
    return {"format": FORMAT, "rows": rows}


def verdict(result):
    if result["problems"]:
        return "FAILED"
    if not result["rows"]:
        return "EMPTY"
    return "VERIFIED" if result["anchored"] == result["rows"] else "CONSISTENT, NOT ANCHORED"


def main(argv):
    if not 1 <= len(argv) <= 2:
        print("usage: python3 receipt.py receipt.json [anchors.txt]")
        return 2
    with open(argv[0], encoding="utf-8") as handle:
        receipt = json.load(handle)
    anchors = set()
    if len(argv) == 2:
        with open(argv[1], encoding="utf-8") as handle:
            anchors = parse_anchors(handle.read())
    result = check(receipt, anchors)
    for problem in result["problems"]:
        print("problem:", problem)
    print(f"{verdict(result)}: {result['rows']} rows, {result['anchored']} matched to a published anchor")
    return {"VERIFIED": 0, "FAILED": 1}.get(verdict(result), 2)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
