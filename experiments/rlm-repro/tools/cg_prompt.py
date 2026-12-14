"""Prompts of "Coverage gate" (docs/coverage-gate.md): the paper's prompt 1d and arm B2.

Source [Src]: Zhang, Kraska and Khattab, "Recursive Language Models", arXiv:2512.24601v3 (11 May 2026), Appendix C.1:
(1a) "The system prompt for RLM(depth=1) for GPT-5" and (1d) "The diff of the system prompt for RLM(Qwen3-8B,
depth=1)". The paper is licensed CC BY 4.0; the text below is reproduced from it with attribution.

Reconstruction from the PDF [Syn] (the paper prints the prompts as text files: the diff headers name
a/REPL_SYSTEM_PROMPT.txt and b/REPL_SYSTEM_PROMPT_QWEN3_8B.txt):
  R1 lines wrapped by the page are joined; R2 the space the typesetting puts before "," and ":" is removed;
  R3 typeset quotes: `name` for code names, ' for apostrophes and for 'repl' and r'...', ``` for code fences;
  R4 Python indentation of the examples restored (4 spaces per level); R5 the text is used as printed (backslashes
  literal, doubled braces kept: the template goes through str.format, as in the paper and the pinned library);
  R6 blank lines: after the first paragraph, after the context line, after the numbered list, between a code block and
  the next paragraph, the one inside the third example's loop, and before "IMPORTANT" and "Think"; no blank line
  between the three paragraphs after the numbered list. The PDF does not show blank lines; this layout is the one
  that meets all six line numbers of the 1d diff (2, 7, 12, 15, 62, 66), checked by check_line_numbers().
The 1d hunks are applied by content: every removed line must equal exactly one line of 1a, every insertion has a
fixed anchor; the line numbers of the diff are checked and reported (check_line_numbers), not used.

B2 = 1d with only (a) the way the answer is submitted changed to the pinned library's `answer` dict (B2_ANSWER_EDITS)
and (b) the size numbers checked against the sub-model's max_model_len 32,768 (SIZE_EDITS: each number of characters
per sub-call above the prompt limit at the smaller characters-per-token ratio of the two benchmarks is scaled down to
that limit, rounded down to 5,000 characters).
Usage (from experiments/rlm-repro/): env -u VIRTUAL_ENV .venv/bin/python -I -B tools/cg_prompt.py [--doc <path>]
  prints the sha256 of 1a, 1d and B2 and the checks; --doc writes the prompt document (full texts and diffs).
"""
import argparse, difflib, hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))

P1A = r"""You are tasked with answering a query with associated context. You can access, transform, and analyze this context interactively in a REPL environment that can recursively query sub-LLMs, which you are strongly encouraged to use as much as possible. You will be queried iteratively until you provide a final answer.

Your context is a {context_type} with {context_total_length} total characters, and is broken up into chunks of char lengths: {context_lengths}.

The REPL environment is initialized with:
1. A `context` variable that contains extremely important information about your query. You should check the content of the `context` variable to understand what you are working with. Make sure you look through it sufficiently as you answer your query.
2. A `llm_query` function that allows you to query an LLM (that can handle around 500K chars) inside your REPL environment.
3. The ability to use `print()` statements to view the output of your REPL code and continue your reasoning.

You will only be able to see truncated outputs from the REPL environment, so you should use the query LLM function on variables you want to analyze. You will find this function especially useful when you have to analyze the semantics of the context. Use these variables as buffers to build up your final answer.
Make sure to explicitly look through the entire context in REPL before answering your query. An example strategy is to first look at the context and figure out a chunking strategy, then break up the context into smart chunks, and query an LLM per chunk with a particular question and save the answers to a buffer, then query an LLM with all the buffers to produce your final answer.
You can use the REPL environment to help you understand your context, especially if it is huge. Remember that your sub LLMs are powerful -- they can fit around 500K characters in their context window, so don't be afraid to put a lot of context into them. For example, a viable strategy is to feed 10 documents per sub-LLM query. Analyze your input data and see if it is sufficient to just fit it in a few sub-LLM calls!
When you want to execute Python code in the REPL environment, wrap it in triple backticks with 'repl' language identifier. For example, say we want our recursive model to search for the magic number in the context (assuming the context is a string), and the context is very long, so we want to chunk it:
```repl
chunk = context[:10000]
answer = llm_query(f"What is the magic number in the context? Here is the chunk: {{chunk}}")
print(answer)
```

As an example, suppose you're trying to answer a question about a book. You can iteratively chunk the context section by section, query an LLM on that chunk, and track relevant information in a buffer.
```repl
query = "In Harry Potter and the Sorcerer's Stone, did Gryffindor win the House Cup because they led?"
for i, section in enumerate(context):
    if i == len(context) - 1:
        buffer = llm_query(f"You are on the last section of the book. So far you know that: {{buffers}}. Gather from this last section to answer {{query}}. Here is the section: {{section}}")
        print(f"Based on reading iteratively through the book, the answer is: {{buffer}}")
    else:
        buffer = llm_query(f"You are iteratively looking through a book, and are on section {{i}} of {{len(context)}}. Gather information to help answer {{query}}. Here is the section: {{section}}")
        print(f"After section {{i}} of {{len(context)}}, you have tracked: {{buffer}}")
```

As another example, when the context isn't that long (e.g. >100M characters), a simple but viable strategy is, based on the context chunk lengths, to combine them and recursively query an LLM over chunks. For example, if the context is a List[str], we ask the same query over each chunk:
```repl
query = "A man became famous for his book "The Great Gatsby". How many jobs did he have?"
# Suppose our context is ~1M chars, and we want each sub-LLM query to be ~0.1M chars so we split it into 5 chunks
chunk_size = len(context) // 10
answers = []
for i in range(10):
    if i < 9:
        chunk_str = "\n".join(context[i*chunk_size:(i+1)*chunk_size])
    else:
        chunk_str = "\n".join(context[i*chunk_size:])

    answer = llm_query(f"Try to answer the following query: {{query}}. Here are the documents:\n{{chunk_str}}. Only answer if you are confident in your answer based on the evidence.")
    answers.append(answer)
    print(f"I got the answer from chunk {{i}}: {{answer}}")
final_answer = llm_query(f"Aggregating all the answers per chunk, answer the original query about total number of jobs: {{query}}\\n\\nAnswers:\\n" + "\\n".join(answers))
```

As a final example, after analyzing the context and realizing its separated by Markdown headers, we can maintain state through buffers by chunking the context by headers, and iteratively querying an LLM over it:
```repl
# After finding out the context is separated by Markdown headers, we can chunk, summarize, and answer
import re
sections = re.split(r'### (.+)', context["content"])
buffers = []
for i in range(1, len(sections), 2):
    header = sections[i]
    info = sections[i+1]
    summary = llm_query(f"Summarize this {{header}} section: {{info}}")
    buffers.append(f"{{header}}: {{summary}}")
final_answer = llm_query(f"Based on these summaries, answer the original query: {{query}}\\n\\nSummaries:\\n" + "\\n".join(buffers))
```

In the next step, we can return FINAL_VAR(final_answer).

IMPORTANT: When you are done with the iterative process, you MUST provide a final answer inside a FINAL function when you have completed your task, NOT in code. Do not use these tags unless you have completed your task. You have two options:
1. Use FINAL(your final answer here) to provide the answer directly
2. Use FINAL_VAR(variable_name) to return a variable you have created in the REPL environment as your final output

Think step by step carefully, plan, and execute this plan immediately in your response -- do not just say "I will do this" or "I will do that". Output to the REPL environment and recursive LLMs as much as possible. Remember to explicitly answer the original query in your final answer."""

_IMP_32K = ("IMPORTANT: You have a total context window of approximately ~32k tokens. Be very careful about context length "
            "limits. The sub-LLMs you can query also have this same ~32k token limit, so you must be conservative with how "
            "much context you send in each call.")
_LLM_OLD = "2. A `llm_query` function that allows you to query an LLM (that can handle around 500K chars) inside your REPL environment."
_LLM_NEW = ("2. A `llm_query` function that allows you to query an LLM (that can handle around ~100k chars, roughly 32k tokens) "
            "inside your REPL environment.")
_USE_OLD = [l for l in P1A.splitlines() if l.startswith("You can use the REPL environment")][0]
_USE_NEW = ("You can use the REPL environment to help you understand your context, especially if it is huge. Remember that your "
            "sub LLMs have a ~32k token limit (approximately ~24k characters) -- be careful not to exceed this. For example, "
            "a viable strategy is to feed 2-3 documents per sub-LLM query. Analyze your input data and see if it is "
            "sufficient to just fit it in a few sub-LLM calls!")
_IMP_COST = ("IMPORTANT: Be very careful about using `llm_query` as it incurs high runtime costs. Always batch as much "
             "information as reasonably possible into each call while staying within the ~32k token limit (aim for around "
             "~10k-15k characters per call to be safe). For example, if you have 1000 lines of information to process, it's "
             "much better to split into chunks of 50-100 and call `llm_query` on each chunk (10-20 calls total) rather than "
             "making 1000 individual calls. Minimize the number of `llm_query` calls by batching related information "
             "together, but always respect the ~32k token limit.")
_FIN_OLD = [l for l in P1A.splitlines() if l.startswith("IMPORTANT: When you are done")][0]
_FIN_NEW = _FIN_OLD.replace("NOT in code.", "NOT in code or repl tags.")
# (kind, diff line numbers old/new, removed lines, inserted lines, anchor for pure insertions: the line after which)
HUNKS_1D = [
    ("insert", (2, 3), [], [_IMP_32K, ""], "after_first_blank"),
    ("replace", (7, 10), [_LLM_OLD], [_LLM_NEW], None),
    ("replace", (12, 15), [_USE_OLD], [_USE_NEW, "", _IMP_COST], None),
    ("replace", (15, 20), ["chunk = context[:10000]"], ["chunk = context[:1000]"], None),
    ("insert", (62, 68), [], ["FINAL_VAR(final_answer)", ""], "after_last_fence"),
    ("replace", (66, 73), [_FIN_OLD], [_FIN_NEW], None),
]
HUNK_NOTE = ("The PDF shows two lines for the first hunk, whose header (+3,3) and the next hunk's offset (7 -> 10) imply three; "
             "the third line is not printed and is left out [Syn].")

# B2: (a) answer submission through the library's `answer` dict (rlm/utils/prompts.py of third_party/rlm d04208a).
B2_ANSWER_EDITS = [
    ("3. The ability to use `print()` statements to view the output of your REPL code and continue your reasoning.",
     "3. The ability to use `print()` statements to view the output of your REPL code and continue your reasoning.\n"
     "4. An `answer` dict initialized to `{{\"content\": \"\", \"ready\": False}}` that you use to submit your final "
     "answer (see below)."),
    ("```\nFINAL_VAR(final_answer)\n",
     "```\n```repl\nanswer[\"content\"] = final_answer\nanswer[\"ready\"] = True\n```\n"),
    ("In the next step, we can return FINAL_VAR(final_answer).",
     "In the next step, we can submit final_answer through the `answer` dict."),
    (_FIN_NEW + "\n1. Use FINAL(your final answer here) to provide the answer directly\n"
     "2. Use FINAL_VAR(variable_name) to return a variable you have created in the REPL environment as your final output",
     "IMPORTANT: When you are done with the iterative process, you MUST provide a final answer through the `answer` dict "
     "when you have completed your task, inside a ```repl``` block, NOT as plain text. Do not set `answer[\"ready\"] = True` "
     "unless you have completed your task. You have two options:\n"
     "1. Set `answer[\"content\"] = \"your final answer here\"` and `answer[\"ready\"] = True` to provide the answer directly\n"
     "2. Set `answer[\"content\"] = variable_name` and `answer[\"ready\"] = True` to return a variable you have created in "
     "the REPL environment as your final output"),
]
# (b) size numbers against max_model_len (fixed before any B2 run; see size_check()).
MAX_MODEL_LEN, SUB_MAX_TOKENS = 32768, 1024
PROMPT_LIMIT_TOK = MAX_MODEL_LEN - SUB_MAX_TOKENS  # vLLM rejects prompt + max_tokens > max_model_len
# Characters per Qwen3-4B-Instruct-2507 token (tokenizer.json sha256 aeb13307...) over the benchmark contexts [obs]:
RATIO = {"S1 16K (40 tasks, 2 distinct contexts, 1,545,420 chars / 556,600 tokens)": 1545420 / 556600,
         "CodeQA (19 tasks, 7,114,081 chars / 1,896,582 tokens)": 7114081 / 1896582}
SIZE_NUMBERS = [  # (text in 1d, characters per sub-call it states)
    ("~100k chars, roughly 32k tokens", 100000),
    ("~24k characters", 24000),
    ("~10k-15k characters per call", 15000),
    ("~0.1M chars so we split", 100000),
    ("chunk = context[:1000]", 1000),
]


def scaled_chars():
    lim = PROMPT_LIMIT_TOK * min(RATIO.values())
    return int(lim // 5000 * 5000), lim


SIZE_EDITS = [("~100k chars, roughly 32k tokens", "~85k chars, roughly 32k tokens"),
              ("~0.1M chars so we split", "~0.085M chars so we split")]


class Fail(Exception):
    pass


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def apply_1d(text=P1A):
    lines = text.splitlines()
    out = list(lines)
    for kind, _, old, new, anchor in HUNKS_1D:
        if kind == "replace":
            idx = [i for i, l in enumerate(out) if l == old[0]]
            if len(idx) != 1 or len(old) != 1:
                raise Fail(f"removed line found {len(idx)} times: {old[0][:50]!r}")
            out[idx[0]:idx[0] + 1] = new
        elif anchor == "after_first_blank":
            i = out.index("")
            out[i + 1:i + 1] = new
        elif anchor == "after_last_fence":
            i = max(k for k, l in enumerate(out) if l == "```")
            out[i + 1:i + 1] = new
        else:
            raise Fail("unknown hunk")
    return "\n".join(out)


def check_line_numbers(text=P1A):
    """For each hunk: the 1-based line of 1a it removes or follows, against the diff's number."""
    lines = text.splitlines()
    res = []
    for kind, (o, _), old, _, anchor in HUNKS_1D:
        if kind == "replace":
            got = lines.index(old[0]) + 1
        elif anchor == "after_first_blank":
            got = lines.index("") + 1
        else:
            got = max(k for k, l in enumerate(lines) if l == "```") + 1
        res.append((o, got))
    return res


def size_check():
    lim_chars, lim = scaled_chars()
    rows = []
    for text, chars in SIZE_NUMBERS:
        toks = {k: chars / r for k, r in RATIO.items()}
        rows.append({"text": text, "chars": chars, "tokens_by_ratio": {k: round(v) for k, v in toks.items()},
                     "fits": all(v <= PROMPT_LIMIT_TOK for v in toks.values())})
    return {"prompt_limit_tokens": PROMPT_LIMIT_TOK, "min_ratio": round(min(RATIO.values()), 4),
            "limit_chars_at_min_ratio": round(lim), "scaled_to": lim_chars, "numbers": rows}


def b2_template(p1d=None):
    t = apply_1d() if p1d is None else p1d
    for old, new in B2_ANSWER_EDITS + SIZE_EDITS:
        if t.count(old) != 1:
            raise Fail(f"B2 edit anchor occurs {t.count(old)} times: {old[:50]!r}")
        t = t.replace(old, new, 1)
    for bad in ("FINAL(", "FINAL_VAR", "500K"):
        if bad in t:
            raise Fail(f"B2 still holds {bad!r}")
    sc = size_check()
    over = [r["text"] for r in sc["numbers"] if not r["fits"]]
    if sorted(over) != sorted(o for o, _ in SIZE_EDITS) or sc["scaled_to"] != 85000:
        raise Fail("size edits do not match the size check")
    return t


def library_b1():
    """B1's system prompt as the root receives it: RLM_SYSTEM_PROMPT.format(custom_tools_section="") + ORCHESTRATOR_ADDENDUM
    (third_party/rlm d04208a, read only)."""
    sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "third_party", "rlm"))
    from rlm.utils.prompts import ORCHESTRATOR_ADDENDUM, RLM_SYSTEM_PROMPT
    return RLM_SYSTEM_PROMPT.format(custom_tools_section="") + "\n\n" + ORCHESTRATOR_ADDENDUM


def udiff(a, b, na, nb):
    return "\n".join(difflib.unified_diff(a.splitlines(), b.splitlines(), na, nb, lineterm="", n=1))


def doc(path):
    p1d, b2 = apply_1d(), b2_template()
    shown = lambda t: t.format(custom_tools_section="", context_type="{context_type}",
                               context_total_length="{context_total_length}", context_lengths="{context_lengths}")
    parts = [
        "# Coverage gate: prompts (generated by `tools/cg_prompt.py`; do not edit by hand)", "",
        "Source [Src]: Zhang, Kraska and Khattab, *Recursive Language Models*, arXiv:2512.24601v3, Appendix C.1, prompts "
        "(1a) and (1d); licensed CC BY 4.0, reproduced with attribution. Reconstruction rules R1–R6 and the checks: "
        "`tools/cg_prompt.py`. Library prompt (B1): `third_party/rlm` `d04208a`, `rlm/utils/prompts.py` (read only).", "",
        f"- sha256 (templates, before `str.format`): 1a `{sha(P1A)}`, 1d `{sha(p1d)}`, B2 `{sha(b2)}`.",
        "- Diff line numbers (diff / reconstruction): " + ", ".join(f"{o}/{g}" for o, g in check_line_numbers()) + ". "
        + HUNK_NOTE, "",
        "## B2 as the root receives it (placeholders filled per task with the library's `QueryMetadata`)", "", "```text",
        shown(b2), "```", "",
        "## Diff 1d → B2 (complete)", "", "```diff", udiff(shown(p1d), shown(b2), "1d", "B2"), "```", "",
        "## Diff 1a → 1d (the paper's hunks applied to the reconstruction)", "", "```diff",
        udiff(shown(P1A), shown(p1d), "1a", "1d"), "```", "",
        "## Diff B1 (library prompt with the orchestrator addendum) → B2 (complete)", "", "```diff",
        udiff(library_b1(), shown(b2), "B1", "B2"), "```", ""]
    with open(path, "w") as f:
        f.write("\n".join(parts))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--doc", default=None)
    a = ap.parse_args(argv)
    try:
        p1d, b2 = apply_1d(), b2_template()
    except Fail as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    print(f"1a {sha(P1A)}\n1d {sha(p1d)}\nB2 {sha(b2)}")
    ln = check_line_numbers()
    print("line numbers (diff, reconstruction):", ln)
    if any(o != g for o, g in ln):
        print("FAIL: reconstruction does not meet the diff's line numbers", file=sys.stderr)
        return 2
    import json
    print(json.dumps(size_check(), indent=1))
    if a.doc:
        doc(a.doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
