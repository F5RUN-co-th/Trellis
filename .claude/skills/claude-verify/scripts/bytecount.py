"""Read-only: byte, CR, LF and CRLF counts per file. Usage: python bytecount.py <file> [<file> ...]"""
import sys

def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        print("usage: bytecount.py <file> [...]"); return 2
    for path in sys.argv[1:]:
        b = open(path, "rb").read()
        cr, lf, crlf = b.count(b"\r"), b.count(b"\n"), b.count(b"\r\n")
        print(f"{path}: bytes={len(b)} CR={cr} LF={lf} CRLF={crlf}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
