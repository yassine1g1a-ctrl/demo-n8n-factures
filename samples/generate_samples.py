#!/usr/bin/env python3
"""Génère 3 PDF de factures fictives (reportlab). Usage : python3 samples/generate_samples.py"""
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent
FACTURES = [
    ("facture_01_ok.pdf", "Atelier Exemple SARL", "FA-2026-0101", "2026-11-03", "1200.00", "240.00", "1440.00"),
    ("facture_02_total_incoherent.pdf", "Papeterie Fictive SAS", "PF-88231", "2026-11-10", "350.00", "70.00", "430.00"),
    ("facture_03_sans_numero.pdf", "Cafe Imaginaire", "", "2026-11-12", "84.50", "16.90", "101.40"),
]

for nom, four, num, date, ht, tva, ttc in FACTURES:
    # pageCompression=0 : le texte reste lisible dans le flux (nécessaire au mock).
    c = canvas.Canvas(str(OUT / nom), pagesize=A4, pageCompression=0)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(60, 780, "FACTURE (donnees fictives)")
    c.setFont("Helvetica", 11)
    lignes = [f"Fournisseur : {four}", f"Numero : {num}", f"Date : {date}",
              f"Total HT : {ht}", f"TVA : {tva}", f"Total TTC : {ttc}"]
    y = 740
    for ligne in lignes:
        c.drawString(60, y, ligne)
        y -= 22
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(60, 60, "Document genere pour une demonstration. Aucune societe reelle.")
    c.save()
    print("ecrit", nom)
