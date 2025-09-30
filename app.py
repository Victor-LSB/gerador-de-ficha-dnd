import os
import json
from flask import Flask, request, render_template, send_from_directory, redirect, url_for
from fpdf import FPDF

# Configuração inicial do Flask
app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Garante que a pasta de uploads exista
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Classe para facilitar a criação do PDF
class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 12)
        self.cell(0, 10, 'Ficha de Personagem D&D 5e', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}', 0, 0, 'C')

    def chapter_title(self, title):
        self.set_font('Arial', 'B', 14)
        self.cell(0, 10, title, 0, 1, 'L')
        self.ln(4)

    def chapter_body(self, text):
        self.set_font('Arial', '', 12)
        self.multi_cell(0, 7, text)
        self.ln()
        
    def two_columns(self, text1, text2):
        self.set_font('Arial', '', 12)
        width_col1 = self.w / 2 - 15
        self.multi_cell(width_col1, 7, text1, 0, 'L')
        # Seta a posição para a segunda coluna
        self.set_y(self.get_y() - self.font_size * (text1.count('\n') + 1) -2)
        self.set_x(width_col1 + 20)
        self.multi_cell(width_col1, 7, text2, 0, 'L')
        self.ln()


def create_character_pdf(json_path):
    """Lê o arquivo JSON e gera um PDF com os dados do personagem."""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Extraindo dados do JSON
    char_name = data.get('name', 'N/A').replace("(copy)", "").strip()
    race = data.get('race', {}).get('raceId', 'N/A').replace('-', ' ').title()
    background = data.get('background', {}).get('backgroundId', 'N/A').title()
    
    jobs = data.get('jobs', [])
    if jobs:
        class_info = jobs[0]
        level = class_info.get('level', 'N/A')
        class_name = class_info.get('jobId', 'N/A').title()
        archetype = class_info.get('archetypeId', 'N/A').split('_')[-1].replace('-', ' ').title()
    else:
        level, class_name, archetype = 'N/A', 'N/A', 'N/A'

    # --- Inicia a criação do PDF ---
    pdf = PDF()
    pdf.add_page()

    # Título com o nome do personagem
    pdf.set_font('Arial', 'B', 20)
    pdf.cell(0, 10, char_name, 0, 1, 'C')
    pdf.ln(5)

    # Informações Gerais
    pdf.chapter_title('Visão Geral')
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, f"Raça: {race}\nClasse: {class_name} (Arquétipo: {archetype})\nNível: {level}\nBackground: {background}")
    pdf.ln(5)

    # Atributos
    pdf.chapter_title('Atributos')
    attrs = {
        'Força': data.get('strength', {}).get('score', 0),
        'Destreza': data.get('dexterity', {}).get('score', 0),
        'Constituição': data.get('constitution', {}).get('score', 0),
        'Inteligência': data.get('intelligence', {}).get('score', 0),
        'Sabedoria': data.get('wisdom', {}).get('score', 0),
        'Carisma': data.get('charisma', {}).get('score', 0),
    }
    
    attr_text1 = ""
    attr_text2 = ""
    i = 0
    for attr, score in attrs.items():
        mod = (score - 10) // 2
        mod_str = f"+{mod}" if mod >= 0 else str(mod)
        line = f"{attr}: {score} ({mod_str})\n"
        if i < 3:
            attr_text1 += line
        else:
            attr_text2 += line
        i += 1
    
    pdf.two_columns(attr_text1.strip(), attr_text2.strip())
    
    # Habilidades e Proficiências
    pdf.chapter_title('Perícias e Proficiências')
    skills = [s['typeName'].replace('_', ' ').title() for s in data.get('skills', []) if s.get('proficiencyName') == 'FULL']
    languages = [p['name'] for p in data.get('proficiencies', []) if p.get('typeName') == 'LANGUAGE']

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Perícias:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ', '.join(sorted(skills)))
    pdf.ln(2)
    
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Idiomas:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ', '.join(sorted(languages)))
    pdf.ln(5)


    # Magias
    pdf.chapter_title('Magias Conhecidas')
    spells = data.get('spells', [])
    cantrips = sorted([s['name'] for s in spells if s.get('level') == 0])
    lvl1_spells = sorted([s['name'] for s in spells if s.get('level') == 1])
    lvl2_spells = sorted([s['name'] for s in spells if s.get('level') == 2])
    lvl3_spells = sorted([s['name'] for s in spells if s.get('level') == 3])
    
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Truques:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ", ".join(cantrips) if cantrips else "Nenhum")
    pdf.ln(2)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Nível 1:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ", ".join(lvl1_spells) if lvl1_spells else "Nenhum")
    pdf.ln(2)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Nível 2:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ", ".join(lvl2_spells) if lvl2_spells else "Nenhum")
    pdf.ln(2)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 7, "Nível 3:", 0, 1)
    pdf.set_font('Arial', '', 12)
    pdf.multi_cell(0, 7, ", ".join(lvl3_spells) if lvl3_spells else "Nenhum")
    
    # Salvar o PDF
    pdf_filename = f"{char_name.replace(' ', '_')}_ficha.pdf"
    pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], pdf_filename)
    pdf.output(pdf_path)
    
    return pdf_filename


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Verifica se um arquivo foi enviado
        if 'file' not in request.files:
            return "Nenhum arquivo enviado!", 400
        
        file = request.files['file']
        
        # Verifica se o nome do arquivo está vazio
        if file.filename == '':
            return "Nenhum arquivo selecionado!", 400

        if file and (file.filename.endswith('.cah') or file.filename.endswith('.json')):
            filename = file.filename
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            try:
                # Gera o PDF a partir do arquivo salvo
                pdf_filename = create_character_pdf(filepath)
                # Redireciona para a rota de download
                return redirect(url_for('download_file', filename=pdf_filename))
            except Exception as e:
                # Retorna uma mensagem de erro se algo der errado
                print(f"Erro: {e}")
                return "Ocorreu um erro ao processar o arquivo. Verifique se o formato é válido.", 500

    return render_template('index.html')


@app.route('/uploads/<filename>')
def download_file(filename):
    # Envia o arquivo gerado para o usuário fazer o download
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)