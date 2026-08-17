from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import os
from werkzeug.utils import secure_filename
import uuid

app = Flask(__name__)
app.secret_key = 'troque_esta_chave_para_algo_secreto'  # troque para algo seguro em produção

DATABASE = 'sistema.db'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

# Upload folder (caminho absoluto dentro do projeto)
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# garante a pasta exista
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn

@app.route('/')
def index():
    # parâmetros de filtro/página
    aba = request.args.get('aba', 'ENTRADA').upper()
    busca = request.args.get('busca', '').strip()
    cliente = request.args.get('cliente', '').strip()
    projeto_codigo = request.args.get('projeto_codigo', '').strip()
    codigo_peca = request.args.get('codigo_peca', '').strip()
    localizacao = request.args.get('localizacao', '').strip()
    view_pdf = request.args.get('view_pdf', '').strip() or None

    conn = get_db_connection()

    # Primeiro: se houve algo na busca, tentamos encontrar uma correspondência EXATA (case-insensitive)
    highlight_id = None
    selected_pdf = None
    mostra_painel_pdf = False
    exact_found = None

    if busca:
        exact_sql = """
        SELECT 
          pecas.id AS peca_id,
          pecas.codigo_peca,
          pecas.nome_peca,
          pecas.localizacao,
          projetos.id AS proj_id,
          projetos.codigo AS proj_codigo,
          projetos.nome AS proj_nome,
          projetos.cliente AS proj_cliente,
          projetos.pdf_arquivo,
          projetos.status
        FROM pecas
        JOIN projetos ON pecas.projeto_id = projetos.id
        WHERE pecas.codigo_peca = ? COLLATE NOCASE
           OR projetos.codigo = ? COLLATE NOCASE
           OR projetos.cliente = ? COLLATE NOCASE
        LIMIT 1
        """
        exact_found = conn.execute(exact_sql, (busca, busca, busca)).fetchone()
        if exact_found:
            # Se encontramos exata, vamos filtrar a listagem para mostrar apenas essa peça
            highlight_id = exact_found['peca_id']
            selected_pdf = exact_found['pdf_arquivo'] if exact_found['pdf_arquivo'] else None
            mostra_painel_pdf = bool(selected_pdf)

    # Monta a query principal. Se exact_found, retornaremos apenas a peça encontrada.
    base_sql = """
    SELECT 
      pecas.id AS peca_id,
      pecas.codigo_peca,
      pecas.nome_peca,
      pecas.localizacao,
      projetos.id AS proj_id,
      projetos.codigo AS proj_codigo,
      projetos.nome AS proj_nome,
      projetos.cliente AS proj_cliente,
      projetos.pdf_arquivo,
      projetos.status
    FROM pecas
    JOIN projetos ON pecas.projeto_id = projetos.id
    """

    where = []
    params = []

    # Se exact_found: força filtro por pecas.id
    if exact_found:
        where.append("pecas.id = ?")
        params.append(highlight_id)
    else:
        if aba:
            where.append("projetos.status = ?")
            params.append(aba)
        # OBS: busca será usada como filtro quando não houver correspondência exata.
        if busca:
            # Aqui usamos busca parcial para filtro de resultados; a lógica de correspondência exata já foi avaliada acima.
            q = f"%{busca}%"
            where.append("(projetos.codigo LIKE ? OR projetos.nome LIKE ? OR projetos.cliente LIKE ? OR pecas.codigo_peca LIKE ? OR pecas.nome_peca LIKE ? OR pecas.localizacao LIKE ?)")
            params.extend([q, q, q, q, q, q])
        if cliente:
            where.append("projetos.cliente LIKE ?")
            params.append(f"%{cliente}%")
        if projeto_codigo:
            where.append("projetos.codigo LIKE ?")
            params.append(f"%{projeto_codigo}%")
        if codigo_peca:
            where.append("pecas.codigo_peca LIKE ?")
            params.append(f"%{codigo_peca}%")
        if localizacao:
            where.append("pecas.localizacao LIKE ?")
            params.append(f"%{localizacao}%")

    sql = base_sql
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY projetos.id DESC, pecas.id DESC"

    dados = conn.execute(sql, params).fetchall()

    # Prioriza view_pdf (botão "Ver") se informado
    if view_pdf and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], view_pdf)):
        selected_pdf = view_pdf
        mostra_painel_pdf = True
    else:
        # selected_pdf já configurado a partir de exact_found quando aplicável
        pass

    conn.close()

    return render_template('index.html',
                           dados=dados,
                           aba_atual=aba,
                           busca=busca,
                           cliente=cliente,
                           projeto_codigo=projeto_codigo,
                           codigo_peca=codigo_peca,
                           localizacao=localizacao,
                           mostra_painel_pdf=mostra_painel_pdf,
                           selected_pdf=selected_pdf,
                           highlight_id=highlight_id)

@app.route('/cadastrar', methods=['POST'])
def cadastrar():
    codigo = request.form.get('codigo', '').strip()
    cliente = request.form.get('cliente', '').strip()
    nome_projeto = request.form.get('nome_projeto', '').strip()
    codigo_peca = request.form.get('codigo_peca', '').strip()
    nome_peca = request.form.get('nome_peca', '').strip()
    localizacao = request.form.get('localizacao', '').strip()
    status = request.form.get('status', 'ENTRADA').upper()

    pdf_arquivo = request.files.get('pdf_arquivo')
    nome_arquivo_salvo = None

    if pdf_arquivo and pdf_arquivo.filename != '':
        if allowed_file(pdf_arquivo.filename):
            safe_name = secure_filename(pdf_arquivo.filename)
            unique_name = f"{uuid.uuid4().hex}_{safe_name}"
            caminho_salvar = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
            pdf_arquivo.save(caminho_salvar)
            nome_arquivo_salvo = unique_name
        else:
            flash('Formato de arquivo não permitido. Use PDF, PNG, JPG.', 'danger')
            return redirect(url_for('index', aba=status))

    conn = get_db_connection()
    try:
        projeto = conn.execute('SELECT id, pdf_arquivo FROM projetos WHERE codigo = ?', (codigo,)).fetchone()
        if projeto:
            projeto_id = projeto['id']
            # se houver novo arquivo, substitui no registro
            if nome_arquivo_salvo:
                antigo = projeto['pdf_arquivo']
                if antigo:
                    caminho_antigo = os.path.join(app.config['UPLOAD_FOLDER'], antigo)
                    try:
                        if os.path.exists(caminho_antigo):
                            os.remove(caminho_antigo)
                    except Exception as e:
                        print("Erro removendo antigo:", e)
                conn.execute('UPDATE projetos SET status = ?, pdf_arquivo = ? WHERE id = ?', (status, nome_arquivo_salvo, projeto_id))
            else:
                conn.execute('UPDATE projetos SET status = ? WHERE id = ?', (status, projeto_id))
        else:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO projetos (codigo, nome, cliente, pdf_arquivo, status)
                VALUES (?, ?, ?, ?, ?)
            """, (codigo, nome_projeto, cliente, nome_arquivo_salvo, status))
            projeto_id = cursor.lastrowid

        if projeto_id:
            conn.execute("""
                INSERT INTO pecas (projeto_id, codigo_peca, nome_peca, localizacao)
                VALUES (?, ?, ?, ?)
            """, (projeto_id, codigo_peca, nome_peca, localizacao))

        conn.commit()
        flash(f"Sucesso! Projeto {codigo} e peça {nome_peca} cadastrados.", 'success')
    except Exception as e:
        conn.rollback()
        flash(f"Erro ao cadastrar: {e}", 'danger')
    finally:
        conn.close()

    return redirect(url_for('index', aba=status))

# ROTA PARA EDITAR PROJETO (nome do cliente, nome do projeto e substituir PDF)
@app.route('/editar_projeto', methods=['POST'])
def editar_projeto():
    projeto_id = request.form.get('projeto_id')
    nome_projeto = request.form.get('nome_projeto', '').strip()
    cliente = request.form.get('cliente', '').strip()
    aba_atual = request.form.get('aba_atual', 'ENTRADA')

    if not projeto_id:
        flash('Projeto não informado.', 'danger')
        return redirect(url_for('index', aba=aba_atual))

    conn = get_db_connection()
    try:
        projeto = conn.execute('SELECT pdf_arquivo FROM projetos WHERE id = ?', (projeto_id,)).fetchone()
        current_pdf = projeto['pdf_arquivo'] if projeto else None

        novo_arquivo = request.files.get('pdf_arquivo')
        nome_arquivo_salvo = None
        if novo_arquivo and novo_arquivo.filename != '':
            if allowed_file(novo_arquivo.filename):
                safe_name = secure_filename(novo_arquivo.filename)
                unique_name = f"{uuid.uuid4().hex}_{safe_name}"
                caminho_salvar = os.path.join(app.config['UPLOAD_FOLDER'], unique_name)
                novo_arquivo.save(caminho_salvar)
                nome_arquivo_salvo = unique_name

                # tenta remover arquivo antigo se existir
                if current_pdf:
                    caminho_antigo = os.path.join(app.config['UPLOAD_FOLDER'], current_pdf)
                    try:
                        if os.path.exists(caminho_antigo):
                            os.remove(caminho_antigo)
                    except Exception as e:
                        print(f"Erro ao remover arquivo antigo: {e}")
            else:
                flash('Formato de arquivo não permitido. Use PDF, PNG ou JPG.', 'danger')
                conn.close()
                return redirect(url_for('index', aba=aba_atual))

        if nome_arquivo_salvo:
            conn.execute('UPDATE projetos SET nome = ?, cliente = ?, pdf_arquivo = ? WHERE id = ?',
                         (nome_projeto, cliente, nome_arquivo_salvo, projeto_id))
        else:
            conn.execute('UPDATE projetos SET nome = ?, cliente = ? WHERE id = ?',
                         (nome_projeto, cliente, projeto_id))

        conn.commit()
        flash('Projeto atualizado com sucesso.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao atualizar projeto: {e}', 'danger')
    finally:
        conn.close()

    return redirect(url_for('index', aba=aba_atual))

@app.route('/atualizar', methods=['POST'])
def atualizar():
    peca_id = request.form.get('peca_id')
    nova_localizacao = request.form.get('localizacao')
    novo_status = request.form.get('status')
    aba_atual = request.form.get('aba_atual', 'ENTRADA')

    conn = get_db_connection()

    if peca_id and nova_localizacao:
        conn.execute('UPDATE pecas SET localizacao = ? WHERE id = ?', (nova_localizacao, peca_id))

        peca = conn.execute('SELECT projeto_id FROM pecas WHERE id = ?', (peca_id,)).fetchone()

        if peca and novo_status:
            conn.execute('UPDATE projetos SET status = ? WHERE id = ?', (novo_status, peca['projeto_id']))
            aba_atual = novo_status

        conn.commit()

    conn.close()
    flash('Alterações salvas com sucesso.', 'success')
    return redirect(url_for('index', aba=aba_atual))

@app.route('/excluir_peca', methods=['POST'])
def excluir_peca():
    peca_id = request.form.get('peca_id')
    aba_atual = request.form.get('aba_atual', 'ENTRADA')

    if peca_id:
        conn = get_db_connection()
        conn.execute('DELETE FROM pecas WHERE id = ?', (peca_id,))
        conn.commit()
        conn.close()
        flash('Peça excluída com sucesso.', 'success')

    return redirect(url_for('index', aba=aba_atual))

if __name__ == '__main__':
    app.run(debug=True)