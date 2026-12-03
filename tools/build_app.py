#!/usr/bin/env python3
"""Vuelca el artefacto de Claude (un solo HTML) en app/index.html.

Uso:  python3 tools/build_app.py RUTA/artefacto.html

- Sustituye la cabecera del artefacto por la de la web (Firebase + adapter.js).
- Quita los datos personales escritos en el código: datos de facturación, equipo,
  id del calendario de la academia y el logo. En la web se leen de la base de datos
  de cada persona (settings/invoicing, settings/team, settings/finance).
- Se para si después quedan patrones de datos personales (NIF, IBAN, correos, teléfonos, ids de calendario).
"""
import re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = '''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex">
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-app-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-auth-compat.js"></script>
<script src="https://www.gstatic.com/firebasejs/10.12.2/firebase-firestore-compat.js"></script>
<script src="../firebase-config.js"></script>
<script src="adapter.js"></script>
<link rel="stylesheet" href="adapter.css">
'''
INVOICING = '''// Datos de facturación: cada persona los guarda en settings/invoicing ({issuer, payers, logo}); aquí solo hay ejemplos.
let ISSUER = [["Nombre","Tu nombre y apellidos"],["NIF","00000000X"],["Dirección","Calle Ejemplo 1","39000 Ciudad"],["Email","tu@email.com"],["Teléfono","+34 600 000 000"],["IBAN"," ES00 0000 0000 0000 0000 0000"]];
let PAYERS = {
  nv: {label:"Cliente (con IVA)", title:"FACTURA", layout:"nv", client:{name:"Cliente S.L.", idLabel:"CIF", id:"B00000000", address:"Calle Cliente 1,\\nCiudad"}, ivaPct:21, irpfPct:15, defaultDesc:"Servicios profesionales"},
  db5: {label:"Academia (por horas)", title:"FACTURA", layout:"db5", client:{name:"Academia Ejemplo", idLabel:"CIF", id:"B00000000", address:"Calle Academia 2,\\nCiudad"}, ivaPct:0, irpfPct:15},
  ing: {label:"Clases particulares", title:"FACTURA", layout:"ing", client:{name:"Empresa Ejemplo", idLabel:"CIF", id:"B00000000", address:"Calle Empresa 3\\nCiudad"}, ivaPct:0, irpfPct:15}
};
let INV_LOGO = null;
'''
LISTENERS = '''  db.doc("settings/invoicing").onSnapshot(d => { const x = d.exists ? d.data() : null; if (!x) return; if (Array.isArray(x.issuer)) ISSUER = x.issuer.map(r => Array.isArray(r) ? r : [r.k, r.v, r.v2].filter(v => v != null && v !== "")); if (x.payers) PAYERS = x.payers; if (x.logo) INV_LOGO = x.logo; if (view === "facturas") renderList(); }, () => {});
  db.doc("settings/team").onSnapshot(d => { const x = d.exists ? d.data() : null; TEAM = (x && Array.isArray(x.members)) ? x.members.map(t => Array.isArray(t) ? t : [t.name, t.color || "violet", t.role || ""]) : []; WHO_OPTS = TEAM.length ? [...TEAM.map(t => t[0]), "Todo el equipo"] : []; $("team").previousElementSibling.hidden = !TEAM.length; renderSide(); }, () => {});
'''

def sub(s, old, new, count=1, regex=False):
    n = len(re.findall(old, s)) if regex else s.count(old)
    if n != count:
        sys.exit(f"[build] esperaba {count} coincidencia(s) y hay {n}: {old[:80]!r}")
    return re.sub(old, new, s) if regex else s.replace(old, new)

def build(src):
    s = pathlib.Path(src).read_text(encoding="utf-8")
    # 1. Cabecera: quitar el esqueleto del artefacto y empezar en <title>
    i = s.find("<title>")
    if i < 0: sys.exit("[build] no encuentro <title>")
    s = HEAD + "\n" + s[i:]
    s = re.sub(r"<title>[^<]*</title>", "<title>Organifly</title>", s, count=1)
    s = re.sub(r"\s*</body>\s*</html>\s*$", "", s)
    if not s.rstrip().endswith("</html>"): s = s.rstrip() + "\n</body>\n</html>\n"
    # 2. Facturación
    s = sub(s, r"(?s)const ISSUER = \[.*?\n\};\n", lambda m: INVOICING, regex=True)
    s = sub(s, 'im.setAttribute("href","assets/logo-iyanrojo.png")', 'im.setAttribute("href",INV_LOGO || "")')
    s = sub(s, 'if (!pdfLogo){ const r = await fetch("assets/logo-iyanrojo.png"); pdfLogo = "data:image/png;base64," + toB64(await r.arrayBuffer()); }', 'if (!pdfLogo && INV_LOGO){ pdfLogo = INV_LOGO; }')
    s = sub(s, 'else if (o.k === "img"){ doc.addImage(pdfLogo,', 'else if (o.k === "img"){ if (pdfLogo) doc.addImage(pdfLogo,')
    s = sub(s, 'else if (o.k === "img"){ const im = document.createElementNS(NS,"image");', 'else if (o.k === "img"){ if (!INV_LOGO) continue; const im = document.createElementNS(NS,"image");')
    # 3. Equipo
    s = sub(s, r'const TEAM = \[\[.*?\]\];\n', 'let TEAM = []; // settings/team.members: [["Nombre","color","rol"], …]\n', regex=True)
    s = sub(s, r'const WHO_OPTS = \[.*?\];\n', 'let WHO_OPTS = [];\n', regex=True)
    s = sub(s, 'const who = ["Alfonso","Mateo","Todo el equipo"].includes(a.who) ? a.who : null;', 'const who = WHO_OPTS.includes(a.who) ? a.who : null;')
    s = sub(s, r'"w:Alfonso":\[[^\]]*\], "w:Mateo":\[[^\]]*\],\s*', '', regex=True)
    s = sub(s, r'Eres el asistente de Iyán \(producción audiovisual\) en la Asociación Nueva Vida \(Santander\)\. Equipo: [^\n`]*?\n',
            'Eres el asistente de una persona que trabaja en equipo. ${TEAM.length ? "Equipo: " + TEAM.map(t => t[0] + " (" + t[2] + ")").join(", ") + "." : ""}\n', regex=True)
    s = sub(s, r'"who":"Iyán \| Alfonso \| Mateo \| Todo el equipo \| otra persona"', '"who":"${[...WHO_OPTS, "yo", "otra persona"].join(" | ")}"', regex=True)
    # 4. Calendario de la academia
    s = sub(s, r'const DB5_CAL = "[^"]*";', 'let DB5_CAL = ""; // id del calendario de la academia: settings/finance.db5Calendar', regex=True)
    s = sub(s, 'db.doc("settings/finance").onSnapshot(d => { finSettings = d.exists ? {...d.data()} : {};', 'db.doc("settings/finance").onSnapshot(d => { finSettings = d.exists ? {...d.data()} : {}; DB5_CAL = finSettings.db5Calendar || "";')
    s = sub(s, '  mtcol = db.collection("meetings");\n', LISTENERS + '  mtcol = db.collection("meetings");\n')
    # 5. Deberes enviados: no filtrar por la dirección de una persona concreta
    s = sub(s, '.filter(m => /iyanrojo/i.test(m.sender || "") &&', '.filter(m => (!(m.labelIds || []).length || (m.labelIds || []).includes("SENT")) &&')
    # 6. Comprobación final: nada que parezca un dato personal
    bad = [(r"\b\d{8}[A-HJ-NP-TV-Z]\b", "NIF"), (r"\bES\d{2}(?:\s?\d{4}){5}\b", "IBAN"),
           (r"[\w.+-]+@(?:gmail|hotmail|yahoo|outlook)\.[a-z.]+", "correo personal"), (r"@group\.calendar\.google\.com", "id de calendario"),
           (r"\+34\s?[6-9]\d{8}\b", "teléfono"), (r"\bB\d{8}\b(?<!B00000000)", "CIF")]
    for pat, what in bad:
        for m in re.finditer(pat, s):
            if m.group(0) in ("00000000X", "B00000000") or re.fullmatch(r"ES[0 ]+", m.group(0)): continue
            line = s.count("\n", 0, m.start()) + 1
            sys.exit(f"[build] posible {what} en la línea {line}: revisa antes de publicar")
    out = ROOT / "app" / "index.html"
    out.write_text(s, encoding="utf-8")
    print(f"[build] {out.relative_to(ROOT)} · {len(s)//1024} KB")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    build(sys.argv[1])
