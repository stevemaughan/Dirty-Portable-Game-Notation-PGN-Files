# Dirty PGN Test Suite

A corpus of deliberately **malformed PGN (Portable Game Notation) files** for
stress-testing a PGN parser. Every file looks *superficially* like valid PGN but
carries a specific, documented defect — the kind of thing you actually encounter
in scraped databases, engine exports, and hand-edited game collections.

The goal is conformance and robustness testing: a good parser should detect each
defect and either reject it with a clear error or recover gracefully — and, just
as importantly, keep parsing the **next** game in the file.

---

## Why this exists

Real-world PGN is messy. Castling gets written with zeros (`0-0`) instead of the
letter `O`, dates are malformed, result markers go missing, comment braces are
left unclosed, files arrive in half a dozen encodings. A parser that only ever
sees clean, export-format PGN will fall over in production. This repo provides a
controlled set of dirty inputs, each isolating one problem, so you can measure
exactly how your parser behaves.

Two independent suites are generated:

1. **Encoding suite** — the same games re-encoded many ways (UTF-8/-16, BOMs,
   LF/CRLF/CR, etc.) to test encoding robustness.
2. **Violation suite** — 65 files, each breaking one specific rule of the PGN
   standard, wrapped in a three-game harness that also tests *resynchronization*
   (can the parser recover and read the game after the error?).

---

## Repository layout

```text
01. Source/     Clean inputs + the PGN specification
  Tactics.pgn       96 tactics puzzles (each from a mid-game FEN; comments, NAGs, RAV)
  WMcc1987.pgn      20 complete games (plain movetext, all three result types)
  PGN-Standard.txt  The authoritative PGN spec (v1.1) — the rulebook every defect breaks
02. Python/     The generators (pure Python; one script per task)
  gen_encodings.py
  gen_violations.py
03. Output/     Generated test files (committed — these are the deliverable)
  combined_*.pgn        Encoding suite (flat)
  violations/           Violation suite + MANIFEST.md
```

The clean source combines to **116 games** (96 + 20), which is the baseline
game-count for checking whether a dirty file drops or splits games.

> **Folder names use a numbered `NN.` prefix followed by a space**, so paths
> contain spaces — quote them in shell commands (e.g. `"01. Source/Tactics.pgn"`).

---

## Suite 1 — Encodings (`03. Output/*.pgn`)

[`gen_encodings.py`](02.%20Python/gen_encodings.py) combines the two source files
into one canonical text, then writes it in a range of encodings and line endings.
Only **byte-distinct** files are kept (candidates are hashed; duplicates dropped),
yielding **10 files**:

| File | Encoding | Line endings |
| --- | --- | --- |
| `combined_utf8_lf.pgn` | UTF-8, no BOM | LF |
| `combined_utf8_crlf.pgn` | UTF-8, no BOM | CRLF |
| `combined_utf8-bom_lf.pgn` | UTF-8 + BOM | LF |
| `combined_utf8-bom_crlf.pgn` | UTF-8 + BOM | CRLF |
| `combined_utf16le-bom_crlf.pgn` | UTF-16 LE + BOM | CRLF |
| `combined_utf16be-bom_crlf.pgn` | UTF-16 BE + BOM | CRLF |
| `combined_cr-only_utf8.pgn` | UTF-8 | CR only (classic Mac) |
| `combined_mixed-eol_utf8.pgn` | UTF-8 | mixed LF/CRLF/CR |
| `combined_accented_utf8_crlf.pgn` | UTF-8 | CRLF |
| `combined_accented_latin1_crlf.pgn` | ISO-8859-1 (Latin-1) | CRLF |

Because the source text is pure ASCII, a plain ASCII / UTF-8(no-BOM) / Latin-1
file would be *byte-identical*, so those collapse to a single representative. The
`accented` pair restores a real accented name (`Gamback` → `Gambäck`) so that the
high byte differs (`C3 A4` in UTF-8 vs `E4` in Latin-1, the latter being invalid
UTF-8) — making single-byte vs multi-byte decoding genuinely testable.

---

## Suite 2 — Violations + resynchronization (`03. Output/violations/`)

[`gen_violations.py`](02.%20Python/gen_violations.py) produces **65 files** plus
[`MANIFEST.md`](03.%20Output/violations/MANIFEST.md). Each file contains exactly
**three games**:

```text
1. LEAD_IN         a clean game        (parser starts healthy)
2. DIRTY           ONE specific defect (the actual test)
3. RECOVERY_CHECK  a clean sentinel    (did the parser recover?)
```

The sentinel turns every file into a **resynchronization test**: after stumbling
on the defect in game 2, a robust parser should still find and fully parse game 3.

### Defect categories (65 files)

| Category | Count | Examples |
| --- | :---: | --- |
| `tag` | 17 | missing `Event`, malformed `Date`, unescaped quotes, duplicate tags, no blank line |
| `san` | 14 | `0-0` castling, ambiguous moves, illegal moves, bad promotions, long-algebraic, figurine |
| `term` | 7 | missing result marker, marker/tag mismatch, `1-O` (letter O), Unicode `½-½`, no blank line between games |
| `fen` | 6 | `SetUp` without `FEN`, bad field count, illegal position, move illegal from the FEN |
| `lex` | 6 | tab/NUL/non-ASCII bytes, line > 255 chars, free-text prose before/between games |
| `annot` | 5 | unterminated `{` comment, nested braces, unterminated `(` variation, out-of-range NAG |
| `stress` | 5 | spec-*valid* but parser-stressing: pinned-piece disambiguation, no move numbers, `;` comments |
| `composite` | 3 | realistic multi-defect files (scraped site, engine export, truncated download) |
| `movenum` | 2 | wrong / shifted move numbers |

Every defect is keyed to the exact clause of the PGN standard it breaks, and
filenames state the defect (`san_castle-zeros.pgn`, `term_missing-marker.pgn`, …).

### Recoverability tiers

The manifest tags each defect with how hard it is to recover from:

- **Tier 1** — recovers cleanly (the defect is contained in game 2).
- **Tier 2** — recovers but *lossy* / stresses naive parsers (e.g. prose injects a
  phantom game; a missing blank line drops the next game's `Event` tag; an
  embedded NUL is fatal to C-string parsers).
- **Tier 3** — almost impossible for a spec-compliant parser.

There is exactly one Tier-3 defect: the **unterminated brace comment**. Per the
spec, a `{` comment swallows everything — including `[` tags and blank lines —
until the next `}`. With no closing brace, it legally consumes the rest of the
file, taking the next game with it. This is the one construct that disables the
parser's game-boundary anchors. (An unterminated *string* self-heals, because
strings may not span lines; an unterminated *variation* `(` is firewalled,
because a `[` tag is illegal inside a variation. Only the brace is a black hole.)

### What the reference parser does

The generator validates every file against [python-chess](https://python-chess.readthedocs.io/)
and records, in the manifest, what happens to the sentinel and how many games were
read:

- **Sentinel:** 63 fully recovered · 1 partial (moves survive, `Event` lost) ·
  1 lost.
- **Games read** (3 = expected): the brace defect yields 2 (a game swallowed);
  the two prose defects yield 4 (a phantom empty game injected).

These observations are descriptive of python-chess specifically — they're a
reference point, not a definition of correct behavior. The manifest's separate
"good parser" column is the *recommended* response for each defect.

---

## Usage

### Requirements

- Python 3.x
- [`python-chess`](https://pypi.org/project/chess/): `pip install chess`

### Regenerate everything

```bash
python "02. Python/gen_encodings.py"
python "02. Python/gen_violations.py"
```

Each script resolves paths relative to the project root (via `__file__`), so it
runs from any working directory, and clears its own prior output before writing.

### Using the fixtures

Point your parser at the files in `03. Output/` and
`03. Output/violations/`, and compare its behavior against
[`MANIFEST.md`](03.%20Output/violations/MANIFEST.md). The manifest is the index
of every violation file: defect, spec clause, recoverability tier, recommended
"good parser" response, and observed reference behavior.

---

## A note on line endings

The PGN files here carry intentional, exact bytes — that is the entire point of
the encoding suite, and several violation files depend on specific bytes (NUL,
CR-only endings, BOMs). The included [`.gitattributes`](.gitattributes) marks all
`*.pgn` files as **binary** so git never normalizes their line endings or
encoding. Do not "fix" line endings in these files.

---

## The PGN specification

[`01. Source/PGN-Standard.txt`](01.%20Source/PGN-Standard.txt) is the authoritative
standard (the Steven J. Edwards specification, v1.1) and the rulebook behind every
defect in this suite — tag pairs and the Seven Tag Roster, SAN, NAGs, recursive
annotation variations, game-termination markers, the character set, and a formal
BNF grammar, plus FEN and EPD.

## License

Released under the [MIT License](LICENSE) — permissive: free to use, copy,
modify, and redistribute with attribution. (Chess game scores are factual data;
the PGN standard document is freely distributable per its own terms.)
