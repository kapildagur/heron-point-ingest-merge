#!/usr/bin/env bash
# Renders every PlantUML source under docs/diagrams to SVG with a pinned image, so each machine
# produces the same bytes.
set -euo pipefail

IMAGE="plantuml/plantuml:1.2025.4"
cd "$(dirname "$0")/.."

shopt -s nullglob
sources=(docs/diagrams/[a-z]*-*.puml)
if [ "${#sources[@]}" -eq 0 ]; then
  echo "No diagram sources found."
  exit 0
fi

# The container user has no home directory, so Java is told to use /tmp for its caches.
docker run --rm --user "$(id -u):$(id -g)" -e JAVA_TOOL_OPTIONS=-Duser.home=/tmp -v "$PWD:/work" -w /work "$IMAGE" \
  -tsvg -nometadata "${sources[@]}"
