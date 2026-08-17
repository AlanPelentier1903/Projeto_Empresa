import sqlite3
import os
import argparse
import sys

DB = 'sistema.db'
SCHEMA = 'schema.sql'

def init_db(force=False):
    if force and os.path.exists(DB):
        os.remove(DB)
        print("Arquivo antigo removido (--force).")
    if not os.path.exists(SCHEMA):
        print("schema.sql não encontrado. Crie o arquivo schema.sql na raiz do projeto.")
        sys.exit(1)
    conn = sqlite3.connect(DB)
    with open(SCHEMA, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.close()
    print("Banco inicializado com sucesso:", DB)

if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Inicializa o banco SQLite a partir de schema.sql')
    p.add_argument('--force', action='store_true', help='Apaga o banco existente antes de criar')
    args = p.parse_args()
    init_db(force=args.force)