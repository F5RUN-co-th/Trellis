"""Read-only: exact substring count in a UTF-8 file, with line numbers.
Usage: python exactcount.py <file> <text>
- text must not contain a newline; non-UTF-8 files fail loudly (rc 3)
- counts non-overlapping matches (str.count: "aa" in "aaa" = 1)"""
import sys

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        print("usage: exactcount.py <file> <text>"); return 2
    path, text = sys.argv[1], sys.argv[2]
    if "\n" in text:
        print("text must not contain a newline"); return 2
    try:
        data = open(path, encoding="utf-8", errors="strict").read()
    except UnicodeDecodeError as e:
        print(f"{path}: not valid UTF-8 ({e}) - count not reliable"); return 3
    lines = [i for i, l in enumerate(data.split("\n"), 1) if text in l]
    print(f"{path}: {data.count(text)} occurrence(s); lines: {lines if lines else '-'}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
