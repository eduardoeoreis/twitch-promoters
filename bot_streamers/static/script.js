document.addEventListener('DOMContentLoaded', () => {
    const startBtn = document.getElementById('start-btn');
    const clearBtn = document.getElementById('clear-btn');
    const minViewsInput = document.getElementById('min-views');
    const maxViewsInput = document.getElementById('max-views');
    const resultsCount = document.getElementById('results-count');
    const selectedGameTag = document.getElementById('selected-game-tag');
    const gameGrid = document.getElementById('game-grid');
    const analyzeBtn = document.getElementById('analyze-btn');
    const stopAnalyzeBtn = document.getElementById('stop-analyze-btn');

    // UI States
    const emptyState = document.getElementById('empty-state');
    const loadingState = document.getElementById('loading-state');
    const noResultsState = document.getElementById('no-results-state');
    const resultsTable = document.getElementById('results-table');
    const tableBody = document.getElementById('table-body');

    // Button Elements
    const btnText = startBtn.querySelector('.btn-text');
    const spinner = startBtn.querySelector('.spinner');
    const clearBtnText = clearBtn.querySelector('.clear-btn-text');
    const clearSpinner = clearBtn.querySelector('.clear-spinner');
    const analyzeBtnText = analyzeBtn.querySelector('.analyze-btn-text');
    const analyzeSpinner = analyzeBtn.querySelector('.analyze-spinner');

    // Estado do jogo selecionado
    let selectedGame = 'Counter-Strike';
    let selectedGameLabel = '🔫 CS:GO / CS2';
    
    // Lista de streamers atual
    let currentStreamers = [];
    let stopAnalysisRequested = false;
    
    // Tempo de análise selecionado
    const chatDurationInput = document.getElementById('chat-duration');
    
    // Retorna a duração em segundos a partir do input (mínimo 1 min)
    function getSelectedDuration() {
        const mins = parseFloat(chatDurationInput.value) || 2;
        return Math.max(1, mins) * 60;
    }

    // ── Seleção de Jogos ──────────────────────────────────────────────────────
    gameGrid.addEventListener('click', (e) => {
        const chip = e.target.closest('.game-chip');
        if (!chip) return;

        document.querySelectorAll('.game-chip').forEach(c => c.classList.remove('active'));
        chip.classList.add('active');

        selectedGame = chip.dataset.game;
        selectedGameLabel = chip.textContent.trim();
        selectedGameTag.textContent = selectedGameLabel;
    });

    function setAllDisabled(disabled) {
        startBtn.disabled = disabled;
        clearBtn.disabled = disabled;
        minViewsInput.disabled = disabled;
        maxViewsInput.disabled = disabled;
        chatDurationInput.disabled = disabled;
        gameGrid.querySelectorAll('.game-chip').forEach(c => c.disabled = disabled);
        if (disabled) {
            analyzeBtn.disabled = true;
        } else {
            analyzeBtn.disabled = currentStreamers.length === 0;
        }
    }

    function setUIState(state) {
        emptyState.classList.add('hidden');
        loadingState.classList.add('hidden');
        noResultsState.classList.add('hidden');
        resultsTable.classList.add('hidden');

        const isLoading = state === 'loading';
        setAllDisabled(isLoading);

        if (isLoading) {
            btnText.textContent = 'Buscando...';
            spinner.classList.remove('hidden');
            loadingState.classList.remove('hidden');
        } else {
            btnText.textContent = 'Start Bot';
            spinner.classList.add('hidden');

            if (state === 'empty') emptyState.classList.remove('hidden');
            if (state === 'no-results') noResultsState.classList.remove('hidden');
            if (state === 'results') resultsTable.classList.remove('hidden');
        }
    }

    // ── Start Bot ─────────────────────────────────────────────────────────────
    startBtn.addEventListener('click', async () => {
        const minViews = minViewsInput.value;
        const maxViews = maxViewsInput.value;

        if (parseInt(minViews) > parseInt(maxViews)) {
            alert('Erro: O mínimo de views não pode ser maior que o máximo.');
            return;
        }

        setUIState('loading');
        resultsCount.textContent = 'Buscando...';

        try {
            const response = await fetch('/api/run_bot', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    min_views: minViews,
                    max_views: maxViews,
                    game_name: selectedGame
                })
            });

            const data = await response.json();

            if (data.success) {
                // Ao invés de mostrar só os novos, vamos recarregar a planilha inteira
                // para exibir todos os antigos + os novos encontrados.
                await loadSavedStreamers();
                showToast(`Busca concluída! ${data.data.length} novos streamers adicionados.`, 'success');
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            console.error(error);
            alert(`Erro ao executar o bot: ${error.message}`);
            setUIState('empty');
            currentStreamers = [];
            analyzeBtn.disabled = true;
            resultsCount.textContent = '0 encontrados';
        }
    });

    // ── Limpar Planilha ───────────────────────────────────────────────────────
    clearBtn.addEventListener('click', async () => {
        const confirmed = confirm('⚠️ Tem certeza? Isso vai apagar TODOS os dados da planilha do Google Sheets. Esta ação não pode ser desfeita.');
        if (!confirmed) return;

        setAllDisabled(true);
        clearBtnText.textContent = 'Limpando...';
        clearSpinner.classList.remove('hidden');

        try {
            const response = await fetch('/api/clear_sheet', { method: 'POST' });
            const data = await response.json();

            if (data.success) {
                setUIState('empty');
                resultsCount.textContent = '0 encontrados';
                tableBody.innerHTML = '';
                currentStreamers = [];
                analyzeBtn.disabled = true;
                showToast('✅ Planilha zerada com sucesso!', 'success');
            } else {
                throw new Error(data.message);
            }
        } catch (error) {
            console.error(error);
            showToast(`❌ Erro ao limpar: ${error.message}`, 'error');
        } finally {
            clearBtnText.textContent = 'Limpar Planilha';
            clearSpinner.classList.add('hidden');
            setAllDisabled(false);
        }
    });

    // ── Renderizar Tabela ─────────────────────────────────────────────────────
    function renderTable(streamers) {
        tableBody.innerHTML = '';
        streamers.forEach((streamer, index) => {
            const tr = document.createElement('tr');
            tr.id = `streamer-row-${index}`;
            
            let chatContent = '<span class="badge">Aguardando...</span>';
            let histContent = '<span class="badge">Aguardando...</span>';
            let finalContent = '<span class="badge">Aguardando...</span>';
            
            if (streamer.nota_chat) {
                const score = parseFloat(streamer.nota_chat);
                let badgeClass = 'badge-green';
                if (score <= 3) badgeClass = 'badge-red';
                else if (score <= 6) badgeClass = 'badge-yellow';
                chatContent = `<span class="badge ${badgeClass}" title="${streamer.motivo_chat}">Nota: ${streamer.nota_chat}/10</span>`;
            }
            
            if (streamer.nota_hist) {
                const score = parseFloat(streamer.nota_hist);
                let badgeClass = 'badge-green';
                if (score <= 3) badgeClass = 'badge-red';
                else if (score <= 6) badgeClass = 'badge-yellow';
                histContent = `<span class="badge ${badgeClass}" title="${streamer.motivo_hist}">Nota: ${streamer.nota_hist}/10</span>`;
            }
            
            if (streamer.nota_final) {
                const score = parseFloat(streamer.nota_final);
                let finalClass = 'final-score-green';
                let finalIcon = '🟢';
                if (score <= 3) { finalClass = 'final-score-red'; finalIcon = '🔴'; }
                else if (score <= 6) { finalClass = 'final-score-yellow'; finalIcon = '🟡'; }
                finalContent = `<span class="final-score-badge ${finalClass}" title="${streamer.motivo_final}">${finalIcon} ${streamer.nota_final}/10</span>`;
            }
            
            tr.innerHTML = `
                <td class="streamer-name">${streamer.nome}</td>
                <td><span class="badge">${streamer.views}</span></td>
                <td class="contact-info">${streamer.contato}</td>
                <td class="auth-chat-col">${chatContent}</td>
                <td class="auth-hist-col">${histContent}</td>
                <td class="auth-final-col">${finalContent}</td>
                <td><a href="${streamer.url}" target="_blank" class="action-link">Ver Canal →</a></td>
            `;
            tableBody.appendChild(tr);
        });
    }

    // ── Análise Completa (Chat + Histórico) ──────────────────────────────────
    analyzeBtn.addEventListener('click', async () => {
        if (currentStreamers.length === 0) return;
        
        stopAnalysisRequested = false;
        setAllDisabled(true);
        analyzeBtnText.textContent = 'Auditando...';
        analyzeSpinner.classList.remove('hidden');
        
        // Reset stop button state and show it
        stopAnalyzeBtn.querySelector('.stop-btn-text').textContent = 'Parar Auditoria';
        stopAnalyzeBtn.classList.remove('hidden');
        stopAnalyzeBtn.disabled = false;
        
        const selectedDuration = getSelectedDuration();
        const durationLabel = selectedDuration >= 60 
            ? `${selectedDuration / 60} min` 
            : `${selectedDuration}s`;
        showToast(`🕵️ Iniciando auditoria de chat (${durationLabel}) e histórico...`, 'success');
        
        for (let i = 0; i < currentStreamers.length; i++) {
            if (stopAnalysisRequested) {
                // Mark remaining as cancelled
                for (let j = i; j < currentStreamers.length; j++) {
                    const row = document.getElementById(`streamer-row-${j}`);
                    row.querySelector('.auth-chat-col').innerHTML = '<span class="badge" style="opacity: 0.6">Cancelado</span>';
                    row.querySelector('.auth-hist-col').innerHTML = '<span class="badge" style="opacity: 0.6">Cancelado</span>';
                    row.querySelector('.auth-final-col').innerHTML = '<span class="badge" style="opacity: 0.6">Cancelado</span>';
                }
                break;
            }
            
            const streamer = currentStreamers[i];
            const row = document.getElementById(`streamer-row-${i}`);
            const chatCol = row.querySelector('.auth-chat-col');
            const histCol = row.querySelector('.auth-hist-col');
            
            chatCol.innerHTML = `<span class="badge" style="animation: pulse 1.5s infinite">⏳ Chat (${selectedDuration >= 60 ? `${selectedDuration/60}min` : `${selectedDuration}s`})...</span>`;
            histCol.innerHTML = '<span class="badge" style="animation: pulse 1.5s infinite">⏳ Histórico...</span>';
            const finalCol = row.querySelector('.auth-final-col');
            finalCol.innerHTML = '<span class="badge" style="animation: pulse 1.5s infinite">⏳ Calculando...</span>';
            
            try {
                const response = await fetch('/api/audit_channel', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        streamer_name: streamer.nome,
                        viewer_count: streamer.views,
                        duration: selectedDuration
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    const chatResult = data.chat;
                    const histResult = data.history;
                    const finalResult = data.final;
                    
                    const chatBadge = chatResult.color === 'green' ? 'badge-green' : 
                                     (chatResult.color === 'yellow' ? 'badge-yellow' : 'badge-red');
                    
                    const histBadge = histResult.color === 'green' ? 'badge-green' : 
                                     (histResult.color === 'yellow' ? 'badge-yellow' : 'badge-red');
                    
                    chatCol.innerHTML = `<span class="badge ${chatBadge}" title="${chatResult.reason}">Nota: ${chatResult.score}/10</span>`;
                    histCol.innerHTML = `<span class="badge ${histBadge}" title="${histResult.reason}">Nota: ${histResult.score}/10</span>`;
                    
                    if (finalResult) {
                        const finalCol = row.querySelector('.auth-final-col');
                        let finalClass = 'final-score-green';
                        let finalIcon = '🟢';
                        if (finalResult.color === 'red') { finalClass = 'final-score-red'; finalIcon = '🔴'; }
                        else if (finalResult.color === 'yellow') { finalClass = 'final-score-yellow'; finalIcon = '🟡'; }
                        finalCol.innerHTML = `<span class="final-score-badge ${finalClass}" title="${finalResult.reason}">${finalIcon} ${finalResult.score}/10</span>`;
                    }
                } else {
                    chatCol.innerHTML = `<span class="badge badge-red">Erro</span>`;
                    histCol.innerHTML = `<span class="badge badge-red">Erro</span>`;
                    row.querySelector('.auth-final-col').innerHTML = `<span class="badge badge-red">Erro</span>`;
                }
            } catch (error) {
                console.error(error);
                chatCol.innerHTML = `<span class="badge badge-red">Erro</span>`;
                histCol.innerHTML = `<span class="badge badge-red">Erro</span>`;
            }
        }
        
        if (stopAnalysisRequested) {
            showToast('⏹ Auditoria interrompida pelo usuário.', 'error');
        } else {
            showToast('✅ Auditoria concluída e salva na planilha!', 'success');
        }
        
        analyzeBtnText.textContent = stopAnalysisRequested ? 'Auditoria Parada' : 'Auditoria Concluída';
        analyzeSpinner.classList.add('hidden');
        
        // Hide stop button
        stopAnalyzeBtn.classList.add('hidden');
        
        setAllDisabled(false);
        analyzeBtn.disabled = true; // Disable after analysis is complete/interrupted
    });
    
    // ── Parar Análise ─────────────────────────────────────────────────────────
    stopAnalyzeBtn.addEventListener('click', () => {
        stopAnalysisRequested = true;
        stopAnalyzeBtn.disabled = true;
        stopAnalyzeBtn.querySelector('.stop-btn-text').textContent = 'Parando...';
    });

    // ── Toast de Notificação ──────────────────────────────────────────────────
    function showToast(message, type = 'success') {
        const existing = document.querySelector('.toast');
        if (existing) existing.remove();

        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        requestAnimationFrame(() => toast.classList.add('toast-visible'));

        setTimeout(() => {
            toast.classList.remove('toast-visible');
            setTimeout(() => toast.remove(), 400);
        }, 3000);
    }
    
    // ── Carregar Streamers Salvos ─────────────────────────────────────────────
    async function loadSavedStreamers() {
        setUIState('loading');
        resultsCount.textContent = 'Carregando...';
        
        try {
            const response = await fetch('/api/get_streamers');
            const data = await response.json();
            
            if (data.success) {
                const streamers = data.data;
                currentStreamers = streamers;
                resultsCount.textContent = `${streamers.length} salvos`;
                
                if (streamers.length === 0) {
                    setUIState('empty');
                } else {
                    renderTable(streamers);
                    setUIState('results');
                    analyzeBtn.disabled = false;
                }
            } else {
                setUIState('empty');
                resultsCount.textContent = '0 salvos';
            }
        } catch (error) {
            console.error('Erro ao carregar streamers salvos', error);
            setUIState('empty');
            resultsCount.textContent = '0 salvos';
        }
    }
    
    // Iniciar carregando os dados salvos da planilha
    loadSavedStreamers();
});
