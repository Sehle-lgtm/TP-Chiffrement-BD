-- ÉTAPE 2 : chiffrement d'une colonne avec pgcrypto

CREATE EXTENSION IF NOT EXISTS pgcrypto;

DROP TABLE IF EXISTS patients_pg;

CREATE TABLE patients_pg (
    id         SERIAL PRIMARY KEY,
    nom        TEXT,
    cin        TEXT,
    diagnostic BYTEA          -- colonne chiffrée
);

-- On copie les données en chiffrant le diagnostic
INSERT INTO patients_pg (nom, cin, diagnostic)
SELECT nom, cin, pgp_sym_encrypt(diagnostic, 'MaCleSecrete2026')
FROM patients;

-- 1) Sans la clé : illisible
--    (même "Diabete" donne un chiffré différent à chaque ligne : chiffrement aléatoire)
SELECT nom, left(encode(diagnostic, 'hex'), 40) AS diagnostic_chiffre
FROM patients_pg;

-- 2) Avec la clé : lisible
SELECT nom, pgp_sym_decrypt(diagnostic, 'MaCleSecrete2026') AS diagnostic
FROM patients_pg;

-- On supprime l'ancienne table en clair
DROP TABLE patients;
CHECKPOINT;

-- 3) Avec une mauvaise clé : erreur "Wrong key or corrupt data"
SELECT pgp_sym_decrypt(diagnostic, 'MauvaiseCle') FROM patients_pg;
