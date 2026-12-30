"""Task selection for PS (prompt sensitivity; docs/ps.md; written 2026-12-30 BEFORE the draw).
COUNTS AND IDS ONLY: reads tools/oolong_inventory.json (LFS sha256 of the shards at the pinned revision 81d2f8d9...)
and the metadata columns id, dataset, context_len, context_window_id and answer_type of the local shard copies that
hold the 16K rows of imdb, metaphors and multinli (each sha256-checked against the inventory; a mismatch or a missing
shard is fatal; no text column is read). Writes dataset names, window ids, task ids and answer-type counts only.

Data option (i) of the project lead's decision of 2026-12-30 (deviation from the first PS order: too few unused
trec_coarse 16K tasks; LOG.md 2026-12-30).

Selection rule (fixed in this docstring and in docs/ps.md before the draw; this file's sha256 is recorded in LOG.md
before it is run):
1. Source: the OOLONG-synth test-split windows at 16,384 tokens of the datasets imdb, metaphors and multinli
   (2 windows each, 6 windows, 150 tasks). Every answer type is kept; nothing else (answer type, window, shard)
   enters the draw.
2. Unused check (fatal if it fails): none of the 150 task ids may occur, as a number not adjacent to another digit
   or a hex letter a-f / A-F (amended 2026-12-30 before the draw: two digit runs inside random hex request ids of a
   vLLM log matched the digit-only rule),
   in any text file under the scan roots given on the command line (stored run outputs, raw analysis output, push
   folders, the repository; files with the binary suffixes of SKIP are not read), nor in any file or folder name
   under them (run ids name trajectory folders). A fixed-string grep pre-selects the files to read. Counts are
   printed, never content.
3. Strata: datasets in sorted name order; the first (imdb) gets 14 tasks, the other two 13 each (40 in all).
4. rng = random.Random(20261230), created once. For each dataset in sorted name order:
   rng.sample(sorted task ids of that dataset's 16K rows, k) with k from step 3 (without replacement).
5. Task order of the task set ps40 (run order): position 1 of every dataset (sorted name order), then position 2,
   ..., position 14 (only imdb has a 14th); "position" = order of the draw.
6. The list's sha256 is sha256(json.dumps(ids)) of the ordered list of step 5 (Python json defaults).

Usage (from experiments/rlm-repro/):
    env -u VIRTUAL_ENV .venv/bin/python -I -B tools/ps_prepare.py --out tools/ps_tasks.json \
        --shards <dir with the local shard copies> --scan <root> [--scan <root> ...]
Refuses to overwrite the output.
"""
import argparse, hashlib, json, mmap, os, random, re, sys, tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
LENGTH = 16384
DATASETS = ("imdb", "metaphors", "multinli")
SHARDS = {"imdb": "test-00011-of-00041.parquet", "metaphors": "test-00001-of-00041.parquet",
          "multinli": "test-00024-of-00041.parquet"}
SEED = 20261230
K = {"imdb": 14, "metaphors": 13, "multinli": 13}
SKIP = (".parquet", ".tar", ".gz", ".tgz", ".zip", ".xz", ".bz2", ".pdf", ".png", ".jpg", ".pt", ".bin",
        ".safetensors", ".so", ".pyc", ".whl", ".arrow", ".npy")
SKIP_DIRS = {".git", ".venv", "third_party", "__pycache__", "node_modules"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_rows(shard_dir):
    import pyarrow.parquet as pq
    inv = json.load(open(os.path.join(HERE, "oolong_inventory.json")))
    rows = {}
    for ds in DATASETS:
        path = os.path.join(shard_dir, SHARDS[ds])
        if not os.path.exists(path):
            raise SystemExit(f"FAIL: shard of {ds} missing")
        if sha256(path) != inv["shards"]["data/" + SHARDS[ds]]["lfs_sha256"]:
            raise SystemExit(f"FAIL: shard of {ds} sha256 differs from the inventory")
        t = pq.read_table(path, columns=["id", "dataset", "context_len", "context_window_id", "answer_type"]).to_pylist()
        rows[ds] = [r for r in t if r["dataset"] == ds and int(r["context_len"]) == LENGTH]
    return rows


def scan(roots, ids):
    """Content: `grep -rlF` (fixed strings, all ids at once) lists candidate files; each candidate is then read with
    the digit-boundary regex. Names: every file and folder name under the roots. Same skip rules for both."""
    import subprocess
    pat = re.compile(rb"(?<![0-9A-Fa-f])(?:" + b"|".join(str(i).encode() for i in sorted(ids)) + rb")(?![0-9A-Fa-f])")
    n_files = n_bytes = n_names = n_name_hits = 0
    for root in roots:
        for d, dirs, files in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
            for nm in dirs + files:
                n_names += 1
                n_name_hits += pat.search(nm.encode()) is not None
            for fn in files:
                p = os.path.join(d, fn)
                if not fn.lower().endswith(SKIP) and not os.path.islink(p) and os.path.isfile(p):
                    n_files += 1
                    n_bytes += os.path.getsize(p)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(str(i) for i in sorted(ids)) + "\n")
        idfile = f.name
    cmd = ["grep", "-rlF", "-a", "--no-messages", "-f", idfile] + [f"--exclude-dir={x}" for x in sorted(SKIP_DIRS)] + \
        [f"--exclude=*{x}" for x in SKIP] + [f"--exclude=*{x.upper()}" for x in SKIP] + list(roots)
    proc = subprocess.run(cmd, capture_output=True)
    os.unlink(idfile)
    if proc.returncode not in (0, 1):
        raise SystemExit("FAIL: grep failed")
    cand = [p for p in proc.stdout.decode().splitlines() if p and not os.path.islink(p)]
    n_hit_files = n_hits = 0
    for p in cand:
        if os.path.getsize(p):
            with open(p, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
                h = sum(1 for _ in pat.finditer(mm))
            n_hit_files += h > 0
            n_hits += h
    return {"files": n_files, "bytes": n_bytes, "candidate_files": len(cand), "files_with_hits": n_hit_files, "hits": n_hits,
            "names": n_names, "name_hits": n_name_hits}


def draw(rows):
    rng = random.Random(SEED)
    picks = {ds: rng.sample(sorted(r["id"] for r in rows[ds]), K[ds]) for ds in sorted(DATASETS)}
    order = [picks[ds][p] for p in range(max(K.values())) for ds in sorted(DATASETS) if p < len(picks[ds])]
    return picks, order


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--shards", required=True)
    ap.add_argument("--scan", action="append", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("FAIL: output exists; refusing to overwrite")
    rows = read_rows(a.shards)
    windows = Counter((ds, r["context_window_id"]) for ds in DATASETS for r in rows[ds])
    ids = [r["id"] for ds in DATASETS for r in rows[ds]]
    if len(windows) != 6 or set(windows.values()) != {25} or len(set(ids)) != 150:
        raise SystemExit("FAIL: expected 6 windows of 25 tasks (150 ids)")
    s = scan(a.scan, set(ids))
    print(f"scan: {s['files']} files, {s['bytes']} bytes; files with a hit {s['files_with_hits']}, hits {s['hits']}; "
          f"names {s['names']}, name hits {s['name_hits']}")
    if s["hits"] or s["name_hits"]:
        raise SystemExit("FAIL: some task id occurs in stored files; no draw")
    picks, order = draw(rows)
    win = {r["id"]: r["context_window_id"] for ds in DATASETS for r in rows[ds]}
    at = {r["id"]: r["answer_type"].split(".")[-1] for ds in DATASETS for r in rows[ds]}
    out = {"purpose": "PS task set ps40 (docs/ps.md)", "seed": SEED, "strata": K, "length": LENGTH,
           "shards": {ds: SHARDS[ds] for ds in DATASETS}, "candidates": {ds: len(rows[ds]) for ds in DATASETS},
           "windows": {f"{ds}/{w}": n for (ds, w), n in sorted(windows.items())}, "scan": s,
           "picks": picks, "ps40": order, "ps40_sha256": hashlib.sha256(json.dumps(order).encode()).hexdigest(),
           "per_window": dict(sorted(Counter(f"{ds}/{win[i]}" for ds in DATASETS for i in picks[ds]).items())),
           "answer_types": dict(sorted(Counter(at[i] for i in order).items()))}
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"ps40: {len(order)} tasks, sha256 {out['ps40_sha256']}; per dataset {[len(picks[d]) for d in sorted(DATASETS)]}; "
          f"per window {out['per_window']}; answer types {out['answer_types']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
