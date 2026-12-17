"""
ÉTAPES 3 et 4 : chiffrement côté application + attaque par fréquence.

Installation :  pip install psycopg2-binary cryptography
Lancement   :  python 03_chiffrement_application.py
"""
import hashlib
import hmac
import os

import psycopg2
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

# sslmode="require" : connexion chiffrée par TLS
# (mettre "disable" pour la démo Wireshark sans chiffrement)
CONNEXION = dict(host="localhost", port=5432, dbname="hopital",
                 user="admin", password="admin123", sslmode="require")

# Les clés restent dans l'application, jamais dans la base.
# (En entreprise, elles seraient dans un KMS ou un HSM.)
CLE_AES = AESGCM.generate_key(bit_length=256)
CLE_HMAC = os.urandom(32)

PATIENTS = [
    ("Ahmed", "Diabete"), ("Fatimetou", "Hypertension"),
    ("Mohamed", "Diabete"), ("Aicha", "Asthme"),
    ("Sidi", "Diabete"), ("Mariem", "Hypertension"),
    ("Cheikh", "Grippe"), ("Khadijetou", "Diabete"),
]


def chiffrer(texte):
    """AES-256-GCM avec un nonce aléatoire : même texte -> chiffré différent."""
    nonce = os.urandom(12)
    return nonce + AESGCM(CLE_AES).encrypt(nonce, texte.encode(), None)


def dechiffrer(blob):
    blob = bytes(blob)
    return AESGCM(CLE_AES).decrypt(blob[:12], blob[12:], None).decode()


def index_aveugle(texte):
    """HMAC-SHA256 déterministe : même texte -> même valeur (permet la recherche)."""
    return hmac.new(CLE_HMAC, texte.encode(), hashlib.sha256).hexdigest()[:16]


def pause(titre):
    input(f"\n>>> Entrée pour continuer : {titre}")
    print("=" * 60)


conn = psycopg2.connect(**CONNEXION)
cur = conn.cursor()

cur.execute("DROP TABLE IF EXISTS patients_app")
cur.execute("""
    CREATE TABLE patients_app (
        id SERIAL PRIMARY KEY,
        nom TEXT,
        diagnostic_chiffre BYTEA,
        diagnostic_index TEXT
    )
""")
for nom, diag in PATIENTS:
    cur.execute(
        "INSERT INTO patients_app (nom, diagnostic_chiffre, diagnostic_index) "
        "VALUES (%s, %s, %s)",
        (nom, chiffrer(diag), index_aveugle(diag)),
    )
conn.commit()

# --- Partie A : ce que voit l'administrateur de la base ---
pause("ce que voit l'administrateur de la base")
cur.execute("SELECT nom, encode(diagnostic_chiffre, 'hex') FROM patients_app")
for nom, hexa in cur.fetchall():
    print(f"{nom:12} | {hexa[:40]}...")
print("\n-> L'administrateur ne voit que des données chiffrées.")

# --- Partie B : ce que voit l'application (qui a la clé) ---
pause("ce que voit l'application avec la clé")
cur.execute("SELECT nom, diagnostic_chiffre FROM patients_app")
for nom, blob in cur.fetchall():
    print(f"{nom:12} | {dechiffrer(blob)}")

# --- Partie C : limite, la recherche ne marche plus ---
pause("LIMITE : rechercher les patients diabétiques")
cur.execute("SELECT count(*) FROM patients_app WHERE diagnostic_chiffre = %s",
            (chiffrer("Diabete"),))
print("Recherche sur la colonne chiffrée (AES aléatoire) :",
      cur.fetchone()[0], "résultat(s)")
print("-> 0 : chaque chiffrement est différent, la recherche est impossible.")

cur.execute("SELECT count(*) FROM patients_app WHERE diagnostic_index = %s",
            (index_aveugle("Diabete"),))
print("\nRecherche avec l'index déterministe (HMAC) :",
      cur.fetchone()[0], "résultat(s)")
print("-> La recherche marche, car le même texte donne toujours la même valeur.")

# --- Partie D : attaque par fréquence sur l'index déterministe ---
pause("ATTAQUE : analyse de fréquence (sans aucune clé)")
cur.execute("""
    SELECT diagnostic_index, count(*) AS nb
    FROM patients_app
    GROUP BY diagnostic_index
    ORDER BY nb DESC
""")
for valeur, nb in cur.fetchall():
    print(f"{valeur} | {'#' * nb} ({nb})")
print("\n-> L'attaquant n'a pas la clé, mais la valeur la plus fréquente")
print("   correspond sûrement à la maladie la plus courante : le diabète.")
print("   Le chiffrement déterministe fuit des informations.")

cur.close()
conn.close()
