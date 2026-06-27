"""
Task 1: Combine the two source PGNs and emit them in a variety of text
encodings and line endings.

The combined logical content is identical across every "plain" variant; only
the byte-level encoding / line endings differ, so a parser can be tested for
encoding robustness against a known game count (116 games = 96 + 20).

Source files are pure ASCII, so ascii / utf-8(no BOM) / latin-1 are
byte-identical for the plain set. The "accented" set restores a real accented
name (Gamback -> Gambäck) so that single-byte (Latin-1) vs multi-byte (UTF-8)
high-character handling becomes genuinely testable; that name cannot be encoded
as ASCII, by design.

Output file names encode the variant: combined_<encoding>_<lineending>.pgn
"""
import os

# Paths are resolved relative to the project root (the parent of this script's
# "02. Python" folder) so the script works regardless of the current directory.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "01. Source")
OUT = os.path.join(ROOT, "03. Output")
SRC_FILES = ["Tactics.pgn", "WMcc1987.pgn"]

os.makedirs(OUT, exist_ok=True)

# --- Combine -------------------------------------------------------------
# Read each source, normalise to LF, strip trailing blank lines, then join
# with a single blank line between the files (standard PGN game separator).
parts = []
for name in SRC_FILES:
    txt = open(os.path.join(SRC, name), encoding="utf-8").read()
    txt = txt.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    parts.append(txt)

CANON = "\n\n".join(parts) + "\n"          # canonical pure-ASCII, LF text
ACCENT = CANON.replace("Gamback", "Gambäck")  # one genuine non-ASCII char

# --- Line-ending transforms ---------------------------------------------
def lf(t):    return t                       # \n
def crlf(t):  return t.replace("\n", "\r\n")  # \r\n  (Windows / PGN export)
def cr(t):    return t.replace("\n", "\r")    # \r    (classic Mac)
def mixed(t):                                 # deliberately inconsistent EOLs
    out, styles = [], [lf, crlf, cr]
    for i, line in enumerate(t.split("\n")):
        out.append(line + {0: "\n", 1: "\r\n", 2: "\r"}[i % 3])
    return "".join(out)

# --- Encoders (return raw bytes) ----------------------------------------
def enc_utf8(t):        return t.encode("utf-8")
def enc_utf8_bom(t):    return b"\xef\xbb\xbf" + t.encode("utf-8")
def enc_ascii(t):       return t.encode("ascii")
def enc_latin1(t):      return t.encode("latin-1")
def enc_utf16le_bom(t): return b"\xff\xfe" + t.encode("utf-16-le")
def enc_utf16be_bom(t): return b"\xfe\xff" + t.encode("utf-16-be")

# (filename, text, line-ending fn, encoder fn)
JOBS = [
    # --- plain combined content (pure ASCII) ---
    ("combined_utf8_lf.pgn",          CANON, lf,    enc_utf8),
    ("combined_utf8_crlf.pgn",        CANON, crlf,  enc_utf8),
    ("combined_utf8-bom_lf.pgn",      CANON, lf,    enc_utf8_bom),
    ("combined_utf8-bom_crlf.pgn",    CANON, crlf,  enc_utf8_bom),
    ("combined_ascii_lf.pgn",         CANON, lf,    enc_ascii),
    ("combined_ascii_crlf.pgn",       CANON, crlf,  enc_ascii),
    ("combined_latin1_crlf.pgn",      CANON, crlf,  enc_latin1),
    ("combined_utf16le-bom_crlf.pgn", CANON, crlf,  enc_utf16le_bom),
    ("combined_utf16be-bom_crlf.pgn", CANON, crlf,  enc_utf16be_bom),
    ("combined_cr-only_utf8.pgn",     CANON, cr,    enc_utf8),
    ("combined_mixed-eol_utf8.pgn",   CANON, mixed, enc_utf8),
    # --- accented content: makes high-byte encodings genuinely differ ---
    ("combined_accented_utf8_crlf.pgn",   ACCENT, crlf, enc_utf8),
    ("combined_accented_latin1_crlf.pgn", ACCENT, crlf, enc_latin1),
]

import hashlib, glob

# Remove any previously generated combined_*.pgn so stale duplicates can't linger.
for old in glob.glob(os.path.join(OUT, "combined_*.pgn")):
    os.remove(old)

# Generate in priority order; keep only the first file of each unique byte
# content. For pure-ASCII content, ascii / utf-8(no BOM) / latin-1 collapse to
# identical bytes, so later duplicates are skipped (utf-8 wins as representative).
print(f"Canonical combined text: {len(CANON)} chars\n")
seen = {}          # sha256 -> kept filename
for fname, text, eol, encoder in JOBS:
    data = encoder(eol(text))
    h = hashlib.sha256(data).hexdigest()
    if h in seen:
        print(f"  SKIP  {fname:34s} (byte-identical to {seen[h]})")
        continue
    seen[h] = fname
    with open(os.path.join(OUT, fname), "wb") as f:
        f.write(data)
    print(f"  KEEP  {fname:34s} {len(data):7d} bytes  {h[:12]}")

print(f"\n{len(seen)} byte-distinct files written, "
      f"{len(JOBS) - len(seen)} duplicate(s) skipped.")
