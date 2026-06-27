# Violation suite — manifest

Each file has **three games**: `LEAD_IN` (clean) -> `DIRTY` (the defect) -> `RECOVERY_CHECK` (clean sentinel). A robust parser should still parse `RECOVERY_CHECK` after the defect.

- **Tier** 1 = recovers cleanly · 2 = recovers but lossy / stresses naive parsers · 3 = almost impossible for a spec-compliant parser.

- **Recov?** = what the reference parser (python-chess) did with the `RECOVERY_CHECK` sentinel: ✓ full · ~ partial (moves survive, Event tag lost) · ✗ lost.

- **65 files** — sentinel: **63 full**, 1 partial, 1 lost.

- **Games** = number of games the reference parser read (**3** expected · **>3** a phantom game was injected · **<3** a game was swallowed).

| File | Category | Defect | Spec § | Tier | Good parser | Games | Recov? |
| --- | --- | --- | --- | :---: | --- | :---: | :---: |
| annot_nag-malformed.pgn | annot | Malformed NAG ($ with no digits) | 7.8 | 1 | Recover | 3 | ✓ |
| annot_nag-out-of-range.pgn | annot | NAG above the 0–255 range ($256) | 8.2.4 | 1 | Recover | 3 | ✓ |
| annot_nested-brace.pgn | annot | Nested braces (first } closes; tail leaks into movetext) | 5 | 1 | Recover | 3 | ✓ |
| annot_unbalanced-brace.pgn | annot | Unterminated { comment — legally swallows the rest of the file | 5 | 3 | Reject / spec-swallow | 2 ⚠ | ✗ |
| annot_unbalanced-rav.pgn | annot | Unterminated ( variation (next [Event firewalls it) | 8.2.5 | 2 | Reject/recover | 3 | ✓ |
| composite_engine-export.pgn | composite | LAN moves + 0-0 castling + no move numbers | 8.2.3 | 1 | Recover | 3 | ✓ |
| composite_scraped-site.pgn | composite | Missing Event + ½-½ marker + unpadded Date + missing check sign | 8.1.1/8.2.6 | 1 | Recover | 3 | ✓ |
| composite_truncated-dl.pgn | composite | Full header with extra tags, movetext truncated mid-game, no marker | 8.2.6 | 1 | Recover | 3 | ✓ |
| fen_bad-active-color.pgn | fen | FEN active-color field is 'x' | 16.1.3.2 | 1 | Reject | 3 | ✓ |
| fen_bad-field-count.pgn | fen | FEN with only five fields | 16.1.3 | 1 | Reject | 3 | ✓ |
| fen_illegal-position.pgn | fen | FEN describes an illegal position (no white king) | 16.1 | 1 | Reject | 3 | ✓ |
| fen_move-illegal-from-fen.pgn | fen | Legal FEN but the first movetext move is illegal from it | 8.2 | 1 | Reject | 3 | ✓ |
| fen_rank-not-8.pgn | fen | FEN rank that does not sum to eight squares | 16.1.3.1 | 1 | Reject | 3 | ✓ |
| fen_setup-without-fen.pgn | fen | [SetUp "1"] present but no [FEN] | 9.7 | 1 | Reject/recover | 3 | ✓ |
| lex_embedded-nul.pgn | lexical | Embedded NUL byte (harmless to length-based parsers, fatal to C strings) | 4.1 | 2 | Recover | 3 | ✓ |
| lex_line-over-255.pgn | lexical | A single physical line longer than 255 characters | 4.3 | 2 | Recover | 3 | ✓ |
| lex_nonascii-in-movetext.pgn | lexical | Stray non-ASCII byte as a movetext token | 4.1 | 1 | Reject | 3 | ✓ |
| lex_prose-before-game.pgn | lexical | Free-text prose before the first game ("This is a good game…") — no sanctioned status (not a %-escape); python-chess injects a phantom empty game | 8 | 2 | Recover (skip prose) | 4 ⚠ | ✓ |
| lex_prose-between-games.pgn | lexical | Free-text prose between games, just before the sentinel; python-chess injects a phantom empty game (tokens in the prose can leak into it) | 8 | 2 | Recover (skip prose) | 4 ⚠ | ✓ |
| lex_tab-in-string.pgn | lexical | Literal tab character inside a tag value | 4.2/7.1 | 1 | Recover | 3 | ✓ |
| movenum_off-by-one.pgn | movenum | All move numbers shifted by one | 8.2.2 | 1 | Recover | 3 | ✓ |
| movenum_wrong-sequence.pgn | movenum | Move number jumps (…2… then 5…) | 8.2.2.1 | 1 | Recover | 3 | ✓ |
| san_castle-zeros.pgn | san | Castling written with digit zero (0-0 / 0-0-0) | 8.2.3.3 | 1 | Recover | 3 | ✓ |
| san_ep-suffix.pgn | san | En-passant capture with a non-standard e.p. suffix | 8.2.3.3 | 1 | Recover | 3 | ✓ |
| san_figurine-unicode.pgn | san | Figurine (Unicode) piece glyph in movetext (non-ASCII symbol) | 4.1 | 1 | Reject | 3 | ✓ |
| san_illegal-move.pgn | san | A move the piece cannot legally make (Nd5 from f3) | 8.2 | 1 | Reject | 3 | ✓ |
| san_long-algebraic.pgn | san | Long algebraic notation instead of SAN (e2e4) | 8.2.3 | 1 | Recover | 3 | ✓ |
| san_lowercase-piece.pgn | san | Piece letter in lower case (nf3) | 8.2.3.2 | 1 | Recover | 3 | ✓ |
| san_mate-as-plus.pgn | san | Checkmating move marked + instead of # | 8.2.3.5 | 1 | Accept/recover | 3 | ✓ |
| san_missing-check.pgn | san | Checking move written without the + suffix | 8.2.3.5 | 1 | Accept/recover | 3 | ✓ |
| san_over-disambiguated.pgn | san | Redundant disambiguation when only one piece can move | 8.2.3.4 | 1 | Accept | 3 | ✓ |
| san_pawn-letter.pgn | san | Explicit P piece letter on a pawn move (Pe4) | 8.2.3.2 | 1 | Recover | 3 | ✓ |
| san_promo-illegal-target.pgn | san | Promotion to king (illegal target) | 8.2.3.3 | 1 | Reject | 3 | ✓ |
| san_promo-lowercase.pgn | san | Promotion piece in lower case (e8=q) | 8.2.3.3 | 1 | Recover | 3 | ✓ |
| san_promo-no-equals.pgn | san | Promotion without the = sign (e8Q) | 8.2.3.3 | 1 | Recover | 3 | ✓ |
| san_true-ambiguous.pgn | san | Genuinely ambiguous move with no disambiguation (both knights legal) | 8.2.3.4 | 1 | Reject | 3 | ✓ |
| stress_escaped-line.pgn | stress | %-in-column-1 escape line embedded in movetext | 6 | 1 | Accept (legal) | 3 | ✓ |
| stress_no-move-numbers.pgn | stress | Movetext with all move numbers omitted (legal import) | 8.2.2.1 | 1 | Accept (legal) | 3 | ✓ |
| stress_pin-no-disambig.pgn | stress | Bare Ne2 correct because the other knight is pinned | 8.2.3.4 | 1 | Accept (legal) | 3 | ✓ |
| stress_semicolon-comment.pgn | stress | ; rest-of-line comment in movetext (legal but rarely handled) | 5 | 1 | Accept (legal) | 3 | ✓ |
| stress_superfluous-numbers.pgn | stress | Redundant black move-number indications everywhere (legal) | 8.2.2.1 | 1 | Accept (legal) | 3 | ✓ |
| tag_date-month-13.pgn | tag | Impossible Date (month 13, day 40) | 8.1.1.3 | 1 | Recover | 3 | ✓ |
| tag_date-slashes.pgn | tag | Date uses slashes instead of periods | 8.1.1.3 | 1 | Recover | 3 | ✓ |
| tag_date-unpadded.pgn | tag | Date not in fixed 10-char YYYY.MM.DD form | 8.1.1.3 | 1 | Recover | 3 | ✓ |
| tag_duplicate.pgn | tag | Same tag name (Event) appears twice | 8.1 | 1 | Recover | 3 | ✓ |
| tag_elo-noninteger.pgn | tag | WhiteElo is not an integer | 9.1.2 | 1 | Recover | 3 | ✓ |
| tag_lowercase-name.pgn | tag | Tag name not capitalised (tag names are case-sensitive) | 8.1 | 1 | Recover | 3 | ✓ |
| tag_missing-event.pgn | tag | Mandatory STR Event tag absent | 8.1.1 | 1 | Reject/warn | 3 | ✓ |
| tag_missing-result-tag.pgn | tag | STR Result tag absent (marker still present) | 8.1.1 | 1 | Recover | 3 | ✓ |
| tag_no-blank-line.pgn | tag | No blank line separating tag section from movetext | 8.1.1 | 1 | Recover | 3 | ✓ |
| tag_result-illegal-value.pgn | tag | Result tag value not one of the four legal tokens | 8.1.1.7 | 1 | Reject | 3 | ✓ |
| tag_single-quotes.pgn | tag | Tag value delimited by apostrophes, not quotes | 7.1 | 1 | Reject | 3 | ✓ |
| tag_str-out-of-order.pgn | tag | Result tag before Event (import-legal, breaks strict) | 8.1.1 | 1 | Accept | 3 | ✓ |
| tag_unclosed-bracket.pgn | tag | Event tag pair missing its closing bracket | 8.1 | 2 | Reject | 3 | ✓ |
| tag_unescaped-backslash.pgn | tag | Literal backslash inside a tag value (should be \\) | 7.1 | 1 | Reject/recover | 3 | ✓ |
| tag_unescaped-quote.pgn | tag | Literal double-quote inside a tag value (should be \") | 7.1 | 1 | Reject/recover | 3 | ✓ |
| tag_unquoted-value.pgn | tag | Tag value not a quoted string | 7.1 | 1 | Reject | 3 | ✓ |
| tag_value-over-255.pgn | tag | Tag value exceeds the 255-character limit | 7.1 | 1 | Recover | 3 | ✓ |
| term_alt-draw-token.pgn | term | Non-standard draw token (bare 1/2) | 8.2.6 | 1 | Recover | 3 | ✓ |
| term_games-no-blankline.pgn | term | No blank line between two games (drops next game's Event tag) | 8.1.1 | 2 | Recover | 3 | ~ |
| term_letter-O.pgn | term | Result token uses letter O instead of digit zero (1-O) | 8.2.6 | 1 | Recover | 3 | ✓ |
| term_marker-tag-mismatch.pgn | term | Movetext marker 1-0 contradicts [Result "0-1"] | 8.2.6 | 1 | Reject/warn | 3 | ✓ |
| term_missing-marker.pgn | term | Game ends with no termination marker | 8.2.6 | 1 | Recover | 3 | ✓ |
| term_truncated-midmove.pgn | term | Movetext cut off mid-token, no marker | 8.2 | 1 | Recover | 3 | ✓ |
| term_unicode-draw.pgn | term | Draw marker as the Unicode ½-½ | 8.2.6 | 1 | Recover | 3 | ✓ |
