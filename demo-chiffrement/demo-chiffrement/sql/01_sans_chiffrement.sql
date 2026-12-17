-- ÉTAPE 1 : une base SANS chiffrement (le problème)

DROP TABLE IF EXISTS patients;

CREATE TABLE patients (
    id         SERIAL PRIMARY KEY,
    nom        TEXT,
    cin        TEXT,
    diagnostic TEXT
);

INSERT INTO patients (nom, cin, diagnostic) VALUES
    ('Ahmed',       '1001', 'Diabete'),
    ('Fatimetou',   '1002', 'Hypertension'),
    ('Mohamed',     '1003', 'Diabete'),
    ('Aicha',       '1004', 'Asthme'),
    ('Sidi',        '1005', 'Diabete'),
    ('Mariem',      '1006', 'Hypertension'),
    ('Cheikh',      '1007', 'Grippe'),
    ('Khadijetou',  '1008', 'Diabete');

-- Tout est lisible en clair
SELECT * FROM patients;

-- Force l'écriture des données sur le disque
CHECKPOINT;
