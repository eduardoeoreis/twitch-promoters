from flask import Flask, render_template, request, jsonify
from bot import run_bot, connect_google_sheets
import traceback

app = Flask(__name__)

@app.route('/')
def index():
    """Renderiza a página principal (Dashboard)."""
    return render_template('index.html')

@app.route('/api/run_bot', methods=['POST'])
def api_run_bot():
    """API para executar o bot com os parâmetros fornecidos."""
    data = request.json
    min_views = data.get('min_views', 80)
    max_views = data.get('max_views', 100)
    game_name = data.get('game_name', 'Counter-Strike')

    try:
        min_views = int(min_views)
        max_views = int(max_views)
        resultados = run_bot(min_views, max_views, game_name)
        return jsonify({'success': True, 'data': resultados})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/clear_sheet', methods=['POST'])
def api_clear_sheet():
    """API para limpar todos os dados da planilha (mantendo os cabeçalhos)."""
    try:
        worksheet, spreadsheet, _ = connect_google_sheets()
        # Limpa tudo e reinsere só o cabeçalho
        worksheet.clear()
        worksheet.append_row(["Nome do Streamer", "Média de Views", "Contato", "URL", "Nota Chat", "Motivo Chat", "Nota Histórico", "Motivo Histórico", "⭐ Nota Final", "Motivo Final"])
        return jsonify({'success': True, 'message': 'Planilha limpa com sucesso!'})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/audit_channel', methods=['POST'])
def api_audit_channel():
    """API para auditar o chat e o histórico de um streamer específico e salvar na planilha."""
    data = request.json
    streamer_name = data.get('streamer_name')
    viewer_count = data.get('viewer_count', 0)
    duration = int(data.get('duration', 120))  # padrão: 2 minutos
    
    if not streamer_name:
        return jsonify({'success': False, 'message': 'Nome do streamer é obrigatório'}), 400
        
    try:
        from bot import analyze_chat, analyze_follower_history, update_streamer_score_in_sheet, calculate_final_score
        
        # 1. Analisa o Chat (duração configurável pelo usuário)
        chat_resultado = analyze_chat(streamer_name, viewer_count, duration=duration)
        
        # 2. Analisa o Histórico (SocialBlade)
        hist_resultado = analyze_follower_history(streamer_name)
        
        # 3. Calcula a nota final combinada
        final_resultado = calculate_final_score(chat_resultado, hist_resultado)
        
        # 4. Salva tudo na planilha
        update_streamer_score_in_sheet(
            streamer_name, 
            chat_resultado['score'], chat_resultado['reason'],
            hist_resultado['score'], hist_resultado['reason'],
            final_resultado['score'], final_resultado['reason']
        )
        
        return jsonify({
            'success': True, 
            'chat': chat_resultado,
            'history': hist_resultado,
            'final': final_resultado
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/get_streamers', methods=['GET'])
def api_get_streamers():
    """API para carregar todos os streamers salvos na planilha do Google Sheets."""
    try:
        from bot import connect_google_sheets
        worksheet, _, _ = connect_google_sheets()
        all_values = worksheet.get_all_values()
        
        if len(all_values) <= 1:
            return jsonify({'success': True, 'data': []})
            
        rows = all_values[1:]
        streamers = []
        for row in rows:
            nome = row[0] if len(row) > 0 else ""
            if not nome.strip():
                continue
                
            views = row[1] if len(row) > 1 else ""
            contato = row[2] if len(row) > 2 else ""
            url = row[3] if len(row) > 3 else ""
            nota_chat = row[4] if len(row) > 4 else ""
            motivo_chat = row[5] if len(row) > 5 else ""
            nota_hist = row[6] if len(row) > 6 else ""
            motivo_hist = row[7] if len(row) > 7 else ""
            nota_final = row[8] if len(row) > 8 else ""
            motivo_final = row[9] if len(row) > 9 else ""
            
            streamers.append({
                'nome': nome,
                'views': views,
                'contato': contato,
                'url': url,
                'nota_chat': nota_chat,
                'motivo_chat': motivo_chat,
                'nota_hist': nota_hist,
                'motivo_hist': motivo_hist,
                'nota_final': nota_final,
                'motivo_final': motivo_final
            })
            
        return jsonify({'success': True, 'data': streamers})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'success': False, 'message': str(e)}), 500

if __name__ == '__main__':
    # Roda o servidor localmente na porta 8080 para evitar conflitos no Mac
    app.run(debug=True, port=8080)
