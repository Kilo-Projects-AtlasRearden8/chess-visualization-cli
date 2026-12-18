Problem: Chess beginners and intermediate players repeatedly miss tactics because their board sight is weak: they cannot instantly name a square's color, its algebraic coordinate, or which squares a piece can legally move to without recalculating every time. For example, after 1.e4 e5 2.Nf3, a player wonders whether the knight on f3 controls g5 and h4, or whether d4 is a light or dark square, slowing calculation and causing blunders like hanging the knight to ...Nxe4 followed by ...d5.

Who: Adult beginner and club-level chess players (roughly 800–1600 rating) who study tactics and openings on physical boards or free apps, including Dylan Asdale's readers and healthcare-worker hobbyists who want low-energy, ADHD-friendly drills they can run offline in a terminal.

Today: They cope by staring at diagrams, manually counting ranks and files, or using apps that hide the board behind move lists and engine evals; it hurts because slow, uncertain board sight delays calculation, breaks focus during timed games, and makes tactic drills feel like memorization rather than pattern recognition.

Alternatives: Lichess analysis board (powerful but web-only, shows coordinates only when toggled, and requires internet); Chess.com board vision trainer (gamified but paywalled, account-gated, and not local). Neither offers a tiny offline CLI that drills square colors, coordinates, and legal mobility from a FEN without accounts or network.

Why this wins: A local-first Python CLI needs no account, no internet, and no GUI: given any FEN it prints the board, names each square's color and coordinate, and lists every piece's legal destination squares, so drills build instant board sight and store progress in a local JSON file.

VERDICT: BUILD
