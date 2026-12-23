#!/usr/bin/env python3
"""Validation statique d'un export de workflow n8n (aucune exécution n8n).

Usage : python3 scripts/check_workflow.py [workflows/factures-mail-vers-tableur.json]
Code de sortie : 0 si tout est valide, 1 sinon.
"""
import json
import re
import sys
from pathlib import Path

DEFAULT = Path(__file__).resolve().parent.parent / "workflows" / "factures-mail-vers-tableur.json"
TYPE_RE = re.compile(r"^(n8n-nodes-base|@n8n/n8n-nodes-langchain)\.[A-Za-z0-9]+$")
# Motifs de secrets courants (liste non exhaustive).
SECRET_PATTERNS = [
    (re.compile(r"hooks\.slack\.com/services/[A-Za-z0-9/]+"), "URL de webhook Slack en dur"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]+"), "jeton Slack"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"), "clé API de type sk-..."),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}"), "clé API Google"),
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{16,}"), "jeton Bearer en dur"),
    (re.compile(r"://[^/\s:@]+:[^/\s:@]+@"), "identifiants dans une URL"),
]
SECRET_KEYS = re.compile(r"(?i)(password|passwd|secret|api[_-]?key|token|authorization)")


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")
    else:
        yield path, obj


def check(wf):
    errs, warns = [], []
    for key in ("nodes", "connections", "settings"):
        if key not in wf:
            errs.append(f"clé racine manquante : {key}")
    if errs:
        return errs, warns
    nodes = wf["nodes"]
    names, ids = set(), set()
    for n in nodes:
        for k in ("id", "name", "type", "typeVersion", "position", "parameters"):
            if k not in n:
                errs.append(f"nœud {n.get('name', '?')} : champ manquant {k}")
        name = n.get("name")
        if name in names:
            errs.append(f"nom de nœud en double : {name}")
        names.add(name)
        if n.get("id") in ids:
            errs.append(f"id de nœud en double : {n.get('id')}")
        ids.add(n.get("id"))
        if not TYPE_RE.match(n.get("type", "")):
            errs.append(f"type de nœud non plausible : {name} -> {n.get('type')}")
        pos = n.get("position")
        if not (isinstance(pos, list) and len(pos) == 2 and all(isinstance(x, (int, float)) for x in pos)):
            errs.append(f"position invalide : {name}")
        # credentials : référence {id, name} uniquement
        for ctype, ref in (n.get("credentials") or {}).items():
            if set(ref) - {"id", "name"}:
                errs.append(f"{name} : credential {ctype} contient autre chose que id/name")
    # connexions
    incoming = {n: 0 for n in names}
    for src, outs in wf["connections"].items():
        if src not in names:
            errs.append(f"connexion depuis un nœud inexistant : {src}")
        for typ, branches in outs.items():
            if typ != "main":
                warns.append(f"type de sortie inhabituel : {src}.{typ}")
            for branch in branches:
                for link in branch:
                    tgt = link.get("node")
                    if tgt not in names:
                        errs.append(f"{src} pointe vers un nœud inexistant : {tgt}")
                    else:
                        incoming[tgt] += 1
    # nœuds actifs non reliés (hors déclencheurs, notes, désactivés)
    by_name = {n["name"]: n for n in nodes}
    for name, cnt in incoming.items():
        n = by_name[name]
        t = n["type"]
        if cnt == 0 and not n.get("disabled") and not t.endswith(("Trigger", "stickyNote", "emailReadImap")):
            errs.append(f"nœud actif sans entrée : {name}")
    # exigences propres à la démo
    types = [n["type"] for n in nodes]
    if "n8n-nodes-base.emailReadImap" not in types:
        errs.append("déclencheur IMAP absent")
    if "n8n-nodes-base.errorTrigger" not in types:
        errs.append("Error Trigger absent")
    if "n8n-nodes-base.stickyNote" not in types:
        errs.append("aucune sticky note")
    if "$env.EXTRACTION_API_URL" not in json.dumps(wf):
        errs.append("EXTRACTION_API_URL non utilisée")
    for n in nodes:
        if "alerte" in n["name"].lower() and not n.get("disabled"):
            errs.append(f"nœud d'alerte non désactivé par défaut : {n['name']}")
    # secrets
    for path, val in walk([n.get("parameters", {}) for n in nodes]):
        if isinstance(val, str):
            for rx, label in SECRET_PATTERNS:
                if rx.search(val):
                    errs.append(f"secret probable ({label}) à {path}")
        last = path.rsplit(".", 1)[-1]
        if SECRET_KEYS.search(last) and isinstance(val, str) and val and not val.startswith("="):
            errs.append(f"valeur en dur pour une clé sensible à {path}")
    return errs, warns


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    try:
        wf = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:  # JSON invalide
        print(f"ERREUR : JSON illisible ({e})")
        return 1
    errs, warns = check(wf)
    n = len(wf.get("nodes", []))
    conns = sum(len(b) for o in wf.get("connections", {}).values() for br in o.values() for b in br)
    for w in warns:
        print("AVERTISSEMENT :", w)
    for e in errs:
        print("ERREUR :", e)
    if errs:
        print(f"{len(errs)} erreur(s).")
        return 1
    print(f"OK : {n} nœuds, {conns} connexions, aucun secret détecté ({p.name}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
