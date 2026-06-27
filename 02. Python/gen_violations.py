"""
Task 2: a conformance / resynchronization test suite of "dirty" PGN files.

Each file contains exactly THREE games:

    1. LEAD_IN        - a clean game (parser starts healthy)
    2. DIRTY          - the game carrying ONE specific defect (the test)
    3. RECOVERY_CHECK - a clean sentinel game

The sentinel turns every file into a resynchronization test: a correct parser
should still find and fully parse game 3 after stumbling on game 2's defect.
The manifest records, per file, the spec clause broken, the expected
"good parser" response, a Recoverability TIER, and what the reference parser
(python-chess) actually does with the sentinel.

Recoverability tiers (see CLAUDE.md):
  1 = recover cleanly (defect contained in game 2)
  2 = recover but lossy / stresses naive or C-string parsers
  3 = almost impossible for a spec-compliant parser (unterminated brace)

Output: 03. Output/violations/  (filenames: <category>_<slug>.pgn)
"""
import os, io, glob, logging
import chess, chess.pgn

logging.disable(logging.CRITICAL)  # silence python-chess illegal-move logging

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "03. Output", "violations")
os.makedirs(OUT, exist_ok=True)

# --------------------------------------------------------------------------
# Clean building blocks (all validated legal against python-chess)
# --------------------------------------------------------------------------
STR = [("Event", "DIRTY"), ("Site", "Memphis USA"), ("Date", "2026.01.01"),
       ("Round", "1"), ("White", "Alpha"), ("Black", "Beta"), ("Result", "*")]

def tagline(item):
    """item is (name, value) -> formatted tag, or a raw string -> used as-is."""
    if isinstance(item, str):
        return item
    return f'[{item[0]} "{item[1]}"]'

def G(tags, moves, marker, blank=True):
    """Build one PGN game (no trailing newline)."""
    head = "\n".join(tagline(t) for t in tags)
    sep = "\n\n" if blank else "\n"
    body = f"{moves} {marker}".strip()
    return f"{head}{sep}{body}"

def setn(tags, name, value):
    return [(n, value if n == name else v) for (n, v) in tags]

def without(tags, name):
    return [(n, v) for (n, v) in tags if n != name]

# Movetext fragments
MV_PLAIN  = "1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6"
MV_MATE   = "1. e4 e5 2. Nf3 Nc6 3. Bc4 d6 4. Nc3 Bg4 5. Nxe5 Bxd1 6. Bxf7+ Ke7 7. Nd5#"
MV_CASTLE = "1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6 6. Be3 e6 7. Qd2 Be7 8. O-O-O O-O"

LEADIN   = G(setn(setn(STR, "Event", "LEAD_IN"), "Result", "1-0"),
             "1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7#", "1-0")
RECOVERY = G(setn(setn(STR, "Event", "RECOVERY_CHECK"), "Result", "0-1"),
             "1. f3 e5 2. g4 Qh4#", "0-1")

def fengame(fen, moves, marker="*", setup=True, event="DIRTY"):
    tags = setn(STR, "Event", event)
    extra = []
    if setup:
        extra.append(("SetUp", "1"))
    extra.append(("FEN", fen))
    return G(tags + extra, moves, marker)

# Default assembly: lead-in, blank line, dirty, blank line, recovery.
def assemble(mid):
    return "\n\n".join([LEADIN, mid, RECOVERY]) + "\n"

# --------------------------------------------------------------------------
# The test registry.  Each entry: dict with slug/cat/spec/tier/good/desc and
# either 'mid' (the dirty middle game text -> default assembly) or 'file'
# (a full 3-game file built by a callable for structural/boundary defects).
# --------------------------------------------------------------------------
T = []
def add(slug, cat, spec, tier, good, desc, mid=None, file=None):
    T.append(dict(slug=slug, cat=cat, spec=spec, tier=tier, good=good,
                  desc=desc, mid=mid, file=file))

# ---- Category: tag (header) ----
add("tag_missing-event", "tag", "8.1.1", 1, "Reject/warn",
    "Mandatory STR Event tag absent",
    mid=G(without(STR, "Event"), MV_PLAIN, "*"))
add("tag_missing-result-tag", "tag", "8.1.1", 1, "Recover",
    "STR Result tag absent (marker still present)",
    mid=G(without(STR, "Result"), MV_PLAIN, "*"))
add("tag_str-out-of-order", "tag", "8.1.1", 1, "Accept",
    "Result tag before Event (import-legal, breaks strict)",
    mid=G([("Result", "*")] + without(STR, "Result"), MV_PLAIN, "*"))
add("tag_unclosed-bracket", "tag", "8.1", 2, "Reject",
    "Event tag pair missing its closing bracket",
    mid=G(['[Event "DIRTY"'] + without(STR, "Event"), MV_PLAIN, "*"))
add("tag_unescaped-quote", "tag", "7.1", 1, "Reject/recover",
    "Literal double-quote inside a tag value (should be \\\")",
    mid=G(setn(STR, "White", 'Smith "Bob" Jones'), MV_PLAIN, "*"))
add("tag_unescaped-backslash", "tag", "7.1", 1, "Reject/recover",
    "Literal backslash inside a tag value (should be \\\\)",
    mid=G(['[Site "C:\\chess\\g1"]'] + without(STR, "Site"), MV_PLAIN, "*"))
add("tag_unquoted-value", "tag", "7.1", 1, "Reject",
    "Tag value not a quoted string",
    mid=G(["[Round 1]"] + without(STR, "Round"), MV_PLAIN, "*"))
add("tag_single-quotes", "tag", "7.1", 1, "Reject",
    "Tag value delimited by apostrophes, not quotes",
    mid=G(["[Event 'DIRTY']"] + without(STR, "Event"), MV_PLAIN, "*"))
add("tag_duplicate", "tag", "8.1", 1, "Recover",
    "Same tag name (Event) appears twice",
    mid=G([STR[0], ("Event", "DUPLICATE")] + STR[1:], MV_PLAIN, "*"))
add("tag_date-month-13", "tag", "8.1.1.3", 1, "Recover",
    "Impossible Date (month 13, day 40)",
    mid=G(setn(STR, "Date", "2014.13.40"), MV_PLAIN, "*"))
add("tag_date-unpadded", "tag", "8.1.1.3", 1, "Recover",
    "Date not in fixed 10-char YYYY.MM.DD form",
    mid=G(setn(STR, "Date", "2014.7.4"), MV_PLAIN, "*"))
add("tag_date-slashes", "tag", "8.1.1.3", 1, "Recover",
    "Date uses slashes instead of periods",
    mid=G(setn(STR, "Date", "2014/10/24"), MV_PLAIN, "*"))
add("tag_lowercase-name", "tag", "8.1", 1, "Recover",
    "Tag name not capitalised (tag names are case-sensitive)",
    mid=G(['[event "DIRTY"]'] + without(STR, "Event"), MV_PLAIN, "*"))
add("tag_result-illegal-value", "tag", "8.1.1.7", 1, "Reject",
    "Result tag value not one of the four legal tokens",
    mid=G(setn(STR, "Result", "won"), MV_PLAIN, "*"))
add("tag_elo-noninteger", "tag", "9.1.2", 1, "Recover",
    "WhiteElo is not an integer",
    mid=G(STR + [("WhiteElo", "2200?")], MV_PLAIN, "*"))
add("tag_no-blank-line", "tag", "8.1.1", 1, "Recover",
    "No blank line separating tag section from movetext",
    mid=G(STR, MV_PLAIN, "*", blank=False))
add("tag_value-over-255", "tag", "7.1", 1, "Recover",
    "Tag value exceeds the 255-character limit",
    mid=G(setn(STR, "Event", "X" * 300), MV_PLAIN, "*"))

# ---- Category: san ----
add("san_castle-zeros", "san", "8.2.3.3", 1, "Recover",
    "Castling written with digit zero (0-0 / 0-0-0)",
    mid=G(STR, MV_CASTLE.replace("O-O-O", "0-0-0").replace("O-O", "0-0"), "*"))
add("san_true-ambiguous", "san", "8.2.3.4", 1, "Reject",
    "Genuinely ambiguous move with no disambiguation (both knights legal)",
    mid=fengame("4k3/8/8/8/8/2N5/8/4K1N1 w - - 0 1", "1. Ne2", "*"))
add("san_over-disambiguated", "san", "8.2.3.4", 1, "Accept",
    "Redundant disambiguation when only one piece can move",
    mid=fengame("4k3/8/8/8/8/8/8/4K1N1 w - - 0 1", "1. Ngf3", "*"))
add("san_missing-check", "san", "8.2.3.5", 1, "Accept/recover",
    "Checking move written without the + suffix",
    mid=G(setn(STR, "Result", "1-0"), MV_MATE.replace("Bxf7+", "Bxf7"), "1-0"))
add("san_mate-as-plus", "san", "8.2.3.5", 1, "Accept/recover",
    "Checkmating move marked + instead of #",
    mid=G(setn(STR, "Result", "1-0"), MV_MATE.replace("Nd5#", "Nd5+"), "1-0"))
add("san_lowercase-piece", "san", "8.2.3.2", 1, "Recover",
    "Piece letter in lower case (nf3)",
    mid=G(STR, MV_PLAIN.replace("Nf3", "nf3"), "*"))
add("san_pawn-letter", "san", "8.2.3.2", 1, "Recover",
    "Explicit P piece letter on a pawn move (Pe4)",
    mid=G(STR, MV_PLAIN.replace("1. e4", "1. Pe4", 1), "*"))
add("san_promo-no-equals", "san", "8.2.3.3", 1, "Recover",
    "Promotion without the = sign (e8Q)",
    mid=fengame("6k1/4P3/8/8/8/8/8/4K3 w - - 0 1", "1. e8Q", "*"))
add("san_promo-lowercase", "san", "8.2.3.3", 1, "Recover",
    "Promotion piece in lower case (e8=q)",
    mid=fengame("6k1/4P3/8/8/8/8/8/4K3 w - - 0 1", "1. e8=q", "*"))
add("san_promo-illegal-target", "san", "8.2.3.3", 1, "Reject",
    "Promotion to king (illegal target)",
    mid=fengame("6k1/4P3/8/8/8/8/8/4K3 w - - 0 1", "1. e8=K", "*"))
add("san_long-algebraic", "san", "8.2.3", 1, "Recover",
    "Long algebraic notation instead of SAN (e2e4)",
    mid=G(STR, "1. e2e4 e7e5 2. g1f3 b8c6 3. f1b5 a7a6", "*"))
add("san_ep-suffix", "san", "8.2.3.3", 1, "Recover",
    "En-passant capture with a non-standard e.p. suffix",
    mid=fengame("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", "1. exd6e.p.", "*"))
add("san_illegal-move", "san", "8.2", 1, "Reject",
    "A move the piece cannot legally make (Nd5 from f3)",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 3. Nd5", "*"))
add("san_figurine-unicode", "san", "4.1", 1, "Reject",
    "Figurine (Unicode) piece glyph in movetext (non-ASCII symbol)",
    mid=G(STR, MV_PLAIN.replace("Nf3", "♘f3"), "*"))

# ---- Category: stress (spec-valid, exposes weak parsers) ----
add("stress_pin-no-disambig", "stress", "8.2.3.4", 1, "Accept (legal)",
    "Bare Ne2 correct because the other knight is pinned",
    mid=fengame("4k3/8/8/b7/8/2N5/8/4K1N1 w - - 0 1", "1. Ne2", "*"))
add("stress_no-move-numbers", "stress", "8.2.2.1", 1, "Accept (legal)",
    "Movetext with all move numbers omitted (legal import)",
    mid=G(STR, "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7", "*"))
add("stress_superfluous-numbers", "stress", "8.2.2.1", 1, "Accept (legal)",
    "Redundant black move-number indications everywhere (legal)",
    mid=G(STR, "1. e4 1... e5 2. Nf3 2... Nc6 3. Bb5 3... a6", "*"))
add("stress_semicolon-comment", "stress", "5", 1, "Accept (legal)",
    "; rest-of-line comment in movetext (legal but rarely handled)",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 ; engine note to end of line\n3. Bb5 a6 4. Ba4 Nf6", "*"))
add("stress_escaped-line", "stress", "6", 1, "Accept (legal)",
    "%-in-column-1 escape line embedded in movetext",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6\n%eval +0.30 depth 22\n3. Bb5 a6 4. Ba4 Nf6", "*"))

# ---- Category: movenum ----
add("movenum_wrong-sequence", "movenum", "8.2.2.1", 1, "Recover",
    "Move number jumps (…2… then 5…)",
    mid=G(STR, MV_PLAIN.replace("3. Bb5", "5. Bb5", 1), "*"))
add("movenum_off-by-one", "movenum", "8.2.2", 1, "Recover",
    "All move numbers shifted by one",
    mid=G(STR, "2. e4 e5 3. Nf3 Nc6 4. Bb5 a6 5. Ba4 Nf6", "*"))

# ---- Category: annot (comments / NAG / RAV) ----
add("annot_unbalanced-brace", "annot", "5", 3, "Reject / spec-swallow",
    "Unterminated { comment — legally swallows the rest of the file",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 { unterminated comment with no closing brace 3. Bb5 a6", "*"))
add("annot_nested-brace", "annot", "5", 1, "Recover",
    "Nested braces (first } closes; tail leaks into movetext)",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 { outer { inner } tail } 3. Bb5 a6 4. Ba4 Nf6", "*"))
add("annot_unbalanced-rav", "annot", "8.2.5", 2, "Reject/recover",
    "Unterminated ( variation (next [Event firewalls it)",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 ( 2... d6 3. d4 exd4", "*"))
add("annot_nag-out-of-range", "annot", "8.2.4", 1, "Recover",
    "NAG above the 0–255 range ($256)",
    mid=G(STR, "1. e4 e5 2. Nf3 $256 Nc6 3. Bb5 a6 4. Ba4 Nf6", "*"))
add("annot_nag-malformed", "annot", "7.8", 1, "Recover",
    "Malformed NAG ($ with no digits)",
    mid=G(STR, "1. e4 e5 2. Nf3 $ Nc6 3. Bb5 a6 4. Ba4 Nf6", "*"))

# ---- Category: term (game termination) ----
add("term_missing-marker", "term", "8.2.6", 1, "Recover",
    "Game ends with no termination marker",
    mid=G(STR, MV_PLAIN, ""))
add("term_marker-tag-mismatch", "term", "8.2.6", 1, "Reject/warn",
    "Movetext marker 1-0 contradicts [Result \"0-1\"]",
    mid=G(setn(STR, "Result", "0-1"), MV_MATE, "1-0"))
add("term_letter-O", "term", "8.2.6", 1, "Recover",
    "Result token uses letter O instead of digit zero (1-O)",
    mid=G(setn(STR, "Result", "1-0"), MV_MATE, "1-O"))
add("term_unicode-draw", "term", "8.2.6", 1, "Recover",
    "Draw marker as the Unicode ½-½",
    mid=G(setn(STR, "Result", "1/2-1/2"), MV_PLAIN, "½-½"))
add("term_alt-draw-token", "term", "8.2.6", 1, "Recover",
    "Non-standard draw token (bare 1/2)",
    mid=G(setn(STR, "Result", "1/2-1/2"), MV_PLAIN, "1/2"))
add("term_truncated-midmove", "term", "8.2", 1, "Recover",
    "Movetext cut off mid-token, no marker",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 3. Bb", ""))

# ---- Category: lexical / charset / structure ----
add("lex_tab-in-string", "lexical", "4.2/7.1", 1, "Recover",
    "Literal tab character inside a tag value",
    mid=G(setn(STR, "Site", "St\tLouis USA"), MV_PLAIN, "*"))
add("lex_line-over-255", "lexical", "4.3", 2, "Recover",
    "A single physical line longer than 255 characters",
    mid=G(STR, "1. e4 { " + "x" * 300 + " } e5 2. Nf3 Nc6 3. Bb5 a6", "*"))
add("lex_nonascii-in-movetext", "lexical", "4.1", 1, "Reject",
    "Stray non-ASCII byte as a movetext token",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6 é 3. Bb5 a6 4. Ba4 Nf6", "*"))
add("lex_embedded-nul", "lexical", "4.1", 2, "Recover",
    "Embedded NUL byte (harmless to length-based parsers, fatal to C strings)",
    mid=G(STR, "1. e4 e5 2. Nf3 Nc6\x003. Bb5 a6 4. Ba4 Nf6", "*"))

# ---- Category: fen / setup ----
add("fen_setup-without-fen", "fen", "9.7", 1, "Reject/recover",
    "[SetUp \"1\"] present but no [FEN]",
    mid=G(STR + [("SetUp", "1")], "1. Ne2", "*"))
add("fen_bad-field-count", "fen", "16.1.3", 1, "Reject",
    "FEN with only five fields",
    mid=fengame("4k3/8/8/8/8/8/8/4K3 w - - 0", "1. Kd1", "*"))
add("fen_rank-not-8", "fen", "16.1.3.1", 1, "Reject",
    "FEN rank that does not sum to eight squares",
    mid=fengame("4k2/8/8/8/8/8/8/4K3 w - - 0 1", "1. Kd1", "*"))
add("fen_bad-active-color", "fen", "16.1.3.2", 1, "Reject",
    "FEN active-color field is 'x'",
    mid=fengame("4k3/8/8/8/8/8/8/4K3 x - - 0 1", "1. Kd1", "*"))
add("fen_illegal-position", "fen", "16.1", 1, "Reject",
    "FEN describes an illegal position (no white king)",
    mid=fengame("4k3/8/8/8/8/8/8/8 w - - 0 1", "1. Kd7", "*"))
add("fen_move-illegal-from-fen", "fen", "8.2", 1, "Reject",
    "Legal FEN but the first movetext move is illegal from it",
    mid=fengame("6k1/4P3/8/8/8/8/8/4K3 w - - 0 1", "1. Qa1", "*"))

# ---- Category: composite (realistic messy exports) ----
_comp = without(setn(setn(STR, "Date", "2014.7.4"), "Result", "1/2-1/2"), "Event")
add("composite_scraped-site", "composite", "8.1.1/8.2.6", 1, "Recover",
    "Missing Event + ½-½ marker + unpadded Date + missing check sign",
    mid=G(_comp, MV_MATE.replace("Bxf7+", "Bxf7"), "½-½"))
add("composite_engine-export", "composite", "8.2.3", 1, "Recover",
    "LAN moves + 0-0 castling + no move numbers",
    mid=G(STR, "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 0-0", "*"))
add("composite_truncated-dl", "composite", "8.2.6", 1, "Recover",
    "Full header with extra tags, movetext truncated mid-game, no marker",
    mid=G(STR + [("WhiteElo", "2510"), ("ECO", "C65")],
          "1. e4 e5 2. Nf3 Nc6 3. Bb5 Nf6 4. O-O Nxe4 5. d4 Nd6 6. Bxc6 dxc", ""))

# ---- Structural / boundary defects (custom whole-file assembly) ----
def file_no_blankline():
    # no blank line between the (clean) dirty game and the recovery game
    mid = G(STR, MV_PLAIN, "*")
    return LEADIN + "\n\n" + mid + "\n" + RECOVERY + "\n"
add("term_games-no-blankline", "term", "8.1.1", 2, "Recover",
    "No blank line between two games (drops next game's Event tag)",
    file=file_no_blankline)

PROSE = "This is a good game I played last week."

def file_prose_before():
    mid = G(STR, MV_PLAIN, "*")
    return PROSE + "\n\n" + LEADIN + "\n\n" + mid + "\n\n" + RECOVERY + "\n"
add("lex_prose-before-game", "lexical", "8", 2, "Recover (skip prose)",
    'Free-text prose before the first game ("This is a good game…") — '
    "no sanctioned status (not a %-escape); python-chess injects a phantom empty game",
    file=file_prose_before)

def file_prose_between():
    mid = G(STR, MV_PLAIN, "*")
    return LEADIN + "\n\n" + mid + "\n\n" + PROSE + "\n\n" + RECOVERY + "\n"
add("lex_prose-between-games", "lexical", "8", 2, "Recover (skip prose)",
    "Free-text prose between games, just before the sentinel; "
    "python-chess injects a phantom empty game (tokens in the prose can leak into it)",
    file=file_prose_between)

# --------------------------------------------------------------------------
# Generate
# --------------------------------------------------------------------------
for old in glob.glob(os.path.join(OUT, "*.pgn")):
    os.remove(old)

def uci_of(game_text):
    g = chess.pgn.read_game(io.StringIO(game_text))
    return [m.uci() for m in g.mainline_moves()]

LEADIN_UCI = uci_of(LEADIN)
RECOV_UCI = uci_of(RECOVERY)

def parse_games(raw_text):
    """Return list of (Event, uci_move_list) for every game read."""
    f = io.StringIO(raw_text)
    out = []
    while (g := chess.pgn.read_game(f)) is not None:
        out.append((g.headers.get("Event", "?"),
                    [m.uci() for m in g.mainline_moves()]))
    return out

def recovery_state(games):
    """full = sentinel intact · partial = its moves survive but identity lost
       · lost = the sentinel's moves never reappear."""
    for ev, uci in games:
        if uci == RECOV_UCI:
            return "full" if ev == "RECOVERY_CHECK" else "partial"
    return "lost"

rows = []
for t in T:
    text = t["file"]() if t["file"] else assemble(t["mid"])
    fname = f"{t['slug']}.pgn"
    with open(os.path.join(OUT, fname), "wb") as fh:
        fh.write(text.encode("utf-8"))
    games = parse_games(text)
    leadin_ok = any(uci == LEADIN_UCI for _, uci in games)
    rows.append(dict(t, fname=fname, games=len(games),
                     leadin=leadin_ok, recov=recovery_state(games)))

# --------------------------------------------------------------------------
# Manifest
# --------------------------------------------------------------------------
def cell(s):
    return str(s).replace("|", "\\|")

lines = []
lines.append("# Violation suite — manifest\n")
lines.append("Each file has **three games**: `LEAD_IN` (clean) -> `DIRTY` "
             "(the defect) -> `RECOVERY_CHECK` (clean sentinel). "
             "A robust parser should still parse `RECOVERY_CHECK` after the defect.\n")
lines.append("- **Tier** 1 = recovers cleanly · 2 = recovers but lossy / "
             "stresses naive parsers · 3 = almost impossible for a spec-compliant parser.\n")
lines.append("- **Recov?** = what the reference parser (python-chess) did with "
             "the `RECOVERY_CHECK` sentinel: ✓ full · ~ partial (moves survive, "
             "Event tag lost) · ✗ lost.\n")
GLYPH = {"full": "✓", "partial": "~", "lost": "✗"}
n_full = sum(1 for r in rows if r["recov"] == "full")
n_part = sum(1 for r in rows if r["recov"] == "partial")
n_lost = sum(1 for r in rows if r["recov"] == "lost")
lines.append(f"- **{len(rows)} files** — sentinel: **{n_full} full**, "
             f"{n_part} partial, {n_lost} lost.\n")
lines.append("- **Games** = number of games the reference parser read "
             "(**3** expected · **>3** a phantom game was injected · **<3** a game was swallowed).\n")
lines.append("| File | Category | Defect | Spec § | Tier | Good parser | Games | Recov? |")
lines.append("| --- | --- | --- | --- | :---: | --- | :---: | :---: |")
for r in sorted(rows, key=lambda r: (r["cat"], r["slug"])):
    gm = str(r["games"]) + ("" if r["games"] == 3 else " ⚠")
    lines.append("| {f} | {c} | {d} | {s} | {t} | {g} | {gm} | {rv} |".format(
        f=cell(r["fname"]), c=cell(r["cat"]), d=cell(r["desc"]),
        s=cell(r["spec"]), t=r["tier"], g=cell(r["good"]),
        gm=gm, rv=GLYPH[r["recov"]]))

# Flag any file whose lead-in failed (should never happen) for review.
broken = [r["fname"] for r in rows if not r["leadin"]]
if broken:
    lines.append("\n**⚠ lead-in did not parse (review):** " + ", ".join(broken))

with open(os.path.join(OUT, "MANIFEST.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")

# --------------------------------------------------------------------------
# Console summary
# --------------------------------------------------------------------------
print(f"Wrote {len(rows)} files to 03. Output/violations/  (+ MANIFEST.md)\n")
print(f"  lead-in parsed in all files : {all(r['leadin'] for r in rows)}")
print(f"  sentinel full / partial / lost : {n_full} / {n_part} / {n_lost}")
print(f"  partial (moves only) : "
      + (", ".join(r['slug'] for r in rows if r['recov'] == 'partial') or "none"))
print(f"  lost                 : "
      + (", ".join(r['slug'] for r in rows if r['recov'] == 'lost') or "none"))
print("\n  By tier: "
      + ", ".join(f"tier {tr}={sum(1 for r in rows if r['tier']==tr)}" for tr in (1, 2, 3)))
