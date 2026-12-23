"""read-only: verdict of the B part alone. Run from <run_dir>/repo: python -I -B <this> <run_dir>. Exit 0 only for PASS. Needed before a rerun of main in the same run dir (freeze plan section 5)."""
import sys; sys.path.insert(0, "Scripts")
import host19_state as S, ad4_card as C; from host19_accept import resolve_b_start
rd = sys.argv[1]; st = S.judge(rd, resolve_b_start(rd)[0], list(C.RG14_TAGS), C.SPEC_SHA, C.closure_sha(), b_only=True)[0]
print(st); sys.exit(st != "PASS")
