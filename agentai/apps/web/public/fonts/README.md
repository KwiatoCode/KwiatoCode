# AgentAI Math

Local subset of STIX Two Math v2.13, renamed **AgentAI Math**. Copyright and licence metadata are preserved inside the font. Distributed under SIL Open Font License 1.1; see OFL-STIX.txt.

Upstream: https://github.com/stipub/stixfonts/tree/v2.13
Original: https://raw.githubusercontent.com/stipub/stixfonts/v2.13/fonts/static_ttf/STIXTwoMath-Regular.ttf
Original SHA256: 2e0331951fd61efb60e4247db7e1b6b7f516f224987d6290c1d45437809a0977
Subset SHA256: 120dcba7870a681dbd1e5e774fc0d70416c8923ec01cca4fd69616ef20d7419f

Rebuild with `python scripts/subset-math-font.py path/to/STIXTwoMath-Regular.ttf` from the repository root. Requires fontTools only for rebuilding; normal application builds use the checked-in font. The script retains the MATH table and related assembly glyphs. It also regenerates the identical embedded font in `apps/web/src/lib/editions/math-font.ts` for self-contained HTML/PDF. No external font requests are required at runtime.