#!/bin/bash
# Build the ПИК.ИИ kit into dist/ and, with --publish, release it on GitHub: tools/release.sh VERSION [--publish]
# Needs leodoc-core (~/Repo/leodoc) and python3. Every file in the ZIP is regenerated from this repository.
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?usage: tools/release.sh VERSION [--publish]}
py="/opt/homebrew/bin/python3 -I"
out="dist/pikii-$version"; rm -rf "$out"; mkdir -p "$out"

# 1. Template from the generic event file; the sample deck points at it.
sha=$($py tools/make_template.py "$out/pikii-template.potx" kit/event.json | grep -o '"sha256": "[0-9a-f]*"' | grep -o '[0-9a-f]\{64\}')
sed -i '' "s/template_sha256: [0-9a-f]\{64\}/template_sha256: $sha/" kit/slides.leodoc.md
# 2. Sample slides (images relinked if they changed) and the brand book.
$py tools/import_asset.py kit/slides.leodoc.md kit/assets/example-chart.svg kit/assets/example-project.png >/dev/null
$py tools/export.py kit/slides.leodoc.md "$out/pikii-slides" pptx pdf
# Brand book: a deck with its own cover; its pages are drawn from tokens.json.
$py tools/brandbook_panels.py brand/assets >/dev/null
$py tools/import_asset.py brand/brandbook.leodoc.md brand/assets/p_*.png >/dev/null
bsha=$($py tools/make_template.py dist/brandbook-template.potx brand/brandbook-event.json | grep -o '[0-9a-f]\{64\}' | head -1)
sed -i '' "s/template_sha256: [0-9a-f]\{64\}/template_sha256: $bsha/" brand/brandbook.leodoc.md
$py tools/export.py brand/brandbook.leodoc.md "$out/pikii-brandbook" pdf pptx
uv run -q tools/pikii.py check "$out/pikii-brandbook.pptx" "$out/pikii-brandbook.pdf" >/dev/null || { echo 'brand book design check failed'; exit 1; }
# 3. The design check must be clean.
uv run -q tools/pikii.py check "$out/pikii-slides.pptx" "$out/pikii-slides.pdf" >/dev/null || { echo 'design check failed'; exit 1; }
# 4. Instructions and sources people need beside the files.
cp kit/README.md kit/SKILL.md kit/example_python_pptx.py kit/event.json kit/photo-placeholder.png brand/tokens.json brand/pik-logo.png tools/pikii.py tools/check_design.py "$out/"
(cd dist && rm -f "pikii-$version.zip" && zip -qr "pikii-$version.zip" "pikii-$version")
echo "built dist/pikii-$version.zip"

if [ "${2:-}" = "--publish" ]; then
  gh release create "v$version" "dist/pikii-$version.zip" "$out/pikii-brandbook.pdf" \
    --title "ПИК.ИИ $version" --notes "Шаблон PowerPoint, образцы слайдов, брендбук, инструкция для ИИ (SKILL.md). Распакуйте ZIP и начните с README.md."
fi
