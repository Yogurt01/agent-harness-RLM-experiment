"""Tests of tools/prepush_check.py on throw-away git repositories in a temporary folder (no network, no real data).

Every input is synthetic: a one-row parquet shard with invented context lines, invented files and commit messages.
Strings that the check itself would flag in this source file (e-mail addresses, token shapes, home paths, a gold
field with a value, attribution trailers) are assembled at run time, so this file passes the check. The real Kaggle
token is never read: HOME points to the temporary folder.

Usage (from experiments/rlm-repro/): .venv/bin/python -I -B tools/test_prepush_check.py
"""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "prepush_check.py")
FAILS = []

# synthetic shard content (invented; not from any dataset)
CTX = "Date: Jan 01, 1999 || User: 4242 || Instance: synthetic instance alpha bravo charlie delta"
INST = "synthetic instance alpha bravo charlie delta"
QUESTION = "Synthetic task question: how many invented items are labelled foxtrot in this made-up window?"
USER = "tstuserq"
AT = "@"
MAIL = "someone" + AT + "example.org"
HOMEP = "/ho" + "me/" + "someone/project"
GHTOK = "gh" + "p_" + "A1b2C3d4" * 5
FAKE_KAGGLE = "fakekaggletoken" + "9" * 20
GOLD = '{"go' + 'ld": "label"}'
PLACEHOLDER = "KAGGLE" + "_KEY=<your-key-here>"
TRAILER = "Co-" + "Authored-By: someone"


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


def make_shard(path, with_question=True):
    import pyarrow as pa, pyarrow.parquet as pq
    pq.write_table(pa.table({"context_window_text": [CTX + "\n" + CTX.replace("4242", "4343")],
                             "question": [QUESTION if with_question else ""]}), path)


class Repo:
    def __init__(self, base, name):
        self.root = os.path.join(base, name)
        os.makedirs(self.root)
        self.git("init", "-q", "-b", "main")
        self.write(".gitignore", "ctl.jsonl\n")
        self.write("ctl.jsonl", '{"row": "' + CTX + '"}\n')  # positive control, git-ignored
        self.write("README.txt", "harmless text\n")
        self.commit("initial")

    def git(self, *a):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.run(["git", "-C", self.root, "-c", "user.name=t", "-c", "user.email=t" + AT + "t.invalid", *a],
                              capture_output=True, text=True, env=env, check=True).stdout

    def write(self, rel, text, mode="w"):
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as f:
            f.write(text)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)


OUTPUTS = []


def run(repo, shards, *extra, home=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(HOME=home or os.path.dirname(repo.root), USER=USER, LOGNAME=USER,
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
    r = subprocess.run([sys.executable, "-I", "-B", SCRIPT, "--shards", shards, "--control", "ctl.jsonl", *extra],
                       capture_output=True, text=True, cwd=repo.root, env=env)
    OUTPUTS.append(r.stdout + r.stderr)
    return r.returncode, r.stdout + r.stderr


def leaks(out):
    return any(v in out for v in (CTX, INST, QUESTION, MAIL, HOMEP, GHTOK, FAKE_KAGGLE, "<your-key-here>"))


def main():
    with tempfile.TemporaryDirectory() as base:
        shards = os.path.join(base, "shards")
        os.makedirs(shards)
        make_shard(os.path.join(shards, "synthetic-00000.parquet"))
        sg = os.path.join(shards, "*.parquet")

        r = Repo(base, "clean")
        r.write("docs/setup.md", "Set " + PLACEHOLDER + " in the environment.\n")
        r.commit("add docs")
        code, out = run(r, sg)
        check("T1 clean history: exit 0, PASS, blob and byte counters, positive control flagged",
              code == 0 and "RESULT: PASS" in out and "read: 3 blobs" in out and "positive control: ctl.jsonl: flagged" in out)
        check("T2 placeholder token assignment is a NOTE, not a HIT", "NOTE\t" in out and "placeholder" in out and "HIT\t" not in out)
        check("T3 first-push default range is every commit of main", "range: main; 2 commits" in out)

        r = Repo(base, "data")
        r.write("notes/a.md", "text before\n" + CTX + "\nand " + QUESTION + "\n")
        r.write("notes/b.json", GOLD + "\n")
        r.commit("add notes")
        code, out = run(r, sg)
        check("T4 dataset text (context line, instance text, task question) and a gold value block the push",
              code == 1 and "dataset text: context line" in out and "dataset text: instance text" in out
              and "dataset text: task question" in out and "dataset text: gold field with a value" in out and "RESULT: BLOCK" in out)

        r = Repo(base, "secrets")
        r.write("a.txt", "contact " + MAIL + "\npath " + HOMEP + "\nuser " + USER + "\ntoken " + GHTOK + "\n")
        r.commit("add secrets")
        r.write("b.txt", "value " + FAKE_KAGGLE + "\n")
        r.commit("more\n\n" + TRAILER)
        home = os.path.join(base, "home")
        os.makedirs(os.path.join(home, ".kaggle"))
        with open(os.path.join(home, ".kaggle", "access_token"), "w") as f:
            f.write(FAKE_KAGGLE)
        code, out = run(r, sg, home=home)
        check("T5 e-mail, home path, local user name, GitHub token, exact Kaggle token, attribution trailer block the push",
              code == 1 and all(k in out for k in ("e-mail address", "home path", "local user name", "GitHub token",
                                                   "exact Kaggle token", "attribution trailer")))
        check("T6 no matched value is printed (dataset text, e-mail, path, tokens)", not leaks(out))

        r = Repo(base, "paths")
        r.write("papers/x.pdf", "not really a pdf\n")
        r.write("out/trajectories/t.json", "{}\n")
        r.write("big.txt", "y" * 5000)
        r.commit("add files")
        code, out = run(r, sg, "--max-mb", "0.001")
        check("T7 forbidden paths and a file over the size limit block the push",
              code == 1 and "forbidden file type or path: PDF" in out and "forbidden file type or path: trajectory" in out
              and "file over 0.001 MB" in out)

        r = Repo(base, "remotes")
        r.git("remote", "add", "a", "https://github.com/x/y.git")
        r.git("remote", "add", "b", "https://user:secret" + AT + "example.org/x/y.git")
        code, out = run(r, sg)
        check("T8 a second remote, credentials in a URL and a non-GitHub remote block the push",
              code == 1 and "2 remotes configured" in out and "credentials in the remote URL" in out
              and "remote is not a GitHub URL" in out and "secret" not in out)

        r = Repo(base, "errors")
        code, out = run(r, os.path.join(base, "nothing", "*.parquet"))
        check("T9 no shard found: exit 2, ERROR", code == 2 and "no shard matches" in out and "RESULT: ERROR" in out)
        code, out = run(r, sg, "--range", "HEAD..HEAD")
        check("T10 empty range: exit 2, not PASS", code == 2 and "no commits in range" in out and "PASS" not in out)
        r.write("ctl.jsonl", '{"row": "nothing from the shard"}\n')
        code, out = run(r, sg)
        check("T11 positive control not flagged: exit 2", code == 2 and "positive control not flagged" in out)
        r.write("ctl.jsonl", '{"row": "' + CTX + '"}\n')
        r.write(".gitignore", "other.txt\n")  # working tree only: the control is now untracked but not ignored
        code, out = run(r, sg)
        check("T12 positive control that is not git-ignored: exit 2", code == 2 and "not git-ignored" in out)
        r.write(".gitignore", "ctl.jsonl\n")
        r.git("rm", "-q", "README.txt")
        r.commit("delete only")
        code, out = run(r, sg, "--range", "HEAD~1..HEAD")
        check("T13 range whose commits change no file content (0 blobs read): exit 2, not PASS",
              code == 2 and "no blob content was read" in out and "PASS" not in out)

        r = Repo(base, "labelcheck")  # label-check pilot files (synthetic content), staged and committed by mistake
        r.write("experiments/rlm-repro/kernel_labelcheck/labelcheck_spec.json", "{}\n")
        r.write("experiments/rlm-repro/kernel_labelcheck/labelcheck_vllm.py", "x = 1\n")
        r.write("experiments/rlm-repro/outputs/labelcheck/labelcheck/replies.jsonl", "{}\n")
        r.commit("add label-check files")
        code, out = run(r, sg)
        check("T15 label-check spec, built kernel and output folder block the push",
              code == 1 and "forbidden file type or path: label-check spec" in out
              and "forbidden file type or path: label-check kernel" in out
              and "forbidden file type or path: label-check output" in out)

        r = Repo(base, "csc")  # checker strength and confidence files (synthetic content), committed by mistake
        r.write("experiments/rlm-repro/kernel_labelcheck/csc_spec.json", "{}\n")
        r.write("experiments/rlm-repro/kernel_labelcheck/csc_vllm.py", "x = 1\n")
        r.write("experiments/rlm-repro/outputs/labelcheck/csc/labelcheck/k_scores.jsonl", "{}\n")
        r.commit("add checker-strength files")
        code, out = run(r, sg)
        check("T16 checker-strength spec, built kernel and output folder block the push",
              code == 1 and "forbidden file type or path: checker-strength spec" in out
              and "forbidden file type or path: checker-strength kernel" in out
              and "forbidden file type or path: label-check output" in out)
    check("T14 no run printed a matched value", len(OUTPUTS) == 12 and not any(leaks(o) for o in OUTPUTS))
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
