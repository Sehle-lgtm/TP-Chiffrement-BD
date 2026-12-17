from django.db import models


class Patient(models.Model):
    """Patient dont le diagnostic est chiffré par l'application avant d'arriver dans la base.

    - diagnostic_chiffre : AES-256-GCM avec un nonce aléatoire (sûr, mais impossible à chercher)
    - diagnostic_index   : HMAC-SHA256 déterministe (permet la recherche, mais laisse fuir les fréquences)
    """

    nom = models.CharField(max_length=100)
    cin = models.CharField(max_length=20, blank=True)
    diagnostic_chiffre = models.BinaryField()
    diagnostic_index = models.CharField(max_length=64, db_index=True)

    class Meta:
        db_table = "patients_appli"
        ordering = ["id"]

    def __str__(self):
        return self.nom
