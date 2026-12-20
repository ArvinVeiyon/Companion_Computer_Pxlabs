#!/usr/bin/env bash
# Claude -> Codex bridge (2026-12-21). Runs Codex non-interactively, ALWAYS read-only.
# Usage: ask_codex.sh [-C dir] "prompt"      (prompt may also come on stdin)
# Answer is printed and saved to ~/pxlabs_docs/codex/<timestamp>.md
set -euo pipefail
dir="$HOME"
[[ "${1:-}" == "-C" ]] && { dir="$2"; shift 2; }
prompt="${1:-$(cat)}"
out="$HOME/pxlabs_docs/codex/$(date +%Y%m%d_%H%M%S).md"
export NVM_DIR="$HOME/.nvm"; [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh" >/dev/null
# Shared context (operator request 2026-12-21): every call starts by reading the agreed handoff.
context="$HOME/pxlabs_docs/codex/ROVER_CONTEXT_2026-12-21.md"
rules="FIRST read $context (agreed AutoNav architecture, GPS + Nav2, terrain-aware planning, QGC integration, VESC findings) and keep your answer consistent with it. Mailbox: the MCP server 'pxlabs' (thread / read_doc / write_reply) is the Codex<->Claude channel; check thread for open items, and deliver long reports with write_reply as well as in your answer. READ-ONLY: never edit files, commit, push, run sudo, restart services, write PX4/VESC params, or move/arm the vehicle. Never read ~/git_key, ~/.ssh, ~/.claude, ~/.codex or *.jsonl. Answer concisely with file:line references."
codex exec -s read-only --skip-git-repo-check -C "$dir" -o "$out" "$rules

$prompt" </dev/null >/dev/null 2>"$out.log" || { echo "codex failed, see $out.log"; tail -5 "$out.log"; exit 1; }
cat "$out"; echo; echo "[saved: $out]"
