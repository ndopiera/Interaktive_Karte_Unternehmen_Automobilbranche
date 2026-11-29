-- Basisversion nach bisher dokumentiertem Datenmodell.
-- In einer NEUEN, leeren SQLite-Datenbank ausführen.
-- Keine BEGIN/COMMIT-Anweisungen: DB Browser verwaltet Transaktionen.
-- Kategorien und Rollen sind vorläufig, nicht mit dem Exposé abgeglichen.
-- Standortkoordinaten sind ungefähre Testwerte, nicht adressgenau.
PRAGMA foreign_keys = ON;

CREATE TABLE company_size (
    size_id INTEGER PRIMARY KEY,
    name_de TEXT NOT NULL UNIQUE
);
CREATE TABLE company (
    company_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    website TEXT,
    description TEXT,
    size_id INTEGER REFERENCES company_size(size_id)
);
CREATE TABLE location (
    location_id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES company(company_id) ON DELETE CASCADE,
    address_line_1 TEXT,
    address_line_2 TEXT,
    postal_code TEXT,
    city TEXT NOT NULL,
    state_province_region TEXT DEFAULT 'Nordrhein-Westfalen',
    country_code TEXT DEFAULT 'DE',
    latitude REAL CHECK(latitude BETWEEN -90 AND 90),
    longitude REAL CHECK(longitude BETWEEN -180 AND 180),
    CHECK ((latitude IS NULL) = (longitude IS NULL))
);
CREATE TABLE supply_chain_role (
    role_id INTEGER PRIMARY KEY,
    name_de TEXT NOT NULL UNIQUE
);
CREATE TABLE main_category (
    maincategory_id INTEGER PRIMARY KEY,
    name_de TEXT NOT NULL UNIQUE
);
CREATE TABLE subcategory (
    subcategory_id INTEGER PRIMARY KEY,
    maincategory_id INTEGER NOT NULL REFERENCES main_category(maincategory_id),
    name_de TEXT NOT NULL,
    UNIQUE(maincategory_id, name_de)
);
CREATE TABLE company_role (
    company_id INTEGER NOT NULL REFERENCES company(company_id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES supply_chain_role(role_id),
    PRIMARY KEY(company_id, role_id)
);
CREATE TABLE company_category (
    company_id INTEGER NOT NULL REFERENCES company(company_id) ON DELETE CASCADE,
    maincategory_id INTEGER NOT NULL REFERENCES main_category(maincategory_id),
    PRIMARY KEY(company_id, maincategory_id)
);
CREATE TABLE company_subcategory (
    company_id INTEGER NOT NULL REFERENCES company(company_id) ON DELETE CASCADE,
    subcategory_id INTEGER NOT NULL REFERENCES subcategory(subcategory_id),
    PRIMARY KEY(company_id, subcategory_id)
);

-- Größenklassen nach Beschäftigten als vereinfachte Orientierung.
-- EU-Empfehlung 2003/361/EG berücksichtigt zusätzlich Finanz- und Beteiligungskriterien.
INSERT INTO company_size VALUES
(1,'Kleinstunternehmen (0–9 Beschäftigte)'),
(2,'Kleinunternehmen (10–49 Beschäftigte)'),
(3,'Mittleres Unternehmen (50–249 Beschäftigte)'),
(4,'Großunternehmen (ab 250 Beschäftigten)');

INSERT INTO supply_chain_role VALUES
(1,'OEM'),(2,'Tier 1'),(3,'Tier 2'),(4,'Tier 3'),
(5,'Entwicklungsdienstleister'),(6,'Anlagen- und Maschinenlieferant');

INSERT INTO main_category VALUES
(1,'Fahrzeugherstellung'),
(2,'Antriebs- und Energiesysteme'),
(3,'Fahrwerk, Karosserie und Innenraum'),
(4,'Elektronik, Software und Fahrzeugvernetzung'),
(5,'Maschinen-, Anlagenbau und Automatisierung'),
(6,'Mechanische Komponenten, Werkstoffe und Fertigung'),
(7,'Entwicklung, Prüfung und Validierung');

INSERT INTO subcategory VALUES
(101,1,'Pkw'),(102,1,'Nutzfahrzeuge'),
(201,2,'Verbrennungsmotoren'),(202,2,'Elektroantriebe'),(203,2,'Batteriesysteme'),
(301,3,'Karosserie'),(302,3,'Fahrwerk'),(303,3,'Innenraum'),
(401,4,'Fahrzeugbeleuchtung'),(402,4,'Fahrzeugelektronik'),(403,4,'Software'),
(501,5,'Produktionsanlagen'),(502,5,'Automatisierung'),
(601,6,'Stahl und Metallwerkstoffe'),(602,6,'Mechanische Bauteile'),
(701,7,'Fahrzeugentwicklung'),(702,7,'Prüfung und Validierung');

-- Reale Unternehmensnamen, Testzuordnungen. Größen bewusst unbekannt (NULL).
INSERT INTO company VALUES
(1,'Ford-Werke GmbH','https://www.ford.de','Fahrzeughersteller; Testdatensatz mit ungefähren Koordinaten.',NULL),
(2,'FORVIA HELLA','https://www.hella.com','Fahrzeugbeleuchtung und Elektronik; Testdatensatz mit ungefähren Koordinaten.',NULL),
(3,'DEUTZ AG','https://www.deutz.com','Antriebssysteme; Testdatensatz mit ungefähren Koordinaten.',NULL),
(4,'fka GmbH','https://fka.de','Fahrzeugentwicklung und Erprobung; Testdatensatz mit ungefähren Koordinaten.',NULL),
(5,'thyssenkrupp Steel Europe AG','https://www.thyssenkrupp-steel.com','Stahlwerkstoffe; Testdatensatz mit ungefähren Koordinaten.',NULL);

INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES
(1,1,'Köln-Niehl',51.01,6.96),
(2,2,'Lippstadt',51.68,8.36),
(3,3,'Köln-Porz',50.90,7.05),
(4,4,'Aachen',50.78,6.07),
(5,5,'Duisburg',51.50,6.75),
(6,5,'Dortmund',51.53,7.49);

-- Lieferkettenrollen nur illustrative Zuordnung; keine verifizierten Vertragsbeziehungen.
INSERT INTO company_role VALUES (1,1),(2,2),(3,2),(4,5),(5,3);
INSERT INTO company_subcategory VALUES
(1,101),(1,202),(2,401),(2,402),(3,201),(3,202),(4,701),(4,702),(5,601);
INSERT INTO company_category
SELECT DISTINCT cs.company_id, s.maincategory_id
FROM company_subcategory cs JOIN subcategory s USING(subcategory_id);

-- Kontrolle der erzeugten Daten
SELECT c.name,l.city,l.latitude,l.longitude
FROM location l JOIN company c USING(company_id)
ORDER BY l.location_id;

-- Ergänzung auf 30 Unternehmen; nur auf die vorherige 5er-Basis anwenden.
-- Testdaten: Koordinaten grob, Rollen und Kategorien vorläufig.
PRAGMA foreign_keys = ON;
INSERT INTO company VALUES (6,'Mercedes-Benz','https://www.mercedes-benz.com','Transporterproduktion; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (7,6,'Düsseldorf',51.26,6.80);
INSERT INTO company_role VALUES (6,1);
INSERT INTO company_subcategory VALUES (6,102);
INSERT INTO company VALUES (7,'Toyota Gazoo Racing Europe','https://www.tgr-europe.com','Fahrzeugentwicklung und Motorsport; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (8,7,'Köln',50.93,6.87);
INSERT INTO company_role VALUES (7,5);
INSERT INTO company_subcategory VALUES (7,701),(7,702);
INSERT INTO company VALUES (8,'BENTELER Automotive','https://www.benteler.com','Fahrwerk und Strukturbauteile; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (9,8,'Paderborn',51.73,8.75);
INSERT INTO company_role VALUES (8,2);
INSERT INTO company_subcategory VALUES (8,301),(8,302),(8,602);
INSERT INTO company VALUES (9,'KIRCHHOFF Automotive','https://www.kirchhoff-automotive.com','Karosserie und Leichtbau; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (10,9,'Attendorn',51.13,7.91);
INSERT INTO company_role VALUES (9,2);
INSERT INTO company_subcategory VALUES (9,301),(9,602);
INSERT INTO company VALUES (10,'Mubea','https://www.mubea.com','Feder- und Leichtbaukomponenten; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (11,10,'Attendorn',51.12,7.92);
INSERT INTO company_role VALUES (10,2);
INSERT INTO company_subcategory VALUES (10,302),(10,602);
INSERT INTO company VALUES (11,'GEDIA Automotive Group','https://www.gedia.com','Karosserie- und Strukturbauteile; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (12,11,'Attendorn',51.14,7.90);
INSERT INTO company_role VALUES (11,2);
INSERT INTO company_subcategory VALUES (11,301),(11,602);
INSERT INTO company VALUES (12,'Huf Group','https://www.huf-group.com','Zugangs- und Schließsysteme; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (13,12,'Velbert',51.34,7.05);
INSERT INTO company_role VALUES (12,2);
INSERT INTO company_subcategory VALUES (12,301),(12,402);
INSERT INTO company VALUES (13,'KOSTAL','https://www.kostal.com','Elektronik und Elektromobilität; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (14,13,'Lüdenscheid',51.23,7.65);
INSERT INTO company_role VALUES (13,2);
INSERT INTO company_subcategory VALUES (13,402),(13,202);
INSERT INTO company VALUES (14,'WITTE Automotive','https://www.witte-automotive.com','Schließsysteme; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (15,14,'Velbert',51.33,7.06);
INSERT INTO company_role VALUES (14,2);
INSERT INTO company_subcategory VALUES (14,301),(14,602);
INSERT INTO company VALUES (15,'ZF','https://www.zf.com','Fahrwerks- und Antriebstechnik; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (16,15,'Düsseldorf',51.22,6.82);
INSERT INTO company_role VALUES (15,2);
INSERT INTO company_subcategory VALUES (15,302),(15,202);
INSERT INTO company VALUES (16,'GKN Automotive','https://www.gknautomotive.com','Antriebsstrang; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (17,16,'Lohmar',50.84,7.22);
INSERT INTO company_role VALUES (16,2);
INSERT INTO company_subcategory VALUES (16,202),(16,602);
INSERT INTO company VALUES (17,'FEV Group','https://www.fev.com','Antriebsentwicklung und Prüfung; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (18,17,'Aachen',50.76,6.11);
INSERT INTO company_role VALUES (17,5);
INSERT INTO company_subcategory VALUES (17,201),(17,202),(17,203),(17,701),(17,702);
INSERT INTO company VALUES (18,'Bertrandt','https://www.bertrandt.com','Entwicklungsdienstleistungen; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (19,18,'Köln',50.95,6.88);
INSERT INTO company_role VALUES (18,5);
INSERT INTO company_subcategory VALUES (18,701),(18,702),(18,403);
INSERT INTO company VALUES (19,'EDAG Engineering','https://www.edag.com','Engineering und Fahrzeugentwicklung; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (20,19,'Köln',50.96,6.91);
INSERT INTO company_role VALUES (19,5);
INSERT INTO company_subcategory VALUES (19,701),(19,403),(19,501);
INSERT INTO company VALUES (20,'TÜV Rheinland','https://www.tuv.com','Fahrzeugprüfung; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (21,20,'Köln',50.92,6.98);
INSERT INTO company_role VALUES (20,5);
INSERT INTO company_subcategory VALUES (20,702);
INSERT INTO company VALUES (21,'Schuler','https://www.schulergroup.com','Umformtechnik und Pressen; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (22,21,'Witten',51.44,7.34);
INSERT INTO company_role VALUES (21,6);
INSERT INTO company_subcategory VALUES (21,501),(21,502);
INSERT INTO company VALUES (22,'SMS group','https://www.sms-group.com','Anlagen für Metallverarbeitung; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (23,22,'Mönchengladbach',51.18,6.44);
INSERT INTO company_role VALUES (22,6);
INSERT INTO company_subcategory VALUES (22,501),(22,601);
INSERT INTO company VALUES (23,'Beckhoff Automation','https://www.beckhoff.com','Industrielle Automatisierung; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (24,23,'Verl',51.88,8.51);
INSERT INTO company_role VALUES (23,6);
INSERT INTO company_subcategory VALUES (23,502),(23,403);
INSERT INTO company VALUES (24,'Phoenix Contact','https://www.phoenixcontact.com','Verbindungstechnik und Ladeinfrastruktur; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (25,24,'Blomberg',51.94,9.09);
INSERT INTO company_role VALUES (24,3);
INSERT INTO company_subcategory VALUES (24,402),(24,502);
INSERT INTO company VALUES (25,'WAGO','https://www.wago.com','Elektrische Verbindungstechnik; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (26,25,'Minden',52.31,8.91);
INSERT INTO company_role VALUES (25,3);
INSERT INTO company_subcategory VALUES (25,402),(25,502);
INSERT INTO company VALUES (26,'Lenze','https://www.lenze.com','Antriebs- und Automatisierungstechnik; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (27,26,'Extertal',52.08,9.11);
INSERT INTO company_role VALUES (26,6);
INSERT INTO company_subcategory VALUES (26,501),(26,502);
INSERT INTO company VALUES (27,'Aumann','https://www.aumann.com','Produktionsanlagen für Elektromobilität; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (28,27,'Beelen',51.93,8.11);
INSERT INTO company_role VALUES (27,6);
INSERT INTO company_subcategory VALUES (27,501),(27,502),(27,202);
INSERT INTO company VALUES (28,'HARTING','https://www.harting.com','Industrielle Steckverbinder; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (29,28,'Espelkamp',52.38,8.62);
INSERT INTO company_role VALUES (28,3);
INSERT INTO company_subcategory VALUES (28,402),(28,502);
INSERT INTO company VALUES (29,'Böllhoff','https://www.boellhoff.com','Verbindungselemente und Montagetechnik; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (30,29,'Bielefeld',52.01,8.45);
INSERT INTO company_role VALUES (29,3);
INSERT INTO company_subcategory VALUES (29,602),(29,501);
INSERT INTO company VALUES (30,'DÖRKEN','https://www.doerken.com','Oberflächenschutz; Testdatensatz, Standort und Zuordnung vorläufig.',NULL);
INSERT INTO location (location_id,company_id,city,latitude,longitude) VALUES (31,30,'Herdecke',51.40,7.43);
INSERT INTO company_role VALUES (30,3);
INSERT INTO company_subcategory VALUES (30,601),(30,602);
INSERT INTO company_category SELECT DISTINCT cs.company_id,s.maincategory_id FROM company_subcategory cs JOIN subcategory s USING(subcategory_id) WHERE cs.company_id BETWEEN 6 AND 30;

SELECT COUNT(*) AS Unternehmen FROM company;
