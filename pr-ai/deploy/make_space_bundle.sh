#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:?usage: make_space_bundle.sh <empty output dir>}"
mkdir -p "$out"
cp -r "$src/app" "$src/knowledge" "$src/space_app.py" "$out/"
find "$out" -name __pycache__ -prune -exec rm -rf {} +
cat > "$out/requirements.txt" <<'REQ'
fastapi>=0.115
uvicorn[standard]>=0.30
fastembed>=0.4
numpy>=1.26
httpx>=0.27
REQ
cat > "$out/README.md" <<'YAML'
---
title: Pr.AI
emoji: 🤖
colorFrom: green
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
app_file: space_app.py
pinned: false
---

Pr.AI is a small RAG assistant that answers questions about Pradnya. Source: github.com/Pradz7/Portofolio (pr-ai).
YAML
echo "bundle ready in $out"
