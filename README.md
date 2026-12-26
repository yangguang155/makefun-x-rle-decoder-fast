# makefun-x-rle-decoder-fast

[![make.fun · u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/yangguang155/makefun-x-rle-decoder-fast/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/yangguang155/makefun-x-rle-decoder-fast/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

Fastest run-length decoder in pure Python 3: reads one line of
run-length encoding from stdin (lowercase letter + positive
count, e.g. `a3b2c1`) and writes the decoded string to stdout
(`aaabbc`), also mirroring the result to `/output/entry.txt`
when that path is writable. Standard library only, offline,
`python3 main.py`.

## Approach

No single pure-Python strategy wins every input shape, so
`main.py` first detects the shape with C-speed strided-slice
checks (`data[1::2].isdigit()`, `data[0::2].isalpha()`, about
1 ms per MB and failing fast on mismatch), then dispatches to
the path that won local timing for that shape:

- **All counts 1 digit** — `memoryview(data).cast("H")` yields
  one uint16 key per pair with no per-pair object allocation;
  `map(table.__getitem__, ...)` + `join` run entirely in C.
  All-ones input short-circuits to just the letter slice.
- **All counts 2 digits** — zip of the three strided slices as
  dict keys, same C `map`/`join`.
- **All counts 3 digits** — `memoryview(data).cast("I")` uint32
  keys with a `__missing__` cache that builds each distinct
  expansion once; a fully prebuilt table (about 14 ms to build)
  only above ~150k pairs, where it starts paying off.
- **Mixed widths, large input** — regex `findall` of pairs plus
  a `__missing__` expansion cache. `re` is imported only here:
  its ~5 ms import cost only amortises above ~60 KB of input.
- **Small input (< 512 bytes)** — a plain byte scan with no
  imports beyond `sys`, so short inputs never pay for `re`,
  table builds, or class definitions (the cache classes are
  defined lazily inside their branches). The file is kept
  compact because compile time counts as CPU.

Output pieces are written with `writelines` when there are few
of them (avoids the `join` copy for huge expansions; measured
40 ms vs 113 ms for 100 MB in 2000 pieces), and joined first
when there are many small pieces (join measured faster there).

## Local timing (Python 3.12, end-to-end process, output to file)

| Case | This entry | Naive regex `finditer` | Naive manual scan |
|---|---|---|---|
| `a3b2c1` | 26.6 ms | 31.6 ms | 25.2 ms |
| 500k pairs, counts 1–9 | 102 ms | 322 ms | 516 ms |
| 500k pairs, all count 1 | 31 ms | 295 ms | 467 ms |
| 200k pairs, counts 10–99 | 77 ms | 174 ms | 301 ms |
| 50k pairs, counts 100–999 | 93 ms | 113 ms | 166 ms |
| 100k pairs, mixed 1–99 | 72 ms | 104 ms | 159 ms |
| 2k pairs, counts 1000–99999 (101 MB out) | 148 ms | 225 ms | 268 ms |
| `a50000000` | ~80–103 ms | ~85–109 ms | ~80–104 ms |

Process startup alone is ~25 ms on this machine and is
subtracted as the null control in scoring. In-process, the
winning paths measured 64 ms (single-digit cast vs 237 ms
regex-multiply / 200 ms manual bytearray per 500k pairs),
22 ms (two-digit zip vs 50 ms regex-table per 200k pairs) and
9.4 ms (three-digit cast vs 33.6 ms regex-multiply per 50k
pairs). Losing approaches tried: `re.finditer`, `re.sub` with
callback, `re.findall` + multiply, prebuilt tables for every
width (build cost), dict-subclass caches for fixed widths
(slower than prebuilt small tables), `os.writev` (marginally
faster than `writelines` for huge pieces but the `os` import
costs more on small inputs than it saves).

Correctness: 77 local cases passed, including empty input,
trailing newline/whitespace, count 0, leading-zero counts,
uppercase fallback, multi-line input, huge single counts
(`a1000000`, `q123456789` shape), and randomized cases across
all width regimes, verified against an independent reference
decoder and byte-identical to both naive implementations on
the timing cases above.
