"""Offline check of the SO reply grammar (docs/structured-output-design.md, "Length bound and format check"): the exact
SO_REGEX of tools/so_build.py compiled by xgrammar 0.1.18 (the version in the kernels' vLLM environment, used by vLLM
0.8.5.post1 V0 for guided_regex) with the Qwen3-4B-Instruct-2507 tokenizer, set up as vLLM does
(vllm/model_executor/guided_decoding/xgrammar_decoding.py: TokenizerInfo.from_huggingface with the model's vocab size,
then from_vocab_and_metadata; GrammarCompiler with its cache). Then constrained random walks (no model): at every step
a token is drawn from the tokens the grammar allows, until the grammar ends with the stop token. Policies: "random"
(uniform over allowed tokens) and "long" (one-character tokens that do not close a string, an array or the object
whenever the grammar allows one, which drives every string and the item list towards their maxima).
Checks per walk: the decoded text matches SO_REGEX, json.loads succeeds, so_parse gives a record, the number of tokens
(stop token included) is at most so_max_chars() + 1 and below SUB_MAX_TOKENS. Writes counts and timings only.
Needs a separate environment (not the repository .venv): xgrammar==0.1.18, transformers==4.51.3, torch (CPU).
Usage (from experiments/rlm-repro/):
  <venv>/bin/python -I -B tools/so_grammar_check.py --tokenizer <dir with tokenizer.json, tokenizer_config.json> \\
      --walks 200 --out outputs/so_grammar_check.json
"""
import argparse, importlib.metadata as md, json, os, random, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import so_build as sb  # noqa: E402

VOCAB_SIZE = 151936  # Qwen3-4B-Instruct-2507 config.json vocab_size (the model's, as vLLM passes it)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--walks", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20261221)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        print("FAIL: --out exists", file=sys.stderr)
        return 2
    import torch
    import xgrammar as xgr
    from transformers import AutoTokenizer
    vers = {k: md.version(k) for k in ("xgrammar", "transformers", "torch")}
    if vers["xgrammar"] != "0.1.18":
        print(f"FAIL: xgrammar {vers['xgrammar']} (0.1.18 expected)", file=sys.stderr)
        return 5
    tk = AutoTokenizer.from_pretrained(a.tokenizer)
    ti = xgr.TokenizerInfo.from_huggingface(tk, vocab_size=VOCAB_SIZE)
    meta = json.loads(ti.dump_metadata())
    enc = [""] * ti.vocab_size
    for t, i in tk.get_vocab().items():
        if i < ti.vocab_size:
            enc[i] = t
    ti = xgr.TokenizerInfo.from_vocab_and_metadata(encoded_vocab=enc, metadata=json.dumps(meta))
    comp = xgr.GrammarCompiler(ti, max_threads=8, cache_enabled=True)
    t = time.time()
    ctx = comp.compile_regex(sb.SO_REGEX)
    compile_s = time.time() - t
    t = time.time()
    comp.compile_regex(sb.SO_REGEX)
    cached_s = time.time() - t
    V = ti.vocab_size
    strs = tk.convert_ids_to_tokens(list(range(len(tk))))
    strs = [tk.convert_tokens_to_string([x]) if x is not None else "" for x in strs]
    L = torch.tensor([len(x) for x in strs] + [0] * (V - len(strs)))
    closing = torch.tensor([x[:1] in ('"', "]", "}") for x in strs] + [False] * (V - len(strs)))
    stop = torch.zeros(V, dtype=torch.bool)
    stop[ti.stop_token_ids] = True
    beyond = torch.zeros(V, dtype=torch.bool)
    beyond[len(strs):] = True
    bm = xgr.allocate_token_bitmask(1, V)
    ar = torch.arange(32, dtype=torch.int64)
    g = torch.Generator().manual_seed(a.seed)
    rx = re.compile(sb.SO_REGEX)
    bound = sb.so_max_chars() + 1
    res = {k: 0 for k in ("walks", "valid", "regex_mismatch", "json_error", "parse_none", "over_bound", "at_or_over_max_tokens",
                          "runaway", "allowed_beyond_tokenizer", "non_ascii_allowed")}
    per = {"random": [], "long": []}
    fill_s, steps = 0.0, 0
    for k in range(a.walks):
        pol = "long" if k % 2 else "random"
        m = xgr.GrammarMatcher(ctx)
        ids = []
        while not m.is_terminated():
            t = time.perf_counter()
            m.fill_next_token_bitmask(bm, 0)
            fill_s += time.perf_counter() - t
            steps += 1
            w = bm[0].to(torch.int64) & 0xFFFFFFFF
            al = (((w.unsqueeze(1) >> ar) & 1).flatten()[:V]).bool()
            res["allowed_beyond_tokenizer"] += bool((al & beyond).any())
            c = al
            if pol == "long":
                c = al & (L == 1) & ~closing & ~stop
                if not c.any():
                    c = al & ~stop
                if not c.any():
                    c = al
            idx = torch.nonzero(c).flatten()
            tok = int(idx[torch.randint(len(idx), (1,), generator=g)])
            if not m.accept_token(tok):
                break
            ids.append(tok)
            if len(ids) > 2 * sb.SUB_MAX_TOKENS:
                res["runaway"] += 1
                break
        res["walks"] += 1
        text = "".join(strs[i] for i in ids if i not in ti.stop_token_ids)
        res["non_ascii_allowed"] += any(ord(ch) > 126 for ch in text)
        n = len(ids)
        per[pol].append(n)
        res["over_bound"] += n > bound
        res["at_or_over_max_tokens"] += n >= sb.SUB_MAX_TOKENS
        if not rx.fullmatch(text):
            res["regex_mismatch"] += 1
            continue
        try:
            json.loads(text)
        except ValueError:
            res["json_error"] += 1
            continue
        if sb.so_parse_local(text) is None:
            res["parse_none"] += 1
            continue
        res["valid"] += 1
    out = {"versions": vers, "regex_sha256": sb.sha(sb.SO_REGEX), "texts_sha256": sb.texts_sha(),
           "stop_token_ids": list(ti.stop_token_ids), "vocab_size": V, "compile_s": round(compile_s, 3),
           "compile_cached_s": round(cached_s, 4), "bound_tokens_incl_stop": bound, "sub_max_tokens": sb.SUB_MAX_TOKENS,
           "counts": res, "tokens_per_walk": {p: {"n": len(v), "min": min(v) if v else None, "max": max(v) if v else None,
                                                   "mean": round(sum(v) / len(v), 1) if v else None} for p, v in per.items()},
           "bitmask_fill_ms_per_token": round(1000 * fill_s / max(steps, 1), 3),
           "ok": res["valid"] == res["walks"] and res["over_bound"] == 0 and res["at_or_over_max_tokens"] == 0
           and res["allowed_beyond_tokenizer"] == 0 and res["non_ascii_allowed"] == 0}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("ok", "compile_s", "compile_cached_s", "counts", "tokens_per_walk",
                                          "bitmask_fill_ms_per_token")}))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
