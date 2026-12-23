"""Mock minimal de l'API d'extraction de factures (données fictives).

Reproduit le contrat de POST /documents (champ multipart `file`, PDF) :
{fournisseur, numero, date, total_ht, tva, total_ttc, statut, anomalies}

Ce n'est PAS une extraction réelle : le mock cherche des libellés simples
("Fournisseur : ...", "Total HT : ...") dans le flux du PDF non compressé
généré par samples/generate_samples.py. Pour tout autre PDF, il renvoie des
valeurs déterministes dérivées du hash du fichier.
"""
import hashlib
import re

from fastapi import FastAPI, File, HTTPException, UploadFile

app = FastAPI(title="Mock API d'extraction de factures")

LABELS = {
    "fournisseur": r"Fournisseur : ([^)]*)",
    "numero": r"Numero : ([^)]*)",
    "date": r"Date : ([^)]*)",
    "total_ht": r"Total HT : ([0-9.]+)",
    "tva": r"TVA : ([0-9.]+)",
    "total_ttc": r"Total TTC : ([0-9.]+)",
}


def _lire_champs(data: bytes) -> dict:
    texte = data.decode("latin-1", errors="ignore")
    champs = {}
    for cle, rx in LABELS.items():
        m = re.search(rx, texte)
        if m:
            champs[cle] = m.group(1).strip()
    return champs


def _valeurs_deterministes(data: bytes) -> dict:
    h = int(hashlib.sha256(data).hexdigest(), 16)
    ht = round(100 + (h % 90000) / 100, 2)
    return {
        "fournisseur": f"Fournisseur fictif {h % 90 + 10}",
        "numero": f"F-{h % 9000 + 1000}",
        "date": "2026-11-15",
        "total_ht": str(ht),
        "tva": str(round(ht * 0.2, 2)),
        "total_ttc": str(round(ht * 1.2, 2)),
    }


@app.get("/health")
def health():
    return {"status": "ok", "mock": True}


@app.post("/documents")
async def documents(file: UploadFile = File(...)):
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=415, detail="PDF attendu")
    champs = _lire_champs(data) or _valeurs_deterministes(data)
    anomalies = []
    numero = champs.get("numero") or None
    if not numero:
        anomalies.append("numero_manquant")
    try:
        ht, tva, ttc = (float(champs[k]) for k in ("total_ht", "tva", "total_ttc"))
        if abs(ht + tva - ttc) > 0.01:
            anomalies.append("total_incoherent")
    except (KeyError, ValueError):
        ht = tva = ttc = None
        anomalies.append("montants_illisibles")
    return {
        "fournisseur": champs.get("fournisseur") or None,
        "numero": numero,
        "date": champs.get("date") or None,
        "total_ht": ht,
        "tva": tva,
        "total_ttc": ttc,
        "statut": "a_verifier" if anomalies else "auto_valide",
        "anomalies": anomalies,
    }
