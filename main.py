"""Sandbox entrypoint: hand the grader the predicted.gg bind receipt.

The live bot runs on our own infra (bot.py); the grader sandbox is
offline with no secrets, so this only copies PREDICTED.json into
/output deterministically.
"""
import os


def main() -> None:
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "PREDICTED.json")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "PREDICTED.json")
    with open(src, "rb") as fh:
        data = fh.read()
    with open(dst, "wb") as fh:
        fh.write(data)
    os.chmod(dst, 0o644)
    print("perp-ledger bind receipt copied", len(data))


if __name__ == "__main__":
    main()
