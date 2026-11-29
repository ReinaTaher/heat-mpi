# CLAUDE.md / AGENTS.md -- logging rules (required by the course, Section 12)

For every interaction in this repository:
1. Append an entry to `llm_log/LOG.md` containing: date and time, team member,
   tool and model, the user's prompt (verbatim), your full response, and every
   file you created or modified (with line ranges).
2. Never edit or delete existing entries in `llm_log/`.
3. Commit the log update together with any code changes.

Automatic capture (Claude Code): `.claude/settings.json` has hooks that
- append every prompt verbatim to `llm_log/prompts.log` (UserPromptSubmit), and
- copy the full raw session transcript to `llm_log/transcripts/<session>.jsonl` (Stop).
Team members using other tools (ChatGPT, Copilot, ...) must export the full
conversation into `llm_log/` themselves.

# Project
Parallel 2D heat diffusion with MPI over Tailscale (ESIB, Parallel Programming).
- C++17, build with `make` (or CMake), always `-O2 -ffp-contract=off`.
- Serial version (`--decomp serial`) is the reference; every parallel output must be bit-for-bit identical (`cmp`).
- Field file: (N+1)x(N+1) raw little-endian doubles, row-major, row j = y_j, i fastest, no header.
- Stdout: one `key=value` summary line.
