#!/usr/bin/env bash
# Sensitivity sweep of tools/replay_batches.py over the tuned parameters (mock latency, turn gap).
# Fixed from independent evidence: batch sequences (runner records), 5 s server keep-alive (vLLM source),
# client keepalive_expiry 5 s (openai/httpx defaults), concurrency 16 (library default).
# Usage: tools/replay_sweep.sh <out file>
set -u
OUT=$1; PORT=8790; PY=.venv/bin/python
B19='["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",20],["b",8]'
run() { # run_label latency gap spec
  env MOCK_KEEPALIVE=1 MOCK_IDLE_TIMEOUT=5 MOCK_DELAY="$2" $PY -I tools/mock_openai.py $PORT /dev/null >/dev/null 2>&1 &
  local pid=$!; sleep 1
  local res; res=$(env -i PATH="$PATH" HOME="$HOME" REPLAY_GAP="$3" timeout 1200 $PY -I tools/replay_batches.py $PORT "$4" 2>&1 | grep -E "^block|^TOTAL" | sed -E 's/ \[.*//' | tr '\n' ';')
  kill $pid; wait $pid 2>/dev/null; sleep 1
  echo "$1 | latency=$2 | gap=$3 | $res" | tee -a "$OUT"
}
: > "$OUT"
for lat in 0.1 0.3 0.6 1.0 0.1,0.5 0.05,1.0; do run 14000057 "$lat" 0 "[[$B19]]"; done
for lat in 0.1,0.5 0.05,1.0; do run 14000057-rep2 "$lat" 0 "[[$B19]]"; done
for gap in 3 6 10 14; do for lat in 0.2 0.4; do run 14000020 "$lat" "$gap" "[[[\"b\",20]],[[\"b\",20]],[$B19]]"; done; done
run 14000020 0.1,0.5 10 "[[[\"b\",20]],[[\"b\",20]],[$B19]]"
run 14000020-rep2 0.1,0.5 10 "[[[\"b\",20]],[[\"b\",20]],[$B19]]"
for lat in 1.0 2.3 3.0 0.5,4 0.2,6; do run 14000049 "$lat" 14 "[[$B19]]"; done
for lat in 0.5,4 0.2,6; do run 14000049-rep2 "$lat" 14 "[[$B19]]"; done
echo DONE >> "$OUT"
