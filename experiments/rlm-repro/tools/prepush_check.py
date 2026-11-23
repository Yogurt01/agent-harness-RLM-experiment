"""Read-only pre-push check (docs/data-and-privacy.md, "Pre-push check"; CLAUDE.md rule 4). No network access.

Scans every version of every file added or changed in the commits a push would send, and their commit messages, for:
  1. dataset text, with the criteria of tools/scan_dataset_text.py against all given OOLONG shards: full context lines
     (>= 40 characters), instance texts (>= 20 characters, the part after "|| Instance:"), task-question prefixes (the
     first 80 characters of every question in the shards), "gold" / gold= fields that carry a value, CSV files with a
     "gold" column;
  2. absolute home-directory paths, the local user name, e-mail addresses, token patterns, and an exact match of the
     machine's Kaggle token (read into memory only; never printed, logged or written);
  3. files over 50 MB;
  4. forbidden file types and paths (PDF, parquet, arrow, archives, bundles, trajectories, results.jsonl, metrics.csv,
     digest.md, the replay kernel and spec, oolong_val_meta.json, the label-check spec, built kernel and output,
     the checker-strength spec and built kernel
     folder, credential files);
  5. the remote set-up: at most one remote, no credentials in its URL;
  6. commit messages: e-mail addresses, home paths, the local user name, tokens, attribution trailers.
Output: one line per finding with commit, path and type only, never a matched value. A token assignment whose value is
an obvious placeholder (e.g. "<your key>") is reported as NOTE and does not block.

Self-checks (any failure is an error, never "clean"): at least one shard found and loaded; at least one commit in the
range; every blob in the range read (count and bytes reported; 0 blobs is an error); a positive control, a git-ignored
file known to hold dataset text, must be flagged by the same dataset-text detector.

Exit codes: 0 = no blocking finding and all self-checks passed; 1 = at least one blocking finding; 2 = error.

Usage (from anywhere inside the repository):
  python -I -B experiments/rlm-repro/tools/prepush_check.py --shards '<folder with the local OOLONG shards>/*.parquet'
      [--range origin/main..main] [--control experiments/rlm-repro/outputs/v5/results.jsonl]
Default range: origin/main..main if refs/remotes/origin/main exists, otherwise every commit reachable from main (what
the first push sends).
"""
import argparse, collections, getpass, glob, json, os, re, subprocess, sys

MB = 1_000_000
W = 20  # window length for the dataset-text index
FORBIDDEN_PATHS = [
    (re.compile(r"(?i)\.pdf$"), "PDF"), (re.compile(r"(?i)\.parquet$"), "parquet"), (re.compile(r"(?i)\.arrow$"), "arrow"),
    (re.compile(r"(?i)\.(tar\.gz|tgz|tar|zip)$"), "archive"), (re.compile(r"(?i)\.bundle$"), "git bundle"),
    (re.compile(r"(^|/)trajectories/"), "trajectory"), (re.compile(r"(^|/)results\.jsonl$"), "results.jsonl"),
    (re.compile(r"(^|/)metrics\.csv$"), "metrics.csv"), (re.compile(r"(^|/)digest\.md$"), "digest.md"),
    (re.compile(r"(^|/)replay_spec\.json$"), "replay spec"), (re.compile(r"(^|/)kernel_replay/replay_vllm\.py$"), "replay kernel"),
    (re.compile(r"(^|/)oolong_val_meta\.json$"), "oolong_val_meta.json"),
    (re.compile(r"(^|/)labelcheck_spec\.json$"), "label-check spec"),
    (re.compile(r"(^|/)labelcheck_vllm\.py$"), "label-check kernel"),
    (re.compile(r"(^|/)outputs/labelcheck/"), "label-check output"),
    (re.compile(r"(^|/)csc_spec\.json$"), "checker-strength spec"),
    (re.compile(r"(^|/)csc_vllm\.py$"), "checker-strength kernel"),
    (re.compile(r"(^|/)(\.env(\..*)?|kaggle\.json|access_token|\.netrc)$"), "credential file"),
    (re.compile(r"(?i)\.(pem|key)$"), "key file"),
]
STRONG_TOKENS = {
    "Kaggle KGAT_ token": r"KGAT_[A-Za-z0-9]{16,}", "Hugging Face token": r"\bhf_[A-Za-z0-9]{30,}",
    "sk- API key": r"\bsk-[A-Za-z0-9_-]{20,}", "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "GitHub fine-grained token": r"github_pat_[A-Za-z0-9_]{20,}", "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "Google API key": r"AIza[0-9A-Za-z_-]{35}", "Slack token": r"xox[abprs]-[A-Za-z0-9-]{10,}",
    "Bearer token": r"Bearer\s+[A-Za-z0-9._~+/-]{20,}", "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "kaggle.json key": r"\"key\"\s*:\s*\"[0-9a-f]{32}\"",
}
ASSIGN_TOKENS = {
    "KAGGLE_KEY assignment": r"KAGGLE_KEY\s*=\s*(\S{8,})", "KAGGLE_API_TOKEN assignment": r"KAGGLE_API_TOKEN\s*=\s*(\S{8,})",
    "password assignment": r"(?i)password\s*[=:]\s*(\S{6,})", "API-key assignment": r"(?i)api[_-]?key\s*[=:]\s*[\"']?([A-Za-z0-9_\-]{16,})",
}
PLACEHOLDER = re.compile(r"(?i)your|xxx|<|>|\$|\{|example|here|\.\.\.|changeme|placeholder|dummy")
MAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
HOME = re.compile(r"/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+|[A-Za-z]:\\\\Users\\\\")
ATTRIBUTION = re.compile(r"(?im)^\s*co-authored-by:|generated with")
# split literal: this source must not itself contain "gold" + "=" followed by a value character
GOLD_VALUE = re.compile(r"\"gold\"\s*:\s*(\"[^\"]|[-0-9\[{])|gold" r"=[^\s`)\]},;:\"']")


class Fail(Exception):
    pass


def git(root, *args, text=True):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=text)
    if r.returncode != 0:
        raise Fail(f"git {args[0]} failed (exit {r.returncode})")
    return r.stdout


def load_shards(pattern):
    import pyarrow.parquet as pq
    paths = sorted(glob.glob(pattern))
    if not paths:
        raise Fail("no shard matches --shards")
    ctx, inst, qs = set(), set(), set()
    for p in paths:
        for r in pq.read_table(p, columns=["context_window_text", "question"]).to_pylist():
            for ln in (r["context_window_text"] or "").splitlines():
                if "|| Instance:" in ln:
                    if len(ln.strip()) >= 40:
                        ctx.add(ln.strip())
                    q = ln.split("|| Instance:", 1)[1].strip()
                    if len(q) >= 20:
                        inst.add(q)
            if r["question"] and r["question"].strip():
                qs.add(r["question"].strip()[:80])
    if not (ctx or inst or qs):
        raise Fail("the shards hold no context lines or questions")
    index, short = collections.defaultdict(list), []
    for kind, s in (("context line", ctx), ("instance text", inst), ("task question", qs)):
        for x in s:
            (index[x[:W]].append((kind, x)) if len(x) >= W else short.append((kind, x)))
    return paths, (len(ctx), len(inst), len(qs)), index, short


def dataset_hits(text, path, index, short):
    """Counts per kind; never the matched text."""
    hits = collections.Counter()
    for i in range(len(text) - W + 1):
        cands = index.get(text[i:i + W])
        if cands:
            for kind, x in cands:
                if text.startswith(x, i):
                    hits[kind] += 1
    for kind, x in short:
        if x in text:
            hits[kind] += 1
    if GOLD_VALUE.search(text):
        hits["gold field with a value"] += 1
    if path.lower().endswith(".csv"):
        head, _, rest = text.partition("\n")
        if "gold" in [c.strip().strip('"').lower() for c in head.split(",")] and rest.strip():
            hits["CSV gold column"] += 1
    return hits


def secret_hits(text, user, exact):
    """(blocking types, note types); never the matched value."""
    block, note = set(), set()
    if HOME.search(text):
        block.add("home path")
    if user and re.search(r"(?<![A-Za-z0-9])" + re.escape(user) + r"(?![A-Za-z0-9])", text):
        block.add("local user name")
    if MAIL.search(text):
        block.add("e-mail address")
    for name, rx in STRONG_TOKENS.items():
        if re.search(rx, text):
            block.add(name)
    for name, rx in ASSIGN_TOKENS.items():
        for m in re.finditer(rx, text):
            (note if PLACEHOLDER.search(m.group(1)) else block).add(name + (" (placeholder)" if PLACEHOLDER.search(m.group(1)) else ""))
    for name, value in exact.items():
        if value in text:
            block.add(name)
    return block, note


def read_exact_tokens():
    """The machine's Kaggle token(s), in memory only."""
    out = {}
    p = os.path.expanduser("~/.kaggle/access_token")
    if os.path.isfile(p):
        v = open(p).read().strip()
        if len(v) >= 16:
            out["exact Kaggle token"] = v
    p = os.path.expanduser("~/.kaggle/kaggle.json")
    if os.path.isfile(p):
        try:
            v = str(json.load(open(p)).get("key") or "").strip()
            if len(v) >= 16:
                out["exact Kaggle legacy key"] = v
        except (ValueError, OSError):
            pass
    return out


def main():
    ap = argparse.ArgumentParser(description="Read-only pre-push check; prints commit, path and type only.")
    ap.add_argument("--shards", required=True, help="glob of the local OOLONG shards (parquet)")
    ap.add_argument("--range", default=None, help="commit range (default: origin/main..main, or main on the first push)")
    ap.add_argument("--control", default="experiments/rlm-repro/outputs/v5/results.jsonl",
                    help="git-ignored file known to hold dataset text, relative to the repository root")
    ap.add_argument("--max-mb", type=float, default=50.0, help=argparse.SUPPRESS)
    a = ap.parse_args()
    findings, notes = [], []
    try:
        root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
        if not root:
            raise Fail("not inside a git repository")
        shard_paths, sizes, index, short = load_shards(a.shards)
        print(f"shards: {len(shard_paths)} files; {sizes[0]} context lines, {sizes[1]} instance texts, {sizes[2]} task-question prefixes")
        # positive control: must be git-ignored, exist, and be flagged
        ctl = os.path.join(root, a.control)
        if not os.path.isfile(ctl):
            raise Fail("positive control file not found")
        if subprocess.run(["git", "-C", root, "check-ignore", "-q", a.control]).returncode != 0:
            raise Fail("positive control file is not git-ignored")
        ch = dataset_hits(open(ctl, encoding="utf-8", errors="ignore").read(), a.control, index, short)
        if not ch:
            raise Fail("positive control not flagged: the dataset-text detector found nothing in a file known to hold dataset text")
        print(f"positive control: {a.control}: flagged ({sum(ch.values())} dataset-text matches over {len(ch)} kinds)")
        # range
        rng = a.range
        if rng is None:
            has_up = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "-q", "refs/remotes/origin/main"],
                                    capture_output=True).returncode == 0
            rng = "origin/main..main" if has_up else "main"
        commits = [c for c in git(root, "rev-list", "--reverse", rng).split() if c]
        if not commits:
            raise Fail(f"no commits in range {rng}: nothing to check")
        print(f"range: {rng}; {len(commits)} commits")
        # remote set-up
        remotes = [r for r in git(root, "remote").split() if r]
        if len(remotes) > 1:
            findings.append(("-", "(remotes)", f"{len(remotes)} remotes configured (at most one allowed)"))
        for r in remotes:
            url = git(root, "remote", "get-url", r).strip()
            if re.match(r"^[a-z+]+://[^/@]*:[^/@]*@", url) or re.match(r"^https?://[^/@]+@", url):
                findings.append(("-", f"(remote {r})", "credentials in the remote URL"))
            if "github.com" not in url:
                findings.append(("-", f"(remote {r})", "remote is not a GitHub URL"))
        user = getpass.getuser()
        user = user if len(user) >= 3 else None
        exact = read_exact_tokens()
        print(f"exact token check: {'on (' + str(len(exact)) + ' token store(s) read into memory)' if exact else 'skipped (no Kaggle token store found)'}")
        # changed blobs per commit
        todo = collections.OrderedDict()  # blob -> list of (commit, path)
        n_entries = 0
        for c in commits:
            out = git(root, "diff-tree", "--root", "-r", "-m", "--no-renames", "--no-commit-id", "-z", c)
            parts = out.split("\0")
            i = 0
            while i < len(parts) - 1:
                meta, path = parts[i], parts[i + 1]
                i += 2
                if not meta.startswith(":"):
                    continue
                f = meta[1:].split()
                new, status = f[3], f[4]
                n_entries += 1
                if status == "D":
                    continue
                for rx, kind in FORBIDDEN_PATHS:
                    if rx.search(path):
                        findings.append((c, path, f"forbidden file type or path: {kind}"))
                if f[1] in ("160000", "120000"):
                    continue  # submodule link or symlink: no file content
                todo.setdefault(new, []).append((c, path))
            msg = git(root, "log", "-1", "--format=%B", c)
            block, note = secret_hits(msg, user, exact)
            if ATTRIBUTION.search(msg):
                block.add("attribution trailer")
            for t in sorted(block):
                findings.append((c, "(commit message)", t))
            for t in sorted(note):
                notes.append((c, "(commit message)", t))
        # read every blob once
        proc = subprocess.Popen(["git", "-C", root, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        n_blobs = n_bytes = 0
        for sha, where in todo.items():
            proc.stdin.write((sha + "\n").encode()); proc.stdin.flush()
            hdr = proc.stdout.readline().split()
            if len(hdr) != 3 or hdr[0].decode() != sha or hdr[1] != b"blob":
                raise Fail("unexpected object while reading blobs")
            size = int(hdr[2]); data = proc.stdout.read(size); proc.stdout.read(1)
            if len(data) != size:
                raise Fail("short read while reading blobs")
            n_blobs += 1; n_bytes += size
            c, path = where[0]
            if size > a.max_mb * MB:
                findings.append((c, path, f"file over {a.max_mb:g} MB"))
            text = data.decode("utf-8", errors="ignore")
            dh = dataset_hits(text, path, index, short)
            for kind in sorted(dh):
                findings.append((c, path, f"dataset text: {kind}"))
            block, note = secret_hits(text, user, exact)
            for t in sorted(block):
                findings.append((c, path, t))
            for t in sorted(note):
                notes.append((c, path, t))
        proc.stdin.close(); proc.wait()
        exact.clear()
        print(f"read: {n_blobs} blobs, {n_bytes} bytes, from {n_entries} changed entries")
        if n_blobs == 0 or n_bytes == 0 or n_blobs != len(todo):
            raise Fail("no blob content was read: nothing was checked")
    except Fail as e:
        print(f"ERROR: {e}")
        print("RESULT: ERROR (not checked; do not push)")
        return 2
    for c, p, t in notes:
        print(f"NOTE\t{c[:7]}\t{p}\t{t}")
    for c, p, t in findings:
        print(f"HIT\t{c[:7]}\t{p}\t{t}")
    print(f"findings: {len(findings)} blocking, {len(notes)} notes")
    if findings:
        print("RESULT: BLOCK (do not push)")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
