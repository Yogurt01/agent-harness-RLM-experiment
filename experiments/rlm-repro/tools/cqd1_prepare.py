"""Fix the task list of "CodeQA: d1 baseline" (docs/codeqa-d1.md): the LongBench-v2 tasks of domain "Code Repository
Understanding" whose context has <= 262,144 Qwen3 tokens (no truncation), with their token and character counts and the
sha256 of every context and root prompt. Writes tools/cqd1_tasks.json (ids, counts, sha256, difficulty and length class;
no dataset text, no gold). Prints counts only.
Usage (from experiments/rlm-repro/):
  env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cqd1_prepare.py <LongBench-v2 data.json> <Qwen3 tokenizer.json> [--write]
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENIZER_SHA = "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"  # Qwen3-4B-Instruct-2507 at cdbee75
LIMIT = 262144


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


def main():
    sys.path.insert(0, HERE)
    import cqd1_build as cb
    from tokenizers import Tokenizer
    data_path, tok_path = sys.argv[1], sys.argv[2]
    h = hashlib.sha256()
    with open(data_path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != cb.LB_SHA or sha(open(tok_path, "rb").read()) != TOKENIZER_SHA:
        print("FAIL: data.json or tokenizer sha256 differs")
        return 4
    tok = Tokenizer.from_file(tok_path)
    rp = cb.root_fn()
    code = [x for x in json.load(open(data_path)) if x["domain"] == "Code Repository Understanding"]
    out = []
    for x in code:
        n = len(tok.encode(x["context"]).ids)
        if n <= LIMIT:
            out.append({"id": x["_id"], "tokens": n, "chars": len(x["context"]), "context_sha256": sha(x["context"]),
                        "root_prompt_sha256": sha(rp(x)), "root_prompt_chars": len(rp(x)),
                        "difficulty": x["difficulty"], "length": x["length"]})
    doc = {"source": {"repo": cb.LB_REPO, "revision": cb.LB_REVISION, "file": cb.LB_FILE, "sha256": cb.LB_SHA},
           "tokenizer_sha256": TOKENIZER_SHA, "rule": f"domain 'Code Repository Understanding', context <= {LIMIT} tokens",
           "root_fn_sha256": sha(cb.ROOT_FN_SRC), "tasks": out}
    toks = sorted(x["tokens"] for x in out)
    print(f"code tasks {len(code)}; kept {len(out)} (<= {LIMIT} tokens); tokens min {toks[0]} max {toks[-1]} sum {sum(toks)}; "
          f"chars sum {sum(x['chars'] for x in out)}; difficulty "
          f"{ {d: sum(x['difficulty'] == d for x in out) for d in ('easy', 'hard')} }; length "
          f"{ {d: sum(x['length'] == d for x in out) for d in ('short', 'medium', 'long')} }")
    if "--write" in sys.argv:
        with open(os.path.join(HERE, "cqd1_tasks.json"), "w") as f:
            json.dump(doc, f, indent=1)
            f.write("\n")
        print("written tools/cqd1_tasks.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
