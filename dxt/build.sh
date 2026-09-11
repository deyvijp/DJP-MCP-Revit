#!/usr/bin/env bash
# Empaqueta el DXT para distribución a Claude Desktop.
# Requiere: zip (suele venir con WSL/Ubuntu).

set -euo pipefail

cd "$(dirname "$0")"

VERSION=$(grep -oE '"version":\s*"[^"]+"' manifest.json | head -1 | sed -E 's/.*"([^"]+)"$/\1/')
OUT="djp-revit-${VERSION}.dxt"

# Validación mínima del manifest.
python3 -c "import json; json.load(open('manifest.json'))" \
  || { echo "ERROR: manifest.json no es JSON válido."; exit 1; }

# Quitar build anterior si existe.
rm -f "${OUT}" djp-revit.dxt

# Empaquetar. Incluir manifest + icono (si existe) + launcher si hubiese.
FILES=(manifest.json)
[[ -f icon.png ]] && FILES+=(icon.png)

zip -r "${OUT}" "${FILES[@]}" >/dev/null
cp "${OUT}" djp-revit.dxt

echo "✓ Built: ${OUT} ($(stat -c%s "${OUT}") bytes)"
echo "  Alias: djp-revit.dxt"
echo ""
echo "Install: doble-click en Windows, o arrastrar a Claude Desktop."
