"""CodeQA length check (2026-12-11; docs/benchmark-feasibility.md): Qwen3 token counts of the 50 LongBench-v2 tasks of
domain "Code Repository Understanding" (counts only; no text printed).
Usage: env -u VIRTUAL_ENV .venv/bin/python -I tools/codeqa_tokens.py <LongBench-v2 data.json> <Qwen3 tokenizer.json>
"""
import json, sys, statistics, collections
from tokenizers import Tokenizer
data = json.load(open(sys.argv[1]))
tok = Tokenizer.from_file(sys.argv[2])
print("tasks in file", len(data), "domains", dict(collections.Counter(x["domain"] for x in data)))
code = [x for x in data if x["domain"] == "Code Repository Understanding"]
print("code tasks", len(code), "difficulty", dict(collections.Counter(x["difficulty"] for x in code)),
      "length class", dict(collections.Counter(x["length"] for x in code)), "sub_domain", dict(collections.Counter(x["sub_domain"] for x in code)))
n = []
for x in code:
    n.append((len(tok.encode(x["context"]).ids), len(x["context"])))
toks = sorted(t for t, _ in n)
for lim in (32768, 65536, 131072, 262144, 524288, 1048576):
    print(f"<= {lim}: {sum(t <= lim for t in toks)}")
print("> 1048576:", sum(t > 1048576 for t in toks))
print("tokens min / median / mean / max:", toks[0], statistics.median(toks), round(statistics.mean(toks)), toks[-1])
print("chars per token (median of tasks):", round(statistics.median(c / t for t, c in n), 3))
print("deciles of tokens:", [toks[int(len(toks) * q / 10) - 1 if q else 0] for q in range(0, 11)])
print("total tokens (all 50):", sum(toks), "| capped at 131072:", sum(min(t, 131072) for t in toks), "| capped at 262144:", sum(min(t, 262144) for t in toks))
for lim in (131072, 262144, 524288):
    sub = [t for t in toks if t <= lim]
    print(f"subset <= {lim}: tasks {len(sub)}, total tokens {sum(sub)}, mean {round(statistics.mean(sub))}")
