"""Vues de la démonstration : une page par démo."""
import re
import subprocess
import time
from collections import Counter

from cryptography.exceptions import InvalidTag
from django.db import connection
from django.db.utils import DatabaseError, OperationalError
from django.shortcuts import redirect, render

from .crypto import chiffrer, dechiffrer, index_aveugle
from .models import Patient

CONTENEUR = "demo-db"
CLE_PGCRYPTO = "MaCleSecrete2026"
PATIENTS = [
    ("Ahmed", "1001", "Diabete"), ("Fatimetou", "1002", "Hypertension"),
    ("Mohamed", "1003", "Diabete"), ("Aicha", "1004", "Asthme"),
    ("Sidi", "1005", "Diabete"), ("Mariem", "1006", "Hypertension"),
    ("Cheikh", "1007", "Grippe"), ("Khadijetou", "1008", "Diabete"),
]
DIAGNOSTICS = ["Diabete", "Hypertension", "Asthme", "Grippe", "Cancer", "Migraine"]

# Résultats gardés entre deux clics (démo locale, un seul utilisateur).
ETAT = {}


# ------------------------------------------------------------------ outils
def sql(requete, params=None, lire=False):
    with connection.cursor() as cur:
        cur.execute(requete, params)
        if lire:
            return [d[0] for d in cur.description], cur.fetchall()


def docker(args):
    """Lance une commande docker sur l'ordinateur et renvoie sa sortie."""
    try:
        r = subprocess.run(["docker"] + args, capture_output=True, text=True, timeout=60,
                           encoding="utf-8", errors="replace")
        return ((r.stdout or "") + (r.stderr or "")).strip()
    except FileNotFoundError:
        return "ERREUR : la commande docker est introuvable (Docker Desktop est-il ouvert ?)."
    except subprocess.TimeoutExpired:
        return "ERREUR : la commande docker a mis trop de temps."


MOTS_DEFAUT = "Diabete Hypertension"


def lire_disque(mots):
    """Cherche les mots tapés par l'utilisateur directement dans les fichiers de PostgreSQL."""
    sql("CHECKPOINT")
    oid = sql("SELECT oid FROM pg_database WHERE datname = current_database()", lire=True)[1][0][0]
    args = ["exec", CONTENEUR, "grep", "-rao", "-i"]
    for mot in mots:
        args += ["-e", mot]
    sortie = docker(args + [f"/var/lib/postgresql/data/base/{oid}"])
    lignes = sortie.splitlines()
    if len(lignes) > 40:
        lignes = lignes[:40] + [f"... ({len(lignes) - 40} autres lignes)"]
    return "\n".join(lignes)


def extraire_mots(texte):
    """Garde seulement des mots simples d'au moins 4 caractères (lettres, chiffres, tirets), 10 au maximum."""
    return [m for m in re.findall(r"[\w-]+", texte or "") if len(m) >= 4][:10]


def table_existe(nom):
    return nom in connection.introspection.table_names()


def page(request, gabarit, contexte=None):
    contexte = contexte or {}
    contexte["page"] = gabarit
    return render(request, f"chiffrement/{gabarit}.html", contexte)


def base_indisponible(request, erreur):
    return page(request, "erreur", {"erreur": str(erreur).splitlines()[0]})


# ------------------------------------------------------------------ pages
def accueil(request):
    try:
        connection.ensure_connection()
        ok, erreur = True, ""
    except OperationalError as e:
        ok, erreur = False, str(e).splitlines()[0]
    return page(request, "accueil", {"ok": ok, "erreur": erreur})


def disque(request):
    try:
        if request.method == "POST":
            action = request.POST.get("action")
            mots = extraire_mots(request.POST.get("mots")) or extraire_mots(MOTS_DEFAUT)
            ETAT["mots"] = " ".join(mots)
            if action == "creer":
                sql("DROP TABLE IF EXISTS patients_pg")
                sql("DROP TABLE IF EXISTS patients")
                sql("CREATE TABLE patients (id SERIAL PRIMARY KEY, nom TEXT, cin TEXT, diagnostic TEXT)")
                for p in PATIENTS:
                    sql("INSERT INTO patients (nom, cin, diagnostic) VALUES (%s, %s, %s)", p)
                sql("CHECKPOINT")
                ETAT.pop("disque_apres", None)
            elif action == "lire":
                ETAT["disque_avant"] = lire_disque(mots)
            elif action == "chiffrer":
                sql("CREATE EXTENSION IF NOT EXISTS pgcrypto")
                sql("DROP TABLE IF EXISTS patients_pg")
                sql("CREATE TABLE patients_pg (id SERIAL PRIMARY KEY, nom TEXT, cin TEXT, diagnostic BYTEA)")
                for nom, cin, diag in PATIENTS:
                    sql("INSERT INTO patients_pg (nom, cin, diagnostic) VALUES (%s, %s, pgp_sym_encrypt(%s, %s))",
                        (nom, cin, diag, CLE_PGCRYPTO))
                sql("DROP TABLE IF EXISTS patients")
                sql("CHECKPOINT")
            elif action == "relire":
                ETAT["disque_apres"] = lire_disque(mots)
            return redirect("disque")

        clair = chiffre = None
        if table_existe("patients"):
            clair = sql("SELECT nom, cin, diagnostic FROM patients ORDER BY id", lire=True)[1]
        if table_existe("patients_pg"):
            chiffre = sql("SELECT nom, cin, left(encode(diagnostic, 'hex'), 40) || '...' "
                          "FROM patients_pg ORDER BY id", lire=True)[1]
        avant, apres = ETAT.get("disque_avant"), ETAT.get("disque_apres")
        return page(request, "disque", {
            "mots": ETAT.get("mots", MOTS_DEFAUT),
            "clair": clair, "chiffre": chiffre, "avant": avant, "apres": apres,
            "avant_lisible": bool(avant and "Diabete" in avant),
            "apres_protege": apres is not None and "ERREUR" not in apres and "Diabete" not in apres,
        })
    except OperationalError as e:
        return base_indisponible(request, e)


def cle(request):
    ctx = {"cle": CLE_PGCRYPTO, "cle_saisie": CLE_PGCRYPTO}
    try:
        if request.method == "POST":
            if request.POST.get("action") == "dechiffrer":
                ctx["cle_saisie"] = request.POST.get("cle", "")
                if not table_existe("patients_pg"):
                    ctx["avertissement"] = "Table chiffrée absente : lancez d'abord « Lecture du disque », étape 3."
                else:
                    try:
                        ctx["dechiffre"] = sql("SELECT nom, pgp_sym_decrypt(diagnostic, %s) FROM patients_pg ORDER BY id",
                                               (ctx["cle_saisie"],), lire=True)[1]
                    except DatabaseError as e:
                        ctx["mauvaise_cle"] = str(e).splitlines()[0]
            else:
                lignes = [l for l in docker(["logs", CONTENEUR]).splitlines() if CLE_PGCRYPTO in l]
                ctx["journaux"] = "\n".join(lignes[-8:]) or "(aucun résultat)"
                ctx["nb_fuites"] = len(lignes)
        return page(request, "cle", ctx)
    except OperationalError as e:
        return base_indisponible(request, e)


def application(request):
    ctx = {"diagnostics": DIAGNOSTICS, "onglet": request.GET.get("onglet", "admin")}
    try:
        if request.method == "POST":
            action = request.POST.get("action")
            if action == "reinitialiser":
                Patient.objects.all().delete()
            elif action == "ajouter" and request.POST.get("nom"):
                diag = request.POST.get("diagnostic", DIAGNOSTICS[0])
                Patient.objects.create(nom=request.POST["nom"], cin=request.POST.get("cin", ""),
                                       diagnostic_chiffre=chiffrer(diag), diagnostic_index=index_aveugle(diag))
            elif action == "rechercher":
                cible = request.POST.get("cible", DIAGNOSTICS[0])
                ETAT["recherche"] = {
                    "cible": cible,
                    "aleatoire": Patient.objects.filter(diagnostic_chiffre=chiffrer(cible)).count(),
                    "trouves": list(Patient.objects.filter(diagnostic_index=index_aveugle(cible))
                                    .values_list("nom", flat=True)),
                }
                return redirect("/application/?onglet=recherche")
            return redirect("application")

        def remplir():
            for nom, cin, diag in PATIENTS:
                Patient.objects.create(nom=nom, cin=cin, diagnostic_chiffre=chiffrer(diag),
                                       diagnostic_index=index_aveugle(diag))

        if not Patient.objects.exists():
            remplir()
        patients = list(Patient.objects.all())
        try:
            vue_app = [(p.nom, p.cin, dechiffrer(p.diagnostic_chiffre)) for p in patients]
        except InvalidTag:
            # Données chiffrées avec une autre clé (ancien fichier de clés) : on repart des patients fictifs.
            Patient.objects.all().delete()
            ETAT.pop("recherche", None)
            remplir()
            patients = list(Patient.objects.all())
            vue_app = [(p.nom, p.cin, dechiffrer(p.diagnostic_chiffre)) for p in patients]
        ctx["vue_admin"] = [(p.nom, p.cin, bytes(p.diagnostic_chiffre).hex()[:40] + "...") for p in patients]
        ctx["vue_app"] = vue_app
        freq = Counter(p.diagnostic_index for p in patients).most_common()
        maxi = freq[0][1] if freq else 1
        ctx["frequences"] = [{"valeur": v, "nb": n, "pct": round(100 * n / maxi), "max": i == 0}
                             for i, (v, n) in enumerate(freq)]
        ctx["recherche"] = ETAT.get("recherche")
        return page(request, "application", ctx)
    except (OperationalError, DatabaseError) as e:
        return base_indisponible(request, e)


def performances(request):
    ctx = {"choix": [1000, 5000, 10000, 20000], "n": int(request.POST.get("n", 5000))}
    try:
        if request.method == "POST":
            n = ctx["n"]
            sql("CREATE EXTENSION IF NOT EXISTS pgcrypto")
            sql("DROP TABLE IF EXISTS perf_clair")
            sql("DROP TABLE IF EXISTS perf_chiffre")
            sql("CREATE TABLE perf_clair (id INT, donnee TEXT)")
            sql("CREATE TABLE perf_chiffre (id INT, donnee BYTEA)")
            m = {}

            def chrono(nom, requete, params=None):
                t = time.perf_counter()
                sql(requete, params)
                m[nom] = (time.perf_counter() - t) * 1000

            chrono("ins_clair", "INSERT INTO perf_clair SELECT i, 'Diagnostic numero ' || i FROM generate_series(1, %s) i", (n,))
            chrono("ins_chiffre", "INSERT INTO perf_chiffre SELECT i, pgp_sym_encrypt('Diagnostic numero ' || i, %s) "
                                  "FROM generate_series(1, %s) i", (CLE_PGCRYPTO, n))
            chrono("rech_clair", "SELECT count(*) FROM perf_clair WHERE donnee = 'Diagnostic numero 500'")
            chrono("rech_chiffre", "SELECT count(*) FROM perf_chiffre "
                                   "WHERE pgp_sym_decrypt(donnee, %s) = 'Diagnostic numero 500'", (CLE_PGCRYPTO,))
            maxi = max(m.values())

            def ligne(titre, clair, chiffre):
                return {"titre": titre, "clair": round(clair), "chiffre": round(chiffre),
                        "facteur": round(chiffre / max(clair, 0.01)),
                        "pct_clair": max(1, round(100 * clair / maxi)), "pct_chiffre": max(1, round(100 * chiffre / maxi))}

            ctx["resultats"] = [ligne("Insertion", m["ins_clair"], m["ins_chiffre"]),
                                ligne("Recherche", m["rech_clair"], m["rech_chiffre"])]
        return page(request, "performances", ctx)
    except OperationalError as e:
        return base_indisponible(request, e)
