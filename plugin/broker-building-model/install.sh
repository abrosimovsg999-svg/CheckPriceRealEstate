#!/usr/bin/env bash
# Copies the building-model skill where Codex and Claude Code look for user skills.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)/plugins/building-model/skills/building-model"
[ -f "$SRC/SKILL.md" ] || { echo "SKILL.md not found next to install.sh"; exit 1; }
for DEST in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
  mkdir -p "$DEST"
  rm -rf "$DEST/building-model"
  cp -R "$SRC" "$DEST/building-model"
  echo "installed: $DEST/building-model"
done
echo "Codex: run /skills or type \$building-model.  Claude Code: the skill is picked up automatically (or use the plugin, see README)."
