PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projetos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    cliente TEXT NOT NULL,
    pdf_arquivo TEXT,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pecas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    projeto_id INTEGER,
    codigo_peca TEXT NOT NULL,
    nome_peca TEXT NOT NULL,
    localizacao TEXT NOT NULL,
    FOREIGN KEY (projeto_id) REFERENCES projetos(id) ON DELETE CASCADE
);

/* Dados de exemplo opcionais */
INSERT INTO projetos (codigo, nome, cliente, pdf_arquivo, status)
    VALUES ('PRJ-001', 'Reforma Refeitório', 'Metalúrgica ABC', 'projeto_refeitorio.pdf', 'ENTRADA');

INSERT INTO pecas (projeto_id, codigo_peca, nome_peca, localizacao)
    VALUES (1, 'VIG-102', 'Viga Metálica Principal', 'Almoxarifado Central');

INSERT INTO pecas (projeto_id, codigo_peca, nome_peca, localizacao)
    VALUES (1, 'PIL-201', 'Pilar de Sustentação A', 'Corte / Fábrica');