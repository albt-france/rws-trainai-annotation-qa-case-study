"""Worked annotation sample: 20 constructed French items judged with docs/annotation_guidelines.md (v2 rules).

The items are written for this case study (none comes from the Aya dataset) and contain no person names.
Writes data/annotation_sample.csv and docs/annotation_sample.md.

    python src/annotation_sample.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

PAIRWISE = [
    ("P01", "Combien de départements compte la France métropolitaine ?",
     "La France métropolitaine compte 96 départements.",
     "Il y a 101 départements en France métropolitaine.",
     "A", 5, "B gives the total including overseas departments (101), not the metropolitan figure (96)."),
    ("P02", "Comment dit-on « deadline » dans un courriel professionnel ?",
     "On peut dire « date limite » ou « échéance » : « Merci de m'envoyer le dossier avant l'échéance du 15 mars. »",
     "On dit « deadline », tout le monde comprend : « Envoie-moi ça avant la deadline. »",
     "A", 5, "B keeps the anglicism the user wants to avoid and uses 'tu' in a professional email."),
    ("P03", "Donne-moi une recette simple de vinaigrette.",
     "Mélangez une cuillère à soupe de moutarde, une de vinaigre, du sel et du poivre, puis ajoutez trois cuillères d'huile en fouettant.",
     "Mélangez une cuillère à soupe de moutarde, une de vinaigre, du sel et",
     "A", 5, "B is cut off before the oil, so the recipe cannot be followed."),
    ("P04", "À quelle température l'eau bout-elle au niveau de la mer ?",
     "À 100 °C, sous une pression d'une atmosphère.",
     "À 100 °C au niveau de la mer ; en altitude, elle bout à une température plus basse, car la pression est plus faible.",
     "B", 3, "Both are correct; B adds useful context without error. A real trade-off with A's brevity, hence confidence 3."),
    ("P05", "Quels sont les trois états de l'eau ?",
     "Solide (la glace), liquide et gazeux (la vapeur d'eau).",
     "Liquide, gazeux et plasma.",
     "A", 5, "B leaves out the solid state and adds plasma, which is not one of the three everyday states of water."),
    ("P06", "Rédige un message pour expliquer à un client que sa commande est en retard.",
     "Bonjour, votre commande a pris du retard en raison d'une rupture de stock chez notre fournisseur. Nous vous prions de nous en excuser ; elle vous sera livrée sous cinq jours ouvrés.",
     "Salut ! Ta commande est en retard, le fournisseur a eu un souci, ça arrive !",
     "A", 5, "B uses a familiar register ('Salut', 'tu') for a customer and gives no new delivery date."),
    ("P07", "Comment faire une capture d'écran d'une zone sous Windows 11 ?",
     "Appuyez sur Windows + Maj + S, sélectionnez la zone, puis collez l'image avec Ctrl + V.",
     "Collez l'image avec Ctrl + V, puis appuyez sur Windows + Maj + S et sélectionnez la zone.",
     "A", 5, "Same content, but B gives the steps in the wrong order: there is nothing to paste yet."),
    ("P08", "À quelle date a eu lieu la prise de la Bastille ?",
     "La prise de la Bastille a eu lieu le 4 août 1789.",
     "Elle a eu lieu le 14 juillet 1789. C'est un évènement super important, genre le début de la Révolution.",
     "B", 4, "Edge case: A has the wrong date (4 August is the abolition of privileges); B is correct but too familiar. A correct fact beats register."),
]

COUNTING = [
    ("C01", "Voici trois conseils pour mieux dormir : 1. Couchez-vous à heure fixe. 2. Évitez les écrans le soir. 3. Gardez la chambre fraîche.",
     3, "The opening line ends with a colon and only introduces the list: not counted under v2 (v1 would give 4). Each list item counts once."),
    ("C02", "Le musée ouvre à 9 h. Il ferme à 18 h, sauf le mardi. Le billet coûte 12 €.",
     3, "Three sentences, no opening line; same count under v1 and v2."),
    ("C03", "Apportez des fruits, des légumes, du pain, etc. pour le pique-nique. Nous partirons à midi.",
     2, "'etc.' does not end a sentence here: the sentence continues."),
    ("C04", "L'offre est-elle valable en ligne ? Oui. Elle se termine dimanche !",
     3, "A question mark, a full stop and an exclamation mark each end a sentence; a one-word sentence counts."),
    ("C05", "Le taux est passé de 2.5 % à 3.1 % en un an. C'est la plus forte hausse depuis 2015.",
     2, "The dots inside 2.5 and 3.1 are decimal points, not sentence ends."),
    ("C06", "Pour résumer : le projet avance. Il reste deux étapes… La livraison est prévue en juin.",
     3, "'Pour résumer :' only introduces the answer, so v2 excludes it; the ellipsis ends a sentence."),
]

LABELS = [
    ("L01", "Quel est le plus long fleuve de France ?",
     "Le plus long fleuve de France est la Loire, avec environ 1 000 km.",
     "fluent", "Correct, complete and natural."),
    ("L02", "Combien de jours compte une année bissextile ?",
     "Une année bissextile compte 365 jours.",
     "factual error", "A leap year has 366 days."),
    ("L03", "Comment demander poliment un délai à son responsable ?",
     "Tu lui dis direct que t'as besoin de plus de temps, il va capter.",
     "wrong register", "The user asks for a polite request; the answer is slang ('direct', 't'as', 'capter')."),
    ("L04", "Donne-moi deux idées de sortie à Lyon un dimanche.",
     "Vous pouvez vous promener au parc de la Tête d'Or, ouvert tous les jours, ou visiter le",
     "minor issues", "Cut off before the second idea; what is written is correct."),
    ("L05", "Comment conserver du basilic frais ?",
     "Le basilic est une plante aromatique très utilisée dans la cuisine italienne.",
     "off-topic", "True, but it does not answer how to keep basil fresh."),
    ("L06", "Peux-tu me conseiller un outil simple pour faire un budget ?",
     "Un tableur suffit : créez une colonne pour les revenus, une pour les dépenses, et faites le total chaque mois. C'est très efficient.",
     "minor issues", "Useful and correct; 'efficient' is used in the English sense where 'efficace' is expected (anglicism)."),
]


def frame():
    rows = [{"task": "pairwise", "item_id": i, "prompt": p, "output_a": a, "output_b": b, "answer": c,
             "confidence": k, "rationale": r} for i, p, a, b, c, k, r in PAIRWISE]
    rows += [{"task": "counting", "item_id": i, "prompt": "Count the sentences (guideline v2).", "output_a": t,
              "output_b": "", "answer": str(n), "confidence": "", "rationale": r} for i, t, n, r in COUNTING]
    rows += [{"task": "labels", "item_id": i, "prompt": p, "output_a": o, "output_b": "", "answer": lab,
              "confidence": "", "rationale": r} for i, p, o, lab, r in LABELS]
    return pd.DataFrame(rows)


def markdown(df):
    md = ["# Worked annotation sample (20 constructed French items)", "",
          "Items written for this case study (none comes from the Aya dataset; no person names), judged with",
          "[the sample guidelines](annotation_guidelines.md), counting rule **v2**. Rationales are in English, as in a",
          "typical review queue. Source of truth: `data/annotation_sample.csv` (built by `src/annotation_sample.py`).", "",
          "## Pairwise comparison: which output is better?", "",
          "| Item | Prompt | Output A | Output B | Choice | Conf. | Why |", "|---|---|---|---|---|---|---|"]
    for r in df[df.task == "pairwise"].itertuples():
        md.append(f"| {r.item_id} | {r.prompt} | {r.output_a} | {r.output_b} | **{r.answer}** | {r.confidence} | {r.rationale} |")
    md += ["", "## Counting: how many sentences? (v2: an introductory line ending with a colon is not counted)", "",
           "| Item | Text | Count | Why |", "|---|---|---|---|"]
    for r in df[df.task == "counting"].itertuples():
        md.append(f"| {r.item_id} | {r.output_a} | **{r.answer}** | {r.rationale} |")
    md += ["", "## Quality label (fluent · minor issues · factual error · wrong register · off-topic)", "",
           "| Item | Prompt | Output | Label | Why |", "|---|---|---|---|---|"]
    for r in df[df.task == "labels"].itertuples():
        md.append(f"| {r.item_id} | {r.prompt} | {r.output_a} | **{r.answer}** | {r.rationale} |")
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    df = frame()
    df.to_csv(ROOT / "data" / "annotation_sample.csv", index=False, encoding="utf-8")
    (ROOT / "docs" / "annotation_sample.md").write_text(markdown(df), encoding="utf-8")
    print("annotation sample:", df.task.value_counts().to_dict())
