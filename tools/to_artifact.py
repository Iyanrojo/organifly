#!/usr/bin/env python3
"""Genera la versión para el artefacto de Claude a partir de app/index.html (el repositorio es la fuente).

Uso:  python3 tools/to_artifact.py SALIDA.html

Quita la cabecera de la web (Firebase, adapter.js): dentro de Claude, window.claude ya existe.
Los datos personales no están en el código: el artefacto los lee de su base de datos (settings/…).
"""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
s = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
i = s.find("<title>")
if i < 0: sys.exit("no encuentro <title>")
s = s[i:]
s = re.sub(r"\s*</body>\s*</html>\s*$", "\n", s)
s = s.replace("<title>Organifly</title>", "<title>ORGANIFLY</title>", 1)
if len(sys.argv) != 2: sys.exit(__doc__)
pathlib.Path(sys.argv[1]).write_text(s, encoding="utf-8")
print("artefacto:", sys.argv[1], len(s) // 1024, "KB")
