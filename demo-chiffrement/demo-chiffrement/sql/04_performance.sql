-- ÉTAPE 5 : coût du chiffrement sur les performances
\timing on

DROP TABLE IF EXISTS perf_clair;
DROP TABLE IF EXISTS perf_chiffre;

CREATE TABLE perf_clair   (id INT, donnee TEXT);
CREATE TABLE perf_chiffre (id INT, donnee BYTEA);

-- Insertion de 20 000 lignes : en clair puis chiffrées (comparer les temps)
INSERT INTO perf_clair
SELECT i, 'Diagnostic numero ' || i FROM generate_series(1, 20000) i;

INSERT INTO perf_chiffre
SELECT i, pgp_sym_encrypt('Diagnostic numero ' || i, 'MaCleSecrete2026')
FROM generate_series(1, 20000) i;

-- Recherche : en clair puis chiffrée (il faut tout déchiffrer pour chercher)
SELECT count(*) FROM perf_clair
WHERE donnee = 'Diagnostic numero 500';

SELECT count(*) FROM perf_chiffre
WHERE pgp_sym_decrypt(donnee, 'MaCleSecrete2026') = 'Diagnostic numero 500';
