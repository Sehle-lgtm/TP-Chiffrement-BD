"""Chiffrement côté application.

Les clés sont gardées dans un fichier de l'application, jamais dans la base.
(En entreprise, elles seraient dans un KMS ou un HSM.)
"""
import hashlib
import hmac
import os

from django.conf import settings
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FICHIER_CLES = os.path.join(settings.BASE_DIR, "cles_application.key")


def _charger_cles():
    if not os.path.exists(FICHIER_CLES):
        with open(FICHIER_CLES, "wb") as f:
            f.write(AESGCM.generate_key(bit_length=256) + os.urandom(32))
    with open(FICHIER_CLES, "rb") as f:
        data = f.read()
    return data[:32], data[32:64]


CLE_AES, CLE_HMAC = _charger_cles()


def chiffrer(texte):
    """AES-256-GCM avec nonce aléatoire : le même texte donne un chiffré différent à chaque fois."""
    nonce = os.urandom(12)
    return nonce + AESGCM(CLE_AES).encrypt(nonce, texte.encode(), None)


def dechiffrer(blob):
    blob = bytes(blob)
    return AESGCM(CLE_AES).decrypt(blob[:12], blob[12:], None).decode()


def index_aveugle(texte):
    """HMAC-SHA256 déterministe : le même texte donne toujours la même valeur."""
    return hmac.new(CLE_HMAC, texte.encode(), hashlib.sha256).hexdigest()[:16]
