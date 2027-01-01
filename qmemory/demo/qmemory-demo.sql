BEGIN TRANSACTION;
CREATE TABLE asserts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_name TEXT NOT NULL DEFAULT 'default',
        text TEXT NOT NULL,
        key TEXT,
        migrated_from TEXT,
        due TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        note TEXT NOT NULL DEFAULT '',
        judged_at TEXT,
        created_at TEXT
    );
INSERT INTO "asserts" VALUES(1,'default','R05 复评：0.5.0 应能到 7.0+','qm.audit_r04',NULL,'2026-12-31','pending','',NULL,NULL);
CREATE TABLE candidates(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL,
        payload TEXT NOT NULL,
        score REAL NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT,
        resolved_at TEXT
    );
CREATE TABLE edges(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        a TEXT NOT NULL,
        b TEXT NOT NULL,
        rel TEXT NOT NULL,
        kind4 TEXT NOT NULL DEFAULT 'semantic',
        direction TEXT NOT NULL DEFAULT 'legacy',
        strength REAL NOT NULL DEFAULT 3.0,
        weight REAL NOT NULL DEFAULT 0,
        cross_validate INTEGER NOT NULL DEFAULT 1,
        evidence TEXT NOT NULL DEFAULT '',
        created_at TEXT,
        updated_at TEXT,
        UNIQUE(a, b, rel)
    );
INSERT INTO "edges" VALUES(1,'qm.switch','qm.scope','supports','semantic','legacy',4.0,0.8,1,'','2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "edges" VALUES(2,'qm.shown_use','qm.asof','relates','semantic','legacy',3.0,0.42,1,'','2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "edges" VALUES(3,'qm.serve','qm.scope','relates','semantic','legacy',3.0,0.42,1,'','2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "edges" VALUES(4,'qm.audit_r04','qm.serve','relates','semantic','legacy',3.0,0.42,1,'','2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "edges" VALUES(5,'qm.bench','qm.zero_dep','supports','semantic','legacy',4.0,0.8,1,'','2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "edges" VALUES(6,'E-003','P-005','contradicts','tension','forward',5.0,0.8,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(7,'P-005','P-007','juxtaposes','tension','forward',5.0,0.6,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(8,'P-004','P-014','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(9,'P-007','P-013','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(10,'P-004','P-015','juxtaposes','tension','forward',4.406719247264253348e+00,0.5288,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(11,'P-002','P-008','juxtaposes','tension','forward',4.812184355372417066e+00,0.5775,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(12,'P-010','P-014','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(13,'P-016','P-017','relates','semantic','forward',3.78418963391826102e+00,0.5298,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(14,'P-018','P-006','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(15,'P-018','P-009','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(16,'P-004','P-003','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(17,'P-005','P-008','juxtaposes','tension','forward',5.0,0.6,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(18,'P-042','P-040','same_mechanism','semantic','forward',2.564949357461536739e+00,0.513,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(19,'P-042','P-008','juxtaposes','tension','forward',5.0,0.6,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(20,'P-042','P-019','same_mechanism','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(21,'P-066','P-059','same_family','semantic','forward',5.0,0.9,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(22,'P-066','P-019','same_family','semantic','forward',5.0,0.9,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(23,'P-066','P-001','supports','semantic','forward',5.0,1.0,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(24,'P-067','P-019','same_family','semantic','forward',5.0,0.9,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(25,'P-067','P-066','same_family','semantic','forward',5.0,0.9,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(26,'E-001','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(27,'E-001','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(28,'E-001','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(29,'E-001','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(30,'E-001','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(31,'E-002','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(32,'E-002','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(33,'E-002','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(34,'E-002','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(35,'E-002','E-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(36,'E-003','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(37,'E-003','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(38,'E-003','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(39,'E-003','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(40,'E-003','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(41,'E-003','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(42,'E-004','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(43,'E-004','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(44,'E-004','P-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(45,'E-004','P-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(46,'E-005','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(47,'E-005','P-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(48,'E-005','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(49,'E-005','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(50,'E-006','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(51,'E-006','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(52,'E-006','P-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(53,'E-007','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(54,'E-007','M-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(55,'E-007','M-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(56,'E-007','P-038','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(57,'E-008','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(58,'E-008','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(59,'E-008','E-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(60,'E-009','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(61,'E-009','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(62,'E-INDEX','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(63,'E-INDEX','E-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(64,'E-INDEX','E-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(65,'E-INDEX','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(66,'E-INDEX','E-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(67,'E-INDEX','E-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(68,'E-INDEX','E-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(69,'E-INDEX','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(70,'F-001','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(71,'F-002','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(72,'F-002','P-032','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(73,'F-010','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(74,'F-010','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(75,'F-010','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(76,'F-020','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(77,'M-001','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(78,'M-001','P-058','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(79,'M-001','P-059','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:32','2027-01-01 07:35:32');
INSERT INTO "edges" VALUES(80,'M-003','E-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(81,'M-003','E-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(82,'M-003','E-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(83,'M-003','P-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(84,'M-003','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(85,'M-003','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(86,'M-003','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(87,'M-006','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(88,'M-006','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(89,'M-007','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(90,'M-007','P-020','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(91,'M-007','E-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(92,'M-031','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(93,'M-031','P-014','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(94,'M-033','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(95,'M-033','E-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(96,'P-001','E-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(97,'P-001','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(98,'P-001','F-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(99,'P-001','M-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(100,'P-001','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(101,'P-001','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(102,'P-001','P-014','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(103,'P-001','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(104,'P-001','P-058','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(105,'P-001','P-059','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(106,'P-001','P-064','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(107,'P-001','P-065','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(108,'P-002','E-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(109,'P-002','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(110,'P-002','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(111,'P-002','P-030','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(112,'P-003','E-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(113,'P-003','E-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(114,'P-003','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(115,'P-003','F-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(116,'P-003','F-020','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(117,'P-003','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(118,'P-003','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(119,'P-003','P-013','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(120,'P-003','P-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(121,'P-003','P-032','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(122,'P-004','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(123,'P-004','F-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(124,'P-004','P-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(125,'P-004','P-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(126,'P-004','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(127,'P-004','P-012','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(128,'P-004','M-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(129,'P-005','E-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(130,'P-005','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(131,'P-005','P-051','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(132,'P-006','E-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(133,'P-006','E-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(134,'P-006','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(135,'P-006','E-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(136,'P-006','E-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(137,'P-006','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(138,'P-006','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(139,'P-006','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(140,'P-006','P-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(141,'P-006','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(142,'P-006','P-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(143,'P-006','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(144,'P-006','P-037','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(145,'P-006','P-038','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(146,'P-006','P-044','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(147,'P-006','P-045','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(148,'P-006','P-043','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(149,'P-007','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(150,'P-007','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(151,'P-007','P-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(152,'P-007','P-038','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(153,'P-008','E-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(154,'P-008','E-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(155,'P-008','E-INDEX','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(156,'P-008','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(157,'P-008','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(158,'P-008','P-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(159,'P-008','P-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(160,'P-008','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(161,'P-008','P-030','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(162,'P-008','P-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(163,'P-008','P-040','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(164,'P-008','E-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(165,'P-009','E-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(166,'P-009','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(167,'P-009','P-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(168,'P-009','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(169,'P-010','E-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(170,'P-010','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(171,'P-010','P-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(172,'P-010','P-034','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(173,'P-011','F-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(174,'P-011','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(175,'P-011','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(176,'P-011','P-012','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(177,'P-011','P-013','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(178,'P-011','P-014','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(179,'P-012','P-004','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(180,'P-012','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(181,'P-012','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(182,'P-012','P-013','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(183,'P-012','P-058','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(184,'P-013','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(185,'P-013','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(186,'P-013','P-014','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(187,'P-013','P-012','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(188,'P-014','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(189,'P-014','P-011','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(190,'P-014','P-013','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(191,'P-014','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(192,'P-014','M-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(193,'P-015','F-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(194,'P-015','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(195,'P-015','P-012','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(196,'P-015','P-014','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(197,'P-015','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(198,'P-015','P-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(199,'P-016','M-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(200,'P-016','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(201,'P-016','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(202,'P-016','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(203,'P-016','P-036','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(204,'P-016','E-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(205,'P-017','M-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(206,'P-017','P-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(207,'P-017','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(208,'P-017','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(209,'P-017','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(210,'P-017','P-043','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(211,'P-017','P-044','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(212,'P-017','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(213,'P-017','P-049','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(214,'P-017','P-057','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(215,'P-017','E-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(216,'P-018','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(217,'P-018','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(218,'P-018','M-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(219,'P-018','P-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(220,'P-018','P-034','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(221,'P-018','P-041','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(222,'P-019','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(223,'P-019','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(224,'P-019','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(225,'P-019','M-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(226,'P-019','P-020','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(227,'P-019','E-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(228,'P-019','P-032','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(229,'P-019','P-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(230,'P-019','P-035','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(231,'P-019','P-036','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(232,'P-019','M-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(233,'P-019','P-040','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(234,'P-019','P-041','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(235,'P-019','P-044','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(236,'P-019','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(237,'P-019','P-045','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(238,'P-019','P-050','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(239,'P-019','P-057','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(240,'P-019','P-064','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(241,'P-019','P-068','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(242,'P-019','P-069','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(243,'P-019','E-009','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(244,'P-020','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(245,'P-020','M-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(246,'P-030','P-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(247,'P-030','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(248,'P-031','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(249,'P-031','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(250,'P-031','P-015','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(251,'P-031','P-032','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(252,'P-032','P-003','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(253,'P-032','P-031','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(254,'P-032','F-002','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(255,'P-032','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(256,'P-033','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(257,'P-033','P-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(258,'P-033','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(259,'P-033','P-034','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(260,'P-034','P-010','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(261,'P-034','P-033','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(262,'P-034','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(263,'P-034','P-035','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(264,'P-035','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(265,'P-035','P-034','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(266,'P-036','P-016','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(267,'P-036','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(268,'P-036','P-037','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(269,'P-037','P-036','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(270,'P-037','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(271,'P-037','P-049','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(272,'P-038','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(273,'P-038','E-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(274,'P-038','P-007','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(275,'P-040','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(276,'P-040','P-008','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(277,'P-041','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(278,'P-041','P-018','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(279,'P-043','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(280,'P-043','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(281,'P-043','P-044','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(282,'P-043','P-049','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(283,'P-044','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(284,'P-044','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(285,'P-044','P-043','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(286,'P-044','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(287,'P-045','P-006','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(288,'P-045','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(289,'P-045','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(290,'P-046','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(291,'P-046','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(292,'P-046','P-045','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(293,'P-046','P-068','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(294,'P-046','P-070','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(295,'P-046','P-071','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(296,'P-049','P-043','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(297,'P-049','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(298,'P-049','P-037','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(299,'P-050','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(300,'P-051','P-005','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(301,'P-057','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(302,'P-057','P-017','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(303,'P-058','M-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(304,'P-058','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(305,'P-058','P-012','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(306,'P-058','P-059','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(307,'P-059','M-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(308,'P-059','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(309,'P-059','P-058','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(310,'P-059','P-064','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(311,'P-064','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(312,'P-064','P-059','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(313,'P-064','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(314,'P-064','P-065','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(315,'P-065','P-001','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(316,'P-065','P-064','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(317,'P-068','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(318,'P-068','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(319,'P-068','P-069','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(320,'P-068','P-070','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(321,'P-069','P-068','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(322,'P-069','P-019','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(323,'P-070','P-068','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(324,'P-070','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(325,'P-071','P-046','relates','semantic','forward',1.0,0.14,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(326,'E-005','P-005','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(327,'E-006','F-002','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(328,'E-006','F-020','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(329,'F-002','F-020','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(330,'M-001','P-001','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(331,'M-031','P-004','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(332,'P-008','P-030','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(333,'P-058','P-059','contradicts','tension','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(334,'M-031','P-004','applies','semantic','forward',1.0,0.16,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(335,'P-072','P-045','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(336,'P-045','P-072','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(337,'P-075','P-003','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(338,'P-003','P-075','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(339,'P-073','P-042','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(340,'P-042','P-073','same_family','semantic','forward',1.0,0.18,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(341,'M-031','P-003','same_mechanism','semantic','forward',3.091042453358316066e+00,0.6182,1,'','2027-01-01 07:35:33','2027-01-01 07:35:33');
INSERT INTO "edges" VALUES(342,'M-031','P-004','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(343,'P-002','P-030','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(344,'P-007','P-009','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(345,'F-002','F-020','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(346,'P-008','P-030','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(347,'M-001','P-001','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(348,'P-004','P-012','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(349,'P-058','P-059','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(350,'E-006','F-002','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(351,'P-033','P-034','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(352,'E-006','F-020','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(353,'F-010','P-011','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(354,'P-031','P-032','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(355,'P-005','P-007','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(356,'P-006','P-010','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(357,'P-005','P-030','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(358,'M-007','P-019','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(359,'E-004','P-002','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(360,'E-001','P-003','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(361,'E-003','P-008','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(362,'P-010','P-016','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(363,'E-005','P-005','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(364,'P-007','P-010','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(365,'P-006','P-007','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(366,'M-001','P-059','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(367,'M-001','P-058','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(368,'M-006','P-033','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(369,'P-002','P-005','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(370,'E-004','P-005','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(371,'P-001','P-059','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(372,'P-001','P-058','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(373,'P-009','P-010','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(374,'P-006','P-009','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(375,'M-031','P-001','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(376,'E-005','P-007','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(377,'P-036','P-072','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(378,'P-005','P-009','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(379,'E-002','P-031','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(380,'E-004','P-030','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(381,'P-010','P-034','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(382,'M-031','P-014','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(383,'E-003','P-005','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(384,'P-014','P-016','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(385,'E-006','P-037','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:34','2027-01-01 07:35:34');
INSERT INTO "edges" VALUES(386,'P-002','P-008','cooccurs','cooccur','forward',1.0,0.04,1,'','2027-01-01 07:35:35','2027-01-01 07:35:35');
CREATE TABLE evidence(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        node_key TEXT NOT NULL,
        source_id INTEGER NOT NULL,
        stance TEXT NOT NULL DEFAULT 'supports',
        quote TEXT NOT NULL DEFAULT '',
        locator TEXT NOT NULL DEFAULT '',
        weight REAL NOT NULL DEFAULT 1.0,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    );
CREATE TABLE findings(
        fid TEXT PRIMARY KEY,
        rule TEXT NOT NULL,
        level TEXT NOT NULL DEFAULT 'warn',
        detail TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT,
        updated_at TEXT
    );
CREATE TABLE impacts(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source_key TEXT NOT NULL,
        target_key TEXT NOT NULL,
        reason TEXT NOT NULL,
        source_ref TEXT NOT NULL,
        depth INTEGER NOT NULL DEFAULT 1,
        path TEXT NOT NULL DEFAULT '[]',
        status TEXT NOT NULL DEFAULT 'open',
        created_at TEXT NOT NULL,
        resolved_at TEXT,
        resolved_by TEXT,
        fp TEXT NOT NULL
    );
CREATE TABLE meta(
        key TEXT PRIMARY KEY,
        value TEXT
    );
INSERT INTO "meta" VALUES('schema_version','6');
INSERT INTO "meta" VALUES('created_at','2027-01-01 08:52:08');
INSERT INTO "meta" VALUES('demo_version','1.0.0');
INSERT INTO "meta" VALUES('demo_dataset','qMemory public demo');
INSERT INTO "meta" VALUES('demo_generated_at','2027-01-01');
INSERT INTO "meta" VALUES('demo_note','Sanitized demo: public research/method notes plus qMemory platform notes. No actual holdings, personal data, private links, or internal prompts.');
INSERT INTO "meta" VALUES('demo_counts','{"nodes": 89, "edges": 386, "uses": 3, "asserts": 1}');
CREATE TABLE nodes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL DEFAULT 'judgment',
        scope TEXT NOT NULL DEFAULT 'default',
        title TEXT,
        claim TEXT NOT NULL,
        body TEXT,
        trigger TEXT,
        tags TEXT NOT NULL DEFAULT '',
        entities TEXT NOT NULL DEFAULT '',
        stage TEXT NOT NULL DEFAULT 'active',
        as_of TEXT,
        falsified_by TEXT,
        verdict TEXT NOT NULL DEFAULT 'pending',
        confidence REAL NOT NULL DEFAULT 0.5,
        hits INTEGER NOT NULL DEFAULT 0,
        shown INTEGER NOT NULL DEFAULT 0,
        rejected INTEGER NOT NULL DEFAULT 0,
        last_used TEXT,
        revise_count INTEGER NOT NULL DEFAULT 0,
        supersedes TEXT,
        superseded_by TEXT,
        origin TEXT,
        escape_flag INTEGER NOT NULL DEFAULT 0,
        archived_at TEXT,
        archive_reason TEXT,
        brightness REAL NOT NULL DEFAULT 0,
        stars INTEGER NOT NULL DEFAULT 1,
        degree INTEGER NOT NULL DEFAULT 0,
        created_at TEXT,
        updated_at TEXT
    );
INSERT INTO "nodes" VALUES(1,'tpl.inv.daily_review','judgment','project','每日复盘只留结论与证伪条件','每个交易日盘后做一次复盘：先写今天的结论，再写「什么情况会证明我看错了」','复盘不是流水账；没有证伪条件的复盘不进入记忆。','复盘|盘后|交易日记','投研,纪律,demo','','active','2026-12-01','若按此流程复盘三个月仍写出无法证伪的结论则改流程','pending',0.5,0,7,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2027-01-01 08:35:16');
INSERT INTO "nodes" VALUES(2,'tpl.inv.hypothesis_first','judgment','project','先写假设，再找证据','研究先写假设，再找证据；证据分支持栏与反对栏，两栏都要填','只找支持证据是确认偏误。','假设|证据|确认偏误','投研,方法,demo','','active','2026-12-01','若两栏都填的研究仍不提高判断准确率则可简化','pending',0.5,0,2,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2026-12-31 17:09:44');
INSERT INTO "nodes" VALUES(3,'tpl.inv.source_grade','judgment','project','给信息来源分等级','每条信息标来源等级：公告 > 研报 > 媒体 > 传闻；低等级来源不单独成节点','来源等级写进 tags 或 body，方便日后复查。','来源|公告|研报|信息等级','投研,口径,demo','','active','2026-12-01','若低等级来源长期同样准确则等级无意义','pending',0.5,0,2,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2027-01-01 08:43:15');
INSERT INTO "nodes" VALUES(4,'tpl.inv.consensus_label','judgment','project','观点要标注共识还是少数派','记录观点时标注它属于市场共识还是少数派，并写清至少两家独立来源','单一卖方观点不能当判据。','共识|少数派|独立来源','投研,纪律,demo','','active','2026-12-01','若单一来源的准确率长期不低于交叉验证则本条可放松','pending',0.5,0,5,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2027-01-01 08:25:40');
INSERT INTO "nodes" VALUES(5,'tpl.inv.trigger_words','fact','project','投研知识的触发词写法','投研知识写触发词时放三类词：行业/板块名、公司或标的、指标或口径名','触发词用 | 分隔，例如「库存周期|补库存|库存」。','触发词|检索|指标','投研,方法,demo','','active','2026-12-01','若有关键词的条目召回率不高于无关键词的则改法','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2027-01-01 08:00:52');
INSERT INTO "nodes" VALUES(6,'tpl.inv.no_extrapolation','judgment','project','禁止拿指标历史轨迹做线性外推','禁止拿指标历史轨迹做线性外推；要建可逐环验证的因果传导结构','曲线继续向右画是最省事也最贵的一步。','外推|历史轨迹|因果传导','投研,纪律,demo','','active','2026-12-01','若线性外推在多数指标上稳定优于因果结构则可重评','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2026-12-31 10:21:00');
INSERT INTO "nodes" VALUES(7,'tpl.inv.review_rhythm','fact','project','周度回顾节奏','每周回顾一次：过期未复员的节点、到期断言、被修订的旧结论','qmemory verify + qmemory stat + qmemory audit。','周度|回顾|复员','投研,流程,demo','','active','2026-12-01','若不做周回顾而验证率不降则频率可放松','pending',0.5,0,2,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.2466,2,0,'2026-12-31 10:21:00','2026-12-31 22:16:02');
INSERT INTO "nodes" VALUES(8,'qm.switch','judgment','project','会话开关：AGENTS.md 里一行 `<!-- qMemory:on -->`（qMemory 独立，不依赖 qFra','会话开关：AGENTS.md 里一行 `<!-- qMemory:on -->`（qMemory 独立，不依赖 qFrame）','','qMemory|开关|注入','demo','','active','2026-12-31','若插件不再读这一行则证伪','pending',0.5,0,6,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3952,2,1,'2026-12-31 10:21:01','2027-01-01 07:12:00');
INSERT INTO "nodes" VALUES(9,'qm.asof','judgment','project','写知识必填 as_of + falsified_by；逃生阀 --no-falsified 会留 escape=1 痕','写知识必填 as_of + falsified_by；逃生阀 --no-falsified 会留 escape=1 痕','','as_of|falsified_by|必填','demo','','active','2026-12-31','若允许不填且无痕则证伪','pending',0.5,1,2,0,'2026-12-31 10:21:01',0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.4367,3,1,'2026-12-31 10:21:01','2026-12-31 22:23:30');
INSERT INTO "nodes" VALUES(10,'qm.shown_use','judgment','project','展示 ≠ 采用：search 只加 shown；use 才加 hits','展示 ≠ 采用：search 只加 shown；use 才加 hits','','展示|采用|shown|hits','demo','','active','2026-12-31','若 search 也加 hits 则证伪','pending',0.5,0,2,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3952,2,1,'2026-12-31 10:21:01','2027-01-01 08:43:15');
INSERT INTO "nodes" VALUES(11,'qm.scope','judgment','project','0.3 多域：profile / shared / project / harness 四层，gate 用加权 RRF ','0.3 多域：profile / shared / project / harness 四层，gate 用加权 RRF 合并','','多域|scope|profile|shared|harness','demo','','active','2026-12-31','若 gate 不做跨域合并则证伪','pending',0.5,1,4,0,'2026-12-31 10:21:01',0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.4388,3,2,'2026-12-31 10:21:01','2026-12-31 18:16:04');
INSERT INTO "nodes" VALUES(12,'qm.serve','judgment','project','qmemory serve 只绑 127.0.0.1 + X-QMemory-Token；--read-only 下写 ','qmemory serve 只绑 127.0.0.1 + X-QMemory-Token；--read-only 下写 403','','serve|管理台|token','demo','','active','2026-12-31','若默认监听公网或无 token 则证伪','pending',0.5,0,5,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3973,2,2,'2026-12-31 10:21:01','2027-01-01 07:12:00');
INSERT INTO "nodes" VALUES(13,'qm.audit_r04','judgment','project','审计 R04：52 条里 48 已修、5 条新发现（QM-53~57）','审计 R04：52 条里 48 已修、5 条新发现（QM-53~57）','','审计|R04|QM-53','demo','','active','2026-12-31','若 R04 判定与实际复跑不符则证伪','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3952,2,1,'2026-12-31 10:21:01','2026-12-31 19:12:35');
INSERT INTO "nodes" VALUES(14,'qm.bench','judgment','project','bench：36 题 recall@1 100%、hard 10 题 90%（同源回归基准，非第三方评测）','bench：36 题 recall@1 100%、hard 10 题 90%（同源回归基准，非第三方评测）','','bench|benchmark','demo','','active','2026-12-31','若见异即证伪','pending',0.5,0,0,1,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3952,2,1,'2026-12-31 10:21:01','2026-12-31 10:21:01');
INSERT INTO "nodes" VALUES(15,'qm.zero_dep','judgment','project','0 第三方依赖：只用 Python 标准库','0 第三方依赖：只用 Python 标准库','','依赖|stdlib','demo','','active','2026-12-31','若引入第三方依赖则证伪','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:qmemory',0,NULL,NULL,0.3952,2,1,'2026-12-31 10:21:01','2027-01-01 07:12:00');
INSERT INTO "nodes" VALUES(16,'E-001','entity','project','归母增速显著高于扣非增速（差 >10pp），差额必来自非经常性损益。这时「业绩好」是假的。','归母增速显著高于扣非增速（差 >10pp），差额必来自非经常性损益。这时「业绩好」是假的。','','看到归母净利增速时','demo,投研,认知','[归母, 扣非, 非经常性损益, 利润质量, 美的]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3255,2,11,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(17,'E-002','entity','project','累计数据会把拐点藏起来。看累计是「过去怎么样」，看单季才是「现在怎么样」。','累计数据会把拐点藏起来。看累计是「过去怎么样」，看单季才是「现在怎么样」。','','看到「前三季度 +XX%」时','demo,投研,认知','[累计, 单季, 增速, 拐点]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3255,2,11,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(18,'E-003','entity','project','ROE 只告诉你「资本回报率」，不告诉你「这个回报从哪来」。来源不稳定，高 ROE 就是幻觉。','ROE 只告诉你「资本回报率」，不告诉你「这个回报从哪来」。来源不稳定，高 ROE 就是幻觉。','','看到 ROE > 20% 时','demo,投研,认知','[ROE, 结构, 主营, 分部, 中谷]','active','2026-12-15','','pending',0.5,0,6,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3338,2,15,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(19,'E-004','entity','project','A 股大量公司只做年度分红，中期分 5% 是「意思一下」，不代表全年。用中期数据推全年，会低估。','A 股大量公司只做年度分红，中期分 5% 是「意思一下」，不代表全年。用中期数据推全年，会低估。','','判断高股息标的时','demo,投研,认知','[分红率, 中期分红, 分红, 陕西煤业]','active','2026-12-15','','pending',0.5,0,8,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3255,2,11,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(20,'E-005','entity','project','银行/保险有优先股和永续债，它们属于归母权益但**不属于普通股股东**。算 PB 必须先扣掉，否则分母虚高、PB 算低。','银行/保险有优先股和永续债，它们属于归母权益但**不属于普通股股东**。算 PB 必须先扣掉，否则分母虚高、PB 算低。','','算 PB 时','demo,投研,认知','[PB, 市净率, 净资产, 永续债, 优先股, 招行, 招商银行]','active','2026-12-15','','pending',0.5,864,346,0,'2026-12-17',0,NULL,NULL,'demo:research',1,NULL,NULL,0.7255,4,11,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(21,'E-006','entity','project','价格是结果，不是原因。价格跌破某条线，只说明「有人在这个价位卖」，不说明「基本面变了」。','价格是结果，不是原因。价格跌破某条线，只说明「有人在这个价位卖」，不说明「基本面变了」。','','价格线触发 / 想按纪律机械减仓时','demo,投研,认知','[纪律, 止损, 价格线, 减仓, 归因, 恒生, 触发, 恒生电子]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3255,2,11,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(22,'E-007','entity','project','**我在「不知道」的时候会先给出一个听起来合理的结论，然后才开始找证据。找证据的过程又会被那个结论带偏。**','**我在「不知道」的时候会先给出一个听起来合理的结论，然后才开始找证据。找证据的过程又会被那个结论带偏。**','','准备说「这是我改的」「这不是我改的」「这可能是偶发」「这两个没关系」时','demo,投研,认知','[先断言后查证, 反事实, A/B, 归因错误, 未验证结论]','active','2026-12-15','连续 20 次判断记录中，『先下结论再找证据且事后被推翻』的比例低于 10%，说明该偏差已不显著','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(23,'E-008','entity','project','事件后首个季报同比增速高的公司，相对全市场中位数的超额在T+60仅3.5到4.6pp（t=1.4到1.8，无效），到T+120/T+250才放大到9.5到22pp；8次事件7次同向。想在3个月内兑现的，不该用这个筛子。','事件后首个季报同比增速高的公司，相对全市场中位数的超额在T+60仅3.5到4.6pp（t=1.4到1.8，无效），到T+120/T+250才放大到9.5到22pp；8次事件7次同向。想在3个月内兑现的，不该用这个筛子。','','事件后首个季报同比增速高的公司，相对全市场中位数的超额在T+60仅3.5到4.6','demo,投研,认知','[pp, 不该用这个筛, 个月内兑现的, 事件后首个季, 位数的超额在, 到T, 想在, 才放大到]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3151,2,6,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(24,'E-009','entity','project','函数返回 0 到 1 的比值，展示时直接加百分号，会得到小 100 倍的数。这类错误不会报错、不会越界，0.1% 看起来就是个合法的小分位。唯一的防法是二级核对：换一种算法重算同一个量，两者差超过万分之一就说明有一边错了。','函数返回 0 到 1 的比值，展示时直接加百分号，会得到小 100 倍的数。这类错误不会报错、不会越界，0.1% 看起来就是个合法的小分位。唯一的防法是二级核对：换一种算法重算同一个量，两者差超过万分之一就说明有一边错了。','','函数返回 0 到 1 的比值，展示时直接加百分号，会得到小 100 倍的数。这类','demo,投研,认知','[不会越界, 两者差超过万, 二级核对, 会得到小, 倍的数, 函数返回, 分之一就说明, 合法的小分位]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(25,'E-INDEX','entity','project','判断前扫一遍——不是问「我会不会错」，是问「这五个具体动作我做了没有」。','判断前扫一遍——不是问「我会不会错」，是问「这五个具体动作我做了没有」。','','判断前自查 / 结论特别顺的时候','demo,投研,认知','[错误, 老毛病, 犯错, 陷阱, 复检, 自查]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3359,2,16,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(26,'F-001','entity','project','供给最紧的功率器件利润最差，过剩的电芯利润最好 → [[P-001]]','供给最紧的功率器件利润最差，过剩的电芯利润最好 → [[P-001]]','','想起「卡点不等于利润」时','demo,投研,事实','[储能, 电芯, PCS, 温控, 功率器件]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(27,'F-002','entity','project','收现率好但现金流负 → 问题在支出端，是「省钱型增长」不是需求恢复。','收现率好但现金流负 → 问题在支出端，是「省钱型增长」不是需求恢复。','','想起恒生电子时','demo,投研,事实','[恒生电子, 恒生, 600570, 金融IT]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(28,'F-010','entity','project','铝在景气高位，买铝股是赌价格维持，不是抄底。','铝在景气高位，买铝股是赌价格维持，不是抄底。','','判断铝/索通/天山时','demo,投研,事实','[天山铝业, 002532, 铝, 电解铝, 索通, 603612]','active','2026-12-15','','pending',0.5,0,8,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3171,2,7,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(29,'F-020','entity','project','恒生研发全额费用化，利润增长无水分。这是「不适用」型，最干净。','恒生研发全额费用化，利润增长无水分。这是「不适用」型，最干净。','','怀疑软件/医药公司靠资本化撑利润时','demo,投研,事实','[研发资本化, 开发支出, 恒生, 600570, 恒生电子]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3151,2,6,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(30,'M-001','entity','project','五步走——系统变化 → 画链 → 找卡点 → ≥3 轮检索验证 → 排公司。找到卡点不等于赚钱，还要看下游议价权。','五步走——系统变化 → 画链 → 找卡点 → ≥3 轮检索验证 → 排公司。找到卡点不等于赚钱，还要看下游议价权。','','研究一条产业链/主题时','demo,投研,方法','[产业链, 卡点, 拆解, 研究]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3234,2,10,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(31,'M-003','entity','project','取数接口的坑都不报错——返回值看着正常，错的却是数据本身。这五条必须在取数前过一遍。','取数接口的坑都不报错——返回值看着正常，错的却是数据本身。这五条必须在取数前过一遍。','','任何财务取数之前','demo,投研,方法','[取数, 字段, 接口, CQ3, 合并报表]','active','2026-12-15','五个静默坑中任一被证实在接口层会显式报错或返回空值（而非返回正常值），该条降级为普通错误','pending',0.5,0,24,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3317,2,14,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(32,'M-006','entity','project','一致预期不是共识，是最近一份研报','一致预期不是共识，是最近一份研报','','用一致预期/盈利预测做因子/卖方预测/预测家数/预测抖动/机构观点/PIT回测/几家券商覆盖','demo,投研,方法','[一致预期, 研报, 覆盖度, foreNum, 共识]','active','2026-12-15','统计全市场 foreNum 分布，若中位数≥3 且与后续预测修正方向的相关性显著，说明一致预期确实含多家信息','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.313,2,5,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(33,'M-007','entity','project','检索系统的失败几乎永远是「给太多」而不是「给太少」。判据是**区分度**，不是命中率。','检索系统的失败几乎永远是「给太多」而不是「给太少」。判据是**区分度**，不是命中率。','','写检索/召回/匹配逻辑时','demo,投研,方法','[检索, 召回, 停用词, 区分度, 假阳性]','active','2026-12-15','','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3171,2,7,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(34,'M-031','entity','project','周期利润是「分配来的」不是「赚出来的」','周期利润是「分配来的」不是「赚出来的」','','看周期股 ROE／看行业利润增速／看到「上游涨价下游承压」时','demo,投研,方法','[周期股, 煤炭, 有色, 化工, 航运, 铝, 养殖, 上下游, 供给]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3234,2,10,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(35,'M-033','entity','project','只写正确做法不足以防错，必须同时写下错的样子（反面样例），规则才会被执行。','只写正确做法不足以防错，必须同时写下错的样子（反面样例），规则才会被执行。','','只写正确做法不足以防错，必须同时写下错的样子（反面样例），规则才会被执行。','demo,投研,方法','[不足以防错, 反面样例, 只写正确做法, 必须同时写下, 规则才会被执, 错的样子]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(36,'P-001','entity','project','卡点≠利润：判断产业链某环节是否值得买时，要分「谁卡住了供给」与「谁拿得到利润」两件事——卡点在供给端不等于利润在手上','卡点≠利润：判断产业链某环节是否值得买时，要分「谁卡住了供给」与「谁拿得到利润」两件事——卡点在供给端不等于利润在手上','','判断产业链某个环节是否值得买时','demo,投研,原则','[卡点, 产业链, 供给, 涨价, 产能]','active','2026-12-15','','pending',0.5,2,2,0,'2026-12-17',0,NULL,NULL,'demo:research',1,NULL,NULL,0.4268,3,30,'2026-12-15','2026-12-17');
INSERT INTO "nodes" VALUES(37,'P-002','entity','project','股息率 = 支付率 ÷ PE。支付率高而 PE 低，才是真高息；支付率高但 PE 更低，可能是「过去高息」。','股息率 = 支付率 ÷ PE。支付率高而 PE 低，才是真高息；支付率高但 PE 更低，可能是「过去高息」。','','看到股息率 > 4% 时','demo,投研,原则','[高股息, 股息率, 分红, 红利]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3296,2,13,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(38,'P-003','entity','project','任何「净利增长」在采信之前，必须过三问。','任何「净利增长」在采信之前，必须过三问。','','任何「业绩好」的判断之前','demo,投研,原则','[利润质量, 业绩, 净利, 利润, 财报]','active','2026-12-15','有标的三年净利增长但三问全过不了（经营现金流为负、应收增速远超收入、非经常损益占比高），股价却长期跑赢','pending',0.5,0,20,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3546,2,25,'2026-12-15','2026-12-31');
INSERT INTO "nodes" VALUES(39,'P-004','entity','project','周期股的 ROE 由商品价格决定，不是经营能力。用 TTM ROE 排序周期股，等于在高位买最贵的。','周期股的 ROE 由商品价格决定，不是经营能力。用 TTM ROE 排序周期股，等于在高位买最贵的。','','判断煤炭/有色/化工/航运/生猪等周期股时','demo,投研,原则','[周期股, 煤炭, 有色, 化工, 航运, 铝, 钢铁, 猪, 生猪, 养殖, 猪价, PSY, 能繁母猪]','active','2026-12-15','','pending',0.5,0,8,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3463,2,21,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(40,'P-005','entity','project','R 公式里的 `ROE×(1−支付率)` 假设留存能按 ROE 再投出去。如果营收不增长，留存只是做大分母，反而压低 ROE。','R 公式里的 `ROE×(1−支付率)` 假设留存能按 ROE 再投出去。如果营收不增长，留存只是做大分母，反而压低 ROE。','','看到高 ROE + 低增长 + 低 PB 的标的时','demo,投研,原则','[银行, 招行, 招商银行, 600036, ROE, 留存, 分红]','active','2026-12-15','','pending',0.5,0,27,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.338,2,17,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(41,'P-006','entity','project','任何只用了**一个指标、一个时间窗、一个来源**得出的结论，都要问「换个维度还成立吗」。','任何只用了**一个指标、一个时间窗、一个来源**得出的结论，都要问「换个维度还成立吗」。','','任何「这个数很好」的结论之前','demo,投研,原则','[判断, 指标, 维度, 结论, 东财, 东方财富]','active','2026-12-15','给定一批「只用一个指标／一个窗口／一个来源」得出的结论，换维度后系统性反转的比例不高于随机（即单维度不构成系统偏差）','pending',0.5,0,29,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3817,2,38,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(42,'P-007','entity','project','5 只票不等于 5 个风险。若它们共享同一个因子（银行、资本市场 β），市值加权后就是一个仓位。','5 只票不等于 5 个风险。若它们共享同一个因子（银行、资本市场 β），市值加权后就是一个仓位。','','判断组合风险 / 仓位 / 是否分散时','demo,投研,原则','[组合, 集中度, 仓位, 风险, 分散, 招商银行, 招行, 银行, 东财, 东方财富]','active','2026-12-15','找到行业标签完全不同、日频相关长期低于 0.3，但组合回撤仍与单票几乎相同的一对标的，说明因子暴露不能由相关性刻画','pending',0.5,0,16,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3338,2,15,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(43,'P-008','entity','project','一个比率看起来「高」或「低」，先别判断——分子是什么、分母是什么、两者是不是同一口径。三个问题任何一个错，结论就反了。','一个比率看起来「高」或「低」，先别判断——分子是什么、分母是什么、两者是不是同一口径。三个问题任何一个错，结论就反了。','','算任何比例 / 倍数 / 占比 / 集中度时','demo,投研,原则','[比例, 分母, 口径, PB, ROE, ROEW, 字段口径, 接口, 集中度, 股息率, 估值, 占比, 倍数, 中谷]','active','2026-12-15','发现一批比率，分子分母口径不一致（如含／不含并表）但结论完全不受影响，说明口径错不必然导致结论错','pending',0.5,0,49,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3671,2,31,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(44,'P-009','entity','project','把大仓位拆成几只 A 股，降不了多少波动，只会把收益也一起换掉。集中真正放大的，是「这一只票自己出事」的风险，不是「市场跌」的风险。','把大仓位拆成几只 A 股，降不了多少波动，只会把收益也一起换掉。集中真正放大的，是「这一只票自己出事」的风险，不是「市场跌」的风险。','','判断集中度风险 / 要不要分散时','demo,投研,原则','[集中度, 分散, 相关性, 回撤, 波动, 组合, 仓位, 招行, 银行, 春秋, 春秋航空, 森马, 东财, 东方财富]','active','2026-12-15','全A反事实中，等权相对 84% 集中的回撤改善与篮内相关性无单调关系（秩相关不显著），或高相关组的改善幅度不低于低相关组','pending',0.5,0,14,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3296,2,13,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(45,'P-010','entity','project','券商的利润几乎全部由成交额和市场方向驱动，自己几乎没有定价权。买券商本质是买「市场会更好」这个赌注，不是买公司经营。','券商的利润几乎全部由成交额和市场方向驱动，自己几乎没有定价权。买券商本质是买「市场会更好」这个赌注，不是买公司经营。','','判断券商/金融IT能否买时，先问成交额在什么位置','demo,投研,原则','[券商, 经纪, 自营, 成交额, 东方财富, 东财]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3317,2,14,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(46,'P-011','entity','project','产业链上某个环节技术难、供给紧，不代表它赚钱。**利润池会落在议价能力最强、且扩产最受约束的那一环**——通常就在它的下游。','产业链上某个环节技术难、供给紧，不代表它赚钱。**利润池会落在议价能力最强、且扩产最受约束的那一环**——通常就在它的下游。','','判断周期链某个环节能不能赚到钱时，问「利润池在哪一环」','demo,投研,原则','[电解铝, 铝, 阳极, 利润池, 周期]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3296,2,13,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(47,'P-012','entity','project','看到能繁母猪存栏下降就以为要涨价，是周期里最常见的错误。**如果单头效率同时在提升，存栏降 10% 可能一头猪都没少出。**','看到能繁母猪存栏下降就以为要涨价，是周期里最常见的错误。**如果单头效率同时在提升，存栏降 10% 可能一头猪都没少出。**','','判断养殖/周期品见底时，先问「效率提升吃掉了多少去化」','demo,投研,原则','[猪周期, 生猪, 能繁母猪, PSY, 去化]','active','2026-12-15','出现一轮能繁存栏降幅与猪价涨幅高度同步（R²>0.7）且单头效率未提升的周期，说明「去化不涨价」不是通则','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3255,2,11,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(48,'P-013','entity','project','「这只股票属于猪周期」这句话没用。**要看它的收入里有多少真的暴露在那个变量上**——否则你买的可能根本不是你以为的东西。','「这只股票属于猪周期」这句话没用。**要看它的收入里有多少真的暴露在那个变量上**——否则你买的可能根本不是你以为的东西。','','判断某标的是否真代表某个主题时，先算纯度','demo,投研,原则','[敞口, 纯度, 牧原, 温氏, 中铝, 收入结构, 猪]','active','2026-12-15','','pending',0.5,0,3,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3213,2,9,'2026-12-15','2026-12-27');
INSERT INTO "nodes" VALUES(49,'P-014','entity','project','全市场利润 +X% 是个假象。**上游资源品 +30% 以上、中下游被挤压**，总量还行只说明权重偏上游，不代表经济好。','全市场利润 +X% 是个假象。**上游资源品 +30% 以上、中下游被挤压**，总量还行只说明权重偏上游，不代表经济好。','','看到全市场利润增速还行时，先拆上下游','demo,投研,原则','[上下游, 利润分化, 资源品, 中下游, 成本传导, 春秋, 航空, 航油]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3317,2,14,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(50,'P-015','entity','project','库存三年最低，铝价却没怎么动。**因为库存低这件事市场早就知道了——已经被定价的东西不会再涨。** 价格只对「预期之外」有反应。','库存三年最低，铝价却没怎么动。**因为库存低这件事市场早就知道了——已经被定价的东西不会再涨。** 价格只对「预期之外」有反应。','','看到「库存历史低位」这类说法时，问叙事走到哪了','demo,投研,原则','[库存, 叙事, 铝, 预期差, 价格]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3296,2,13,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(51,'P-016','entity','project','短期预测：方向可能对，幅度几乎必错','短期预测：方向可能对，幅度几乎必错','','写「下周/明日」这类短期预测时；复盘预测准确率时','demo,投研,原则','[幅度, 区间, 方向, 短期预测, 成交量, 相对强弱, 航油, 成交额, 东财]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3338,2,15,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(52,'P-017','entity','project','回测的敌人是静默偏差，不是模型不够好','回测的敌人是静默偏差，不是模型不够好','','做回测/验证策略/看到漂亮的回测曲线/怀疑因子有效时','demo,投研,原则','[回测, 偏差, 幸存者, 未来函数, 年化]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3505,2,23,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(53,'P-018','entity','project','缓存的价值判据是重取成本，不是容量','缓存的价值判据是重取成本，不是容量','','缓存/接口重复调用/too_large/该不该建表/该不该落盘/取数很慢/要不要存这份数据','demo,投研,原则','[缓存, 重取成本, too_large, 建表, 落盘]','active','2026-12-15','','pending',0.5,9,94,0,'2026-12-17',0,NULL,NULL,'demo:research',1,NULL,NULL,0.4642,3,14,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(54,'P-019','entity','project','最危险的不是报错，是「看起来正常」','最危险的不是报错，是「看起来正常」','','探针/体检/健康检查/监控/假阳性/表面正常/不报错/绿灯/静默失败/回测曲线漂亮','demo,投研,原则','[静默失败, 假阳性, 探针, 指标全绿, 不报错]','active','2026-12-15','出现一类系统，其报错率高但同时静默错误率显著低于随机（报错确实覆盖了主要故障）','pending',0.5,0,27,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.4026,3,48,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(55,'P-020','entity','project','一份虚报的清单，比一段有 bug 的代码危险得多——**代码坏了跑测试能发现，清单虚报会让未来的自己相信一件没做的事。**','一份虚报的清单，比一段有 bug 的代码危险得多——**代码坏了跑测试能发现，清单虚报会让未来的自己相信一件没做的事。**','','写已完成清单/进度汇报/待办状态时','demo,投研,原则','[清单, 状态, 自我汇报, 水分, 重生]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(56,'P-030','entity','project','比率先拆分母：所有比率信号都要问「分子动还是分母动」','比率先拆分母：所有比率信号都要问「分子动还是分母动」','','任何比率型指标（股息率／PB／ROE／PE／毛利率）出现「变好」或「变差」时','demo,投研,原则','[高股息, 股息率, 分红, 红利, 比例, 分母, 估值, PB, ROE]','active','2026-12-15','','pending',0.5,0,25,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3213,2,9,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(57,'P-031','entity','project','营收或利润「变好了」，先别信。它可能不是卖得好，而是**降价、省钱、借出去、或者把货挪了个地方**——四种都能让报表变好，四种都不可持续。','营收或利润「变好了」，先别信。它可能不是卖得好，而是**降价、省钱、借出去、或者把货挪了个地方**——四种都能让报表变好，四种都不可持续。','','任何「营收转正 / 利润企稳 / 拐点出现」的判断之前','demo,投研,原则','[以量补价, 砍费用, 放账, 压货, 营收转正, 应收账款, 销售费用, 存货, 合同负债, 毛利率, 拐点]','active','2026-12-15','找到一类报表改善，四问（降价／省钱／借出去／挪货）全部不成立，但次年经营仍失速，说明四问不完备','pending',0.5,0,3,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3234,2,10,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(58,'P-032','entity','project','经营现金流**单独看没有意义**——同样一个负数，可能表示「在扩张」、「在造假」、「在衰退」或「在省钱」，四种性质的动作完全相反。','经营现金流**单独看没有意义**——同样一个负数，可能表示「在扩张」、「在造假」、「在衰退」或「在省钱」，四种性质的动作完全相反。','','任何「现金流为负」或「现金流转正」的判断之前','demo,投研,原则','[经营现金流, 现金流, 收现率, 存货, 应收账款]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3213,2,9,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(59,'P-033','entity','project','**资金净流入不等于有人在托底。当流入量不足以对抗抛压时，价格照样跌，而这些接盘的钱第二天大概率认输离场——那才是加速下跌的开始。**','**资金净流入不等于有人在托底。当流入量不足以对抗抛压时，价格照样跌，而这些接盘的钱第二天大概率认输离场——那才是加速下跌的开始。**','','看到「主力资金净流入但股价下跌」时，或想判断「底部是否有承接」时','demo,投研,原则','[主力资金, 净流入, 净流出, 量价背离, 承接力, 分歧, 共识]','active','2026-12-15','','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3234,2,10,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(60,'P-034','entity','project','**缩量只说明"分歧消失"——卖的人少了，同时买的人也少了。它既不预示反弹，也不预示下跌，方向要等新信息。**','**缩量只说明"分歧消失"——卖的人少了，同时买的人也少了。它既不预示反弹，也不预示下跌，方向要等新信息。**','','看到「成交创地量」「缩量止跌」想判断是不是底部时','demo,投研,原则','[缩量, 地量, 成交额, 卖压, 分歧, 承接力]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3234,2,10,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(61,'P-035','entity','project','2026-11-20纽约黄金跌2%与美国三大指数同跌2%同时发生，不是避险失效而是资金无差别换现金的流动性收缩，美元指数103.9印证','2026-11-20纽约黄金跌2%与美国三大指数同跌2%同时发生，不是避险失效而是资金无差别换现金的流动性收缩，美元指数103.9印证','','2026-11-20纽约黄金跌2%与美国三大指数同跌2%同时发生，不是避险失效而','demo,投研,原则','[不是避险失效, 与美国三大指, 别换现金的流, 动性收缩, 印证, 同时发生, 数同跌, 纽约黄金跌]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(62,'P-036','entity','project','恐慌日资金躲进的防御标的（大盘跌≥0.8% 且板块超额≥2pp，n=55），次日胜率 40%、均值 −0.05%；超额<1pp 时胜率 56%、均值 +0.12%。胜率差 15pp 但均值差仅 0.2pp：抱团只说明钱今天躲进来，不说明明天还来。正确用法是拒绝线性外推，而不是反向做空','恐慌日资金躲进的防御标的（大盘跌≥0.8% 且板块超额≥2pp，n=55），次日胜率 40%、均值 −0.05%；超额<1pp 时胜率 56%、均值 +0.12%。胜率差 15pp 但均值差仅 0.2pp：抱团只说明钱今天躲进来，不说明明天还来。正确用法是拒绝线性外推，而不是反向做空','','恐慌日资金躲进的防御标的（大盘跌≥0.8% 且板块超额≥2pp，n=55），次日','demo,投研,原则','[pp, 不说明明天还, 且板块超额, 今天躲进来, 但均值差仅, 均值, 大盘跌, 恐慌日资金躲]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3171,2,7,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(63,'P-037','entity','project','把各板块上周涨跌幅与当日涨跌幅做横截面皮尔逊相关：|r|>0.8 是镜像反转（风格切换），|r|<0.3 是无序轮动。2026-11-23 实测 12 个链条 r=-0.92、斜率-0.79，证明当日是风格切换而非轮动；这个数字比任何盘面叙事都可靠，应在盘中就先算而不是事后归因','把各板块上周涨跌幅与当日涨跌幅做横截面皮尔逊相关：|r|>0.8 是镜像反转（风格切换），|r|<0.3 是无序轮动。2026-11-23 实测 12 个链条 r=-0.92、斜率-0.79，证明当日是风格切换而非轮动；这个数字比任何盘面叙事都可靠，应在盘中就先算而不是事后归因','','把各板块上周涨跌幅与当日涨跌幅做横截面皮尔逊相关：|r|>0.8 是镜像反转（风','demo,投研,原则','[个链条, 何盘面叙事都, 可靠, 实测, 应在盘中就先, 归因, 把各板块上周, 斜率]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3171,2,7,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(64,'P-038','entity','project','同一份当日涨跌幅数据换三个视角名字，仍只算1票；证据源不独立的交叉验证是伪交叉，必须作废。','同一份当日涨跌幅数据换三个视角名字，仍只算1票；证据源不独立的交叉验证是伪交叉，必须作废。','','同一份当日涨跌幅数据换三个视角名字，仍只算1票；证据源不独立的交叉验证是伪交叉，','demo,投研,原则','[个视角名字, 仍只算, 伪交叉, 同一份当日涨, 必须作废, 的交叉验证是, 证据源不独立, 跌幅数据换三]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3151,2,6,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(65,'P-040','entity','project','估值所用的价值量若本身是按假设算出来的（EV依赖投资回报假设、NAV依赖房价假设、拨备依赖不良演化假设），则低估值可能是假设尚未被修正的结果而非真实便宜；凡估值特别好看，先检查该价值量背后的假设离现实多远','估值所用的价值量若本身是按假设算出来的（EV依赖投资回报假设、NAV依赖房价假设、拨备依赖不良演化假设），则低估值可能是假设尚未被修正的结果而非真实便宜；凡估值特别好看，先检查该价值量背后的假设离现实多远','','估值所用的价值量若本身是按假设算出来的（EV依赖投资回报假设、NAV依赖房价假设','demo,投研,原则','[EV依赖投资, NAV依赖房, 价假设, 估值所用的价, 修正的结果而, 值量若本身是, 先检查该价值, 凡估值特别好]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.313,2,5,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(66,'P-041','entity','project','确认偏误的变体：不是寻找支持自己的证据，而是找到一个能自洽的解释就停止搜索；识别法是当自己觉得''这个解释通了''的那一刻正是最该再挖一层的时候，因为自洽只说明解释内部无矛盾，不说明解释为真','确认偏误的变体：不是寻找支持自己的证据，而是找到一个能自洽的解释就停止搜索；识别法是当自己觉得''这个解释通了''的那一刻正是最该再挖一层的时候，因为自洽只说明解释内部无矛盾，不说明解释为真','','确认偏误的变体：不是寻找支持自己的证据，而是找到一个能自洽的解释就停止搜索；识别','demo,投研,原则','[不是寻找支持, 不说明解释为, 因为自洽只说, 就停止搜索, 己觉得, 明解释内部无, 最该再挖一层, 的时候]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(67,'P-042','entity','project','对多口径主体（寿险/银行/集团），同一经济事实会同时记进TPL（市价）、OCI（久期）、CSM（未来）三本账；任何跨尺度的直接比较都会产生自相矛盾的数字（国寿2026前三季净利-46.7% vs 净资产+9.5%）。判读任何一家寿险公司前先问：这个数字是哪本账、哪个尺度。','对多口径主体（寿险/银行/集团），同一经济事实会同时记进TPL（市价）、OCI（久期）、CSM（未来）三本账；任何跨尺度的直接比较都会产生自相矛盾的数字（国寿2026前三季净利-46.7% vs 净资产+9.5%）。判读任何一家寿险公司前先问：这个数字是哪本账、哪个尺度。','','对多口径主体（寿险/银行/集团），同一经济事实会同时记进 TPL（市价）/OCI（久期）/CSM（未来）三本账；净利与净资产、OPAT 与归母净利走势相反时，先问这个数在哪本账','demo,投研,原则','[CSM, OCI, PL, vs, 三本账, 久期, 产生自相矛盾, 任何跨尺度的]','active','2026-12-15','','pending',0.5,0,12,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.313,2,5,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(68,'P-043','entity','project','用历史估值分位做买卖点择时，不产生选股 alpha，只产生减震效果：同一行业内 42 个标的实测，跑赢长期持有的占 59.5%，但二项检验 p≈0.29 不显著、期末净值均值反而更低（1.39 vs 1.61）。机制是它靠「跌惨后空仓躲跌」而不是「便宜时买入好公司」——跑赢的 19 个全部是买入持有本身就差的标的（命中率 100%），对长期上涨的标的则大幅跑输。所以对已确认值得长期持有的标的，套用历史分位择时会系统性少赚。','用历史估值分位做买卖点择时，不产生选股 alpha，只产生减震效果：同一行业内 42 个标的实测，跑赢长期持有的占 59.5%，但二项检验 p≈0.29 不显著、期末净值均值反而更低（1.39 vs 1.61）。机制是它靠「跌惨后空仓躲跌」而不是「便宜时买入好公司」——跑赢的 19 个全部是买入持有本身就差的标的（命中率 100%），对长期上涨的标的则大幅跑输。所以对已确认值得长期持有的标的，套用历史分位择时会系统性少赚。','','用历史估值分位做买卖点择时，不产生选股 alpha，只产生减震效果：同一行业内','demo,投研,原则','[alpha, vs, 不产生选股, 不显著, 个全部是买入, 个标的实测, 但二项检验, 位做买卖点择]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(69,'P-044','entity','project','一份导出的数值数组，若它的语义是「排序后的分布样本」而不是「带时间轴的历史序列」，那么任何把它按位置与时间对齐的回测都是无效的——而这种无效不报错、不崩溃、曲线还挺好看。实测：某数组 6187 个标的中 100% 严格升序，说明它是排序值；回测对它 reversed() 后与月度价格逐期对齐，等于用「第 i 高的数」配「第 i 个月的价格」，跑出的净值是随机配对的产物，据此得出的三个策略结论全部作废。判据：一个数组若两种语义都讲得通就一定会有人用错，结构上必须分开——带时间轴的和纯取值的要分成两个不同函数。','一份导出的数值数组，若它的语义是「排序后的分布样本」而不是「带时间轴的历史序列」，那么任何把它按位置与时间对齐的回测都是无效的——而这种无效不报错、不崩溃、曲线还挺好看。实测：某数组 6187 个标的中 100% 严格升序，说明它是排序值；回测对它 reversed() 后与月度价格逐期对齐，等于用「第 i 高的数」配「第 i 个月的价格」，跑出的净值是随机配对的产物，据此得出的三个策略结论全部作废。判据：一个数组若两种语义都讲得通就一定会有人用错，结构上必须分开——带时间轴的和纯取值的要分成两个不同函数。','','一份导出的数值数组，若它的语义是「排序后的分布样本」而不是「带时间轴的历史序列」','demo,投研,原则','[ed, revers, 一个数组若两, 一份导出的数, 不崩溃, 严格升序, 个月的价格, 个标的中]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(70,'P-045','entity','project','财务比率的合理区间由行业结构决定，用全市场统一阈值会系统性误判：在建工程/固定资产这一项，行业基线中位数从服装家纺 0.023 到生物制品 0.241，相差十倍。某服装公司该比率 0.6625，在服装家纺行业内是 95.3 分位（n=43），显著异常；但全市场统一阈值 0.8162 会漏掉它，改成行业分位阈值 0.5898 才抓得住。实测全市场 5273 只、9 条规则，行业分位阈值把「≥2 条规则命中」从 39.5% 压到 5.8%，可用性从噪音变成名单。','财务比率的合理区间由行业结构决定，用全市场统一阈值会系统性误判：在建工程/固定资产这一项，行业基线中位数从服装家纺 0.023 到生物制品 0.241，相差十倍。某服装公司该比率 0.6625，在服装家纺行业内是 95.3 分位（n=43），显著异常；但全市场统一阈值 0.8162 会漏掉它，改成行业分位阈值 0.5898 才抓得住。实测全市场 5273 只、9 条规则，行业分位阈值把「≥2 条规则命中」从 39.5% 压到 5.8%，可用性从噪音变成名单。','','财务比率的合理区间由行业结构决定，用全市场统一阈值会系统性误判：在建工程/固定资','demo,投研,原则','[业内是, 会漏掉它, 但全市场统一, 分位, 到生物制品, 压到, 变成名单, 可用性从噪音]','active','2026-12-15','','pending',0.5,0,2,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(71,'P-046','entity','project','一条筛查规则如果取数环节静默失败，它和「今天真的没有标的命中」在输出上是完全一样的——都只是「没有记录」。实测：某排雷器两条规则因为报表类型参数错误返回 0 行，在 18 天里从未触发过，而日志里看不出任何异常。判据：任何「命中数」类的空结果都必须能区分「查了没有」和「没查到」——规则要留执行痕迹（取数行数、失败计数），而不是只看最终命中清单。','一条筛查规则如果取数环节静默失败，它和「今天真的没有标的命中」在输出上是完全一样的——都只是「没有记录」。实测：某排雷器两条规则因为报表类型参数错误返回 0 行，在 18 天里从未触发过，而日志里看不出任何异常。判据：任何「命中数」类的空结果都必须能区分「查了没有」和「没查到」——规则要留执行痕迹（取数行数、失败计数），而不是只看最终命中清单。','','一条筛查规则如果取数环节静默失败，它和「今天真的没有标的命中」在输出上是完全一样','demo,投研,原则','[一条筛查规则, 今天真的没有, 任何, 全一样的, 出任何异常, 判据, 取数行数, 命中数]','active','2026-12-15','','pending',0.5,0,23,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3276,2,12,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(72,'P-049','entity','project','用逐日滚动的 h 日收益做因子检验时，相邻观测高度重叠，有效样本数只有 n/h，裸 t 值被系统性高估约 √h 倍（5 日约 2.2 倍、20 日约 4.5 倍）。实测：某个股资金流分位在控制动量后的 5 日偏 IC 裸 t = +3.29 看着显著，按重叠修正后降到 +1.47 并不显著——不做这一步就会得出「因子有效、可以进打分」的反向结论。做法：t_adj = t_raw / 根号h，并把修正后有效样本数一起报出来。','用逐日滚动的 h 日收益做因子检验时，相邻观测高度重叠，有效样本数只有 n/h，裸 t 值被系统性高估约 √h 倍（5 日约 2.2 倍、20 日约 4.5 倍）。实测：某个股资金流分位在控制动量后的 5 日偏 IC 裸 t = +3.29 看着显著，按重叠修正后降到 +1.47 并不显著——不做这一步就会得出「因子有效、可以进打分」的反向结论。做法：t_adj = t_raw / 根号h，并把修正后有效样本数一起报出来。','','用逐日滚动的 h 日收益做因子检验时，相邻观测高度重叠，有效样本数只有 n/h，','demo,投研,原则','[IC, adj, raw, 不做这一步就, 会得出, 估约, 值被系统性高, 做法]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3151,2,6,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(73,'P-050','entity','project','看到几次「没照规矩做」，若都当成同一个毛病去治，会全部治错。要分三种：①规矩写在文档里、人还是犯了，这是执行环节失效，解法是让工具产出正确格式、人只负责复制；②规矩压根没写下来，只是自己以为的默契，这是缺规矩，要补写成能回答是/否的句子，而不是写成「不要怎样」；③规矩写了但太抽象、没法判断眼下的情形算不算，要改写成动手前的一个自问句。这三类需要的改法互不通用。另：把「记不住」当病因时，可用干净上下文的小代理做隔离提问来证伪——若连文末的内容都能准确复述，病就不在篇幅上。','看到几次「没照规矩做」，若都当成同一个毛病去治，会全部治错。要分三种：①规矩写在文档里、人还是犯了，这是执行环节失效，解法是让工具产出正确格式、人只负责复制；②规矩压根没写下来，只是自己以为的默契，这是缺规矩，要补写成能回答是/否的句子，而不是写成「不要怎样」；③规矩写了但太抽象、没法判断眼下的情形算不算，要改写成动手前的一个自问句。这三类需要的改法互不通用。另：把「记不住」当病因时，可用干净上下文的小代理做隔离提问来证伪——若连文末的内容都能准确复述，病就不在篇幅上。','','看到几次「没照规矩做」，若都当成同一个毛病去治，会全部治错。要分三种：①规矩写在','demo,投研,原则','[下来, 不要怎样, 个毛病去治, 产出正确格式, 人只负责复制, 人还是犯了, 会全部治错, 前的一个自问]','active','2026-12-15','','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(74,'P-051','entity','project','VFA(浮动收费法)分红险的CSM只吸收有限幅度的不利变动;一旦单季不利变动超出CSM容量,超出部分直接确认为当期保险服务费用(亏损合同)。实测国寿2026Q3:保险服务费用同比+9.8%(五家唯一大幅高于收入+3.7%),即''桶见底''。判据:看到把CSM描述为缓冲垫/蓄水池时,必须追问容量多大、还剩多少。且折现率用即期曲线(国寿)比用60日均线(新华)传导更直接、缓冲更薄。','VFA(浮动收费法)分红险的CSM只吸收有限幅度的不利变动;一旦单季不利变动超出CSM容量,超出部分直接确认为当期保险服务费用(亏损合同)。实测国寿2026Q3:保险服务费用同比+9.8%(五家唯一大幅高于收入+3.7%),即''桶见底''。判据:看到把CSM描述为缓冲垫/蓄水池时,必须追问容量多大、还剩多少。且折现率用即期曲线(国寿)比用60日均线(新华)传导更直接、缓冲更薄。','','VFA(浮动收费法)分红险的CSM只吸收有限幅度的不利变动;一旦单季不利变动超出','demo,投研,原则','[M只吸收有限, M容量, VFA, 一旦单季不利, 且折现率用即, 亏损合同, 五家唯一大幅, 传导更直接]','active','2026-12-15','','pending',0.5,0,8,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(75,'P-057','entity','project','任何时序统计必须先在脚本里打印首尾日期，事件日早于序列起点要标无数据不参与统计；猪价序列只有2022起，却被当成2014-2026全历史，导致五个事件的基准值全错成同一个数','任何时序统计必须先在脚本里打印首尾日期，事件日早于序列起点要标无数据不参与统计；猪价序列只有2022起，却被当成2014-2026全历史，导致五个事件的基准值全错成同一个数','','任何时序统计必须先在脚本里打印首尾日期，事件日早于序列起点要标无数据不参与统计；','demo,投研,原则','[事件日早于序, 任何时序统计, 全历史, 列起点要标无, 却被当成, 导致五个事件, 必须先在脚本, 成同一个数]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(76,'P-058','entity','project','算力链的卡点不在「算力芯片」，在**光芯片**——而且是光芯片里最上游的那一环。','算力链的卡点不在「算力芯片」，在**光芯片**——而且是光芯片里最上游的那一环。','','研究算力链/光通信/光模块的卡点时','demo,投研,原则','[算力, 光芯片, EML, 卡点, 议价权]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3276,2,12,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(77,'P-059','entity','project','硫化锂确实是成本命门（占硫化物电解质成本的 77–80%〔SRC-56〕），','硫化锂确实是成本命门（占硫化物电解质成本的 77–80%〔SRC-56〕），','','研究固态电池/硫化锂/硫化物电解质的卡点时','demo,投研,原则','[固态电池, 硫化锂, 卡点, 产能过剩, 议价权]','active','2026-12-15','硫化锂均价跌至50万元/吨以下且头部厂商毛利率仍保持40%以上，则「不赚钱」判断被推翻','pending',0.5,0,5,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3296,2,13,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(78,'P-064','entity','project','涨价周期初期，上游若是Fabless/委外，晶圆代工与折旧成本先到、售价后到，毛利率反而下滑。判据：看折旧+代工成本是否见顶，不见顶不谈利润弹性。','涨价周期初期，上游若是Fabless/委外，晶圆代工与折旧成本先到、售价后到，毛利率反而下滑。判据：看折旧+代工成本是否见顶，不见顶不谈利润弹性。','','涨价周期初期，上游若是Fabless/委外，晶圆代工与折旧成本先到、售价后到，毛','demo,投研,原则','[bless, 上游若是Fa, 不见顶不谈利, 代工成本是否, 判据, 售价后到, 委外, 旧成本先到]','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(79,'P-065','entity','project','判断上游卡点能否变现，不看下游CR5数值而看采购行为：业主是否主动扩大供应商池、是否把大单拆成多份。储能实测：沙特12GWh招标27家入围、Masdar 19GWh拆给阳光7.5GWh+比亚迪11.275GWh，是采购行为上的分散信号。','判断上游卡点能否变现，不看下游CR5数值而看采购行为：业主是否主动扩大供应商池、是否把大单拆成多份。储能实测：沙特12GWh招标27家入围、Masdar 19GWh拆给阳光7.5GWh+比亚迪11.275GWh，是采购行为上的分散信号。','','判断上游卡点能否变现，不看下游CR5数值而看采购行为：业主是否主动扩大供应商池、','demo,投研,原则','[GWh, GWh拆给阳, GWh招标, Masdar, 不看下游CR, 业主是否主动, 储能实测, 判断上游卡点]','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(80,'P-066','entity','project','说「数据拿不到」之前，先给出「试过哪个接口、报什么错」','说「数据拿不到」之前，先给出「试过哪个接口、报什么错」','','判断某类数据「没有 / 拿不到 / 口径不齐」时；写「缺数据所以排不了」时；被告知「你用 API 试试」时','demo,投研,原则','[getFdmtMoStdItem, api_info, classifCD, 分部毛利率, 海外毛利率, parameter validation error, cached_api, 妙想MCP]','active','2026-12-15','','pending',0.5,0,12,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(81,'P-067','entity','project','必须靠人记住才生效的开关，等于没有','必须靠人记住才生效的开关，等于没有','','设计任何「可选参数/需要人记得用」的机制时；发现自己忘了某个流程时；写测试断言源码含某字面量时','demo,投研,原则','[with_memory, state_inject, loop.py, 五环, touch.jsonl, 默认值, 探针测试, MAX_ITEMS]','active','2026-12-15','','pending',0.5,0,5,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(82,'P-068','entity','project','一个检查逻辑写在独立脚本里，只要没人 import 或 subprocess 调用它，它从未运行过一次。判断它有没有生效，不能看文件在不在，要看日志最后一条是什么时候。文件躺在那里和规则在跑，从目录列表上完全看不出区别。','一个检查逻辑写在独立脚本里，只要没人 import 或 subprocess 调用它，它从未运行过一次。判断它有没有生效，不能看文件在不在，要看日志最后一条是什么时候。文件躺在那里和规则在跑，从目录列表上完全看不出区别。','','一个检查逻辑写在独立脚本里，只要没人 import 或 subprocess 调','demo,投研,原则','[cess, import, subpro, 一个检查逻辑, 一条是什么时, 一次, 不在, 不能看文件在]','active','2026-12-15','','pending',0.5,0,12,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3192,2,8,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(83,'P-069','entity','project','评估一个提醒机制好不好，不能看它召回率多高、注入了多少次——那些都能刷。只能看一件事：已经写在清单里的规则，还会不会照样犯。这个比例的起点往往是 100%，因为它衡量的正是机制失效时的样子。','评估一个提醒机制好不好，不能看它召回率多高、注入了多少次——那些都能刷。只能看一件事：已经写在清单里的规则，还会不会照样犯。这个比例的起点往往是 100%，因为它衡量的正是机制失效时的样子。','','评估一个提醒机制好不好，不能看它召回率多高、注入了多少次——那些都能刷。只能看一','demo,投研,原则','[不能看它召回, 只能看一件事, 因为它衡量的, 已经写在清单, 时的样子, 机制好不好, 正是机制失效, 注入了多少次]','active','2026-12-15','','pending',0.5,0,12,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(84,'P-070','entity','project','把一条规则放进每轮必读的位置，只是让它「有资格被看到」。从有资格到真的被用上，中间还隔着一层：读的时候会不会跳过、用的时候会不会想不起来。送达解决了前者，解决不了后者。判据管得住动作层的选择，管不到最后一步的呈现。','把一条规则放进每轮必读的位置，只是让它「有资格被看到」。从有资格到真的被用上，中间还隔着一层：读的时候会不会跳过、用的时候会不会想不起来。送达解决了前者，解决不了后者。判据管得住动作层的选择，管不到最后一步的呈现。','','把一条规则放进每轮必读的位置，只是让它「有资格被看到」。从有资格到真的被用上，中','demo,投研,原则','[中间还隔着一, 从有资格到真, 会想不起来, 会跳过, 位置, 作层的选择, 判据管得住动, 只是让它]','active','2026-12-15','','pending',0.5,0,1,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3109,2,4,'2026-12-15','2027-01-01');
INSERT INTO "nodes" VALUES(85,'P-071','entity','project','一次结构改动的完成标志不是「新东西能跑」，是「旧状态能回去」。回不去的时候，所有「改好了」都无法验证——因为你没法重来一遍做对照。所以改动前先留还原点、先备份要删的文件，这一步不是谨慎，是让结论可验证的前提。','一次结构改动的完成标志不是「新东西能跑」，是「旧状态能回去」。回不去的时候，所有「改好了」都无法验证——因为你没法重来一遍做对照。所以改动前先留还原点、先备份要删的文件，这一步不是谨慎，是让结论可验证的前提。','','一次结构改动的完成标志不是「新东西能跑」，是「旧状态能回去」。回不去的时候，所有','demo,投研,原则','[一次结构改动, 先备份要删的, 回不去的时候, 因为你没法重, 所以改动前先, 所有, 改好了, 文件]','active','2026-12-15','','pending',0.5,0,9,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(86,'P-072','entity','project','≥10 年的空间测算必须给三档（中位/5% 分位/95% 分位）并主动标注均值偏乐观，只给点估计等于把误差藏起来。实证：1976 年用当年参数预测后 50 年，实现值 48.31 落在均值 67.83 的 71% 处、且远高于 5% 分位 1.35——被称作「拟合异常好」的一次，均值仍比实现高 40%。所以点估计系统性地偏高，不是运气差。','≥10 年的空间测算必须给三档（中位/5% 分位/95% 分位）并主动标注均值偏乐观，只给点估计等于把误差藏起来。实证：1976 年用当年参数预测后 50 年，实现值 48.31 落在均值 67.83 的 71% 处、且远高于 5% 分位 1.35——被称作「拟合异常好」的一次，均值仍比实现高 40%。所以点估计系统性地偏高，不是运气差。','','长期预测|空间测算|十年|点估计|分位|目标价|市值空间|EM','demo,投研,原则','长期预测,点估计,分位,市值空间,均值,实现值','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3088,2,3,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(87,'P-073','entity','project','判断一个标的是什么资产，不看它有几块业务、哪块营收大，看哪一块在决定它的性质（利润来源/定价权/风险敞口）。决定性质的那一方易手，标签就要重贴——那不是同一家公司变强变弱，而是变成了另一类东西。','判断一个标的是什么资产，不看它有几块业务、哪块营收大，看哪一块在决定它的性质（利润来源/定价权/风险敞口）。决定性质的那一方易手，标签就要重贴——那不是同一家公司变强变弱，而是变成了另一类东西。','','性质|主要方面|资产分类|重贴标签|业务结构|易手|占营收','demo,投研,原则','性质,主要方面,定价权,利润来源,标签,易手','active','2026-12-15','','pending',0.5,0,4,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-28');
INSERT INTO "nodes" VALUES(88,'P-074','entity','project','「抓主要矛盾」只能当追问用，不能当方法用：原文只命令「要去找」，没给识别算法，定义是循环的（主要矛盾=规定其他矛盾的矛盾），例证全是历史事件。要把它落到可操作，得降一层问「谁在决定这件事的性质」（P-073）。','「抓主要矛盾」只能当追问用，不能当方法用：原文只命令「要去找」，没给识别算法，定义是循环的（主要矛盾=规定其他矛盾的矛盾），例证全是历史事件。要把它落到可操作，得降一层问「谁在决定这件事的性质」（P-073）。','','主要矛盾|抓主要矛盾|识别法|循环定义|矛盾分析','demo,投研,原则','主要矛盾,识别方法,循环定义,追问','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3026,2,0,'2026-12-15','2026-12-15');
INSERT INTO "nodes" VALUES(89,'P-075','entity','project','任何「N 年 M 倍」的故事，先算它要求的年化并对比基准再谈逻辑：10 年 10 倍=年化 25.9%，是 A 股 2005–2025 年化 10.4%、美股百年 10.1% 的 2.5 倍。先答凭什么超过基准 2.5 倍。这不是否定，是把「长期空间大」变成可证伪的算术。','任何「N 年 M 倍」的故事，先算它要求的年化并对比基准再谈逻辑：10 年 10 倍=年化 25.9%，是 A 股 2005–2025 年化 10.4%、美股百年 10.1% 的 2.5 倍。先答凭什么超过基准 2.5 倍。这不是否定，是把「长期空间大」变成可证伪的算术。','','十倍股|N年M倍|隐含年化|长期空间|复合增速|翻倍','demo,投研,原则','十倍股,隐含年化,复合增速,基准,长期空间','active','2026-12-15','','pending',0.5,0,0,0,NULL,0,NULL,NULL,'demo:research',1,NULL,NULL,0.3067,2,2,'2026-12-15','2026-12-15');
CREATE TABLE outcomes(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        node_key TEXT NOT NULL,
        horizon TEXT NOT NULL DEFAULT '1Y',
        evaluated_at TEXT NOT NULL,
        outcome TEXT NOT NULL,
        return_pct REAL,
        benchmark_return_pct REAL,
        alpha_pct REAL,
        max_drawdown_pct REAL,
        catalyst_hit INTEGER,
        note TEXT NOT NULL DEFAULT '',
        source_id INTEGER,
        created_at TEXT NOT NULL
    );
CREATE TABLE reviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL,
        assert_id INTEGER,
        decision TEXT NOT NULL,
        evidence TEXT NOT NULL DEFAULT '',
        note TEXT NOT NULL DEFAULT '',
        actor TEXT NOT NULL DEFAULT 'user',
        requested_by TEXT NOT NULL DEFAULT 'user',
        previous_verdict TEXT,
        next_verdict TEXT,
        due_after TEXT,
        confidence_after REAL,
        request_id TEXT UNIQUE,
        created_at TEXT NOT NULL
    );
CREATE TABLE sources(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fp TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL DEFAULT 'note',
        title TEXT NOT NULL,
        publisher TEXT NOT NULL DEFAULT '',
        url TEXT NOT NULL DEFAULT '',
        published_at TEXT,
        ingested_at TEXT NOT NULL,
        grade TEXT NOT NULL DEFAULT 'C',
        tags TEXT NOT NULL DEFAULT '',
        content TEXT NOT NULL DEFAULT '',
        created_at TEXT,
        updated_at TEXT
    );
CREATE TABLE uses(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT NOT NULL,
        used_at TEXT NOT NULL,
        purpose TEXT NOT NULL DEFAULT '',
        outcome TEXT NOT NULL DEFAULT 'accepted',
        right INTEGER,
        judged_at TEXT
    );
INSERT INTO "uses" VALUES(1,'qm.asof','2026-12-31 10:21:01','','accepted',NULL,NULL);
INSERT INTO "uses" VALUES(2,'qm.scope','2026-12-31 10:21:01','','accepted',NULL,NULL);
INSERT INTO "uses" VALUES(3,'qm.bench','2026-12-31 10:21:01','','rejected',NULL,NULL);
CREATE INDEX idx_nodes_kind ON nodes(kind);
CREATE INDEX idx_nodes_stage ON nodes(stage);
CREATE INDEX idx_nodes_scope ON nodes(scope);
CREATE INDEX idx_edges_a ON edges(a);
CREATE INDEX idx_edges_b ON edges(b);
CREATE INDEX idx_edges_kind4 ON edges(kind4);
CREATE INDEX idx_uses_key ON uses(key);
CREATE INDEX idx_asserts_status ON asserts(status);
CREATE INDEX idx_candidates_status ON candidates(status);
CREATE INDEX idx_findings_status ON findings(status);
CREATE INDEX idx_reviews_key ON reviews(key);
CREATE INDEX idx_reviews_assert ON reviews(assert_id);
CREATE INDEX idx_reviews_created ON reviews(created_at);
CREATE INDEX idx_impacts_target ON impacts(target_key, status);
CREATE INDEX idx_impacts_source ON impacts(source_key, status);
CREATE UNIQUE INDEX idx_impacts_open ON impacts(fp) WHERE status='open';
CREATE INDEX idx_sources_kind ON sources(kind);
CREATE INDEX idx_sources_published ON sources(published_at);
CREATE INDEX idx_evidence_node ON evidence(node_key);
CREATE INDEX idx_evidence_source ON evidence(source_id);
CREATE INDEX idx_evidence_stance ON evidence(stance);
CREATE INDEX idx_outcomes_node ON outcomes(node_key, horizon);
CREATE INDEX idx_outcomes_eval ON outcomes(evaluated_at);
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('nodes',89);
INSERT INTO "sqlite_sequence" VALUES('edges',386);
INSERT INTO "sqlite_sequence" VALUES('uses',3);
INSERT INTO "sqlite_sequence" VALUES('asserts',1);
COMMIT;
