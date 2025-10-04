// Research module for paper search and management
const research = {
    abortController: null, // To manage and cancel the chat stream

    init() {
        this.setupEventListeners();
        this.loadResearchLibrary();
    },

    setupEventListeners() {
        let searchTimeout;

        DOMUtils.addEvent('research-search-input', 'input', (e) => {
            clearTimeout(searchTimeout);
            if (e.target.value.length > 2) {
                const loading = LoadingUtils.showLoading(
                    'Searching Research Papers',
                    'Scanning through academic databases...'
                );
                searchTimeout = setTimeout(() => {
                    this.searchPapers(e.target.value).finally(() => {
                        loading.complete();
                    });
                }, 800);
            } else {
                this.clearPaperResults();
            }
        });

        DOMUtils.addEvent('pdf-upload-zone', 'click', () => {
            DOMUtils.getElement('pdf-upload-input').click();
        });

        DOMUtils.addEvent('pdf-upload-input', 'change', (e) => this.handlePdfUpload(e));

        const pdfUploadZone = DOMUtils.getElement('pdf-upload-zone');
        pdfUploadZone.addEventListener('dragover', (e) => { e.preventDefault(); pdfUploadZone.style.background = 'var(--bg-tertiary)'; });
        pdfUploadZone.addEventListener('dragleave', () => { pdfUploadZone.style.background = ''; });
        pdfUploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            pdfUploadZone.style.background = '';
            const files = e.dataTransfer.files;
            if (files.length > 0 && files[0].type === 'application/pdf') {
                this.uploadPdfFile(files[0]);
            }
        });

        const chatInput = DOMUtils.getElement('chat-input');
        if (chatInput) {
            chatInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter' && !e.shiftKey && e.target.value.trim()) {
                    e.preventDefault();
                    this.sendChatMessage(e.target.value.trim());
                    e.target.value = '';
                }
            });
        }
    },

    async searchPapers(query) {
        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', },
                body: JSON.stringify({ query: query, max_results: 10 })
            });

            const result = await response.json();
            if (result.success) {
                AppState.setCurrentPaperResults(result.papers);
                this.renderPaperResults();
            } else {
                console.error('Search failed:', result.error);
            }
        } catch (error) {
            console.error('Search error:', error);
        }
    },

    renderPaperResults() {
        const paperResults = DOMUtils.getElement('paper-results');
        paperResults.innerHTML = '';

        AppState.getCurrentPaperResults().forEach((paper, index) => {
            const paperCard = DOMUtils.createElement('div', 'paper-card');
            const authors = paper.authors ? paper.authors.slice(0, 3).join(', ') : 'Unknown authors';
            const abstract = paper.abstract || 'No abstract available';
            const year = paper.year || 'Unknown year';
            const source = paper.source || 'Unknown source';

            paperCard.innerHTML = `
                <div class="paper-title">${paper.title}</div>
                <div class="paper-authors">${authors}</div>
                <div class="paper-abstract">${abstract}</div>
                <div class="paper-meta">
                    <span>${year}</span>
                    <span>${source}</span>
                </div>
                <div class="paper-actions">
                    <button class="btn btn-secondary btn-sm" onclick="research.previewPaper(${index})">Preview</button>
                    <button class="btn btn-primary btn-sm" onclick="research.importPaper(${index})">Add to Library</button>
                </div>
            `;
            paperResults.appendChild(paperCard);
        });
    },

    clearPaperResults() {
        DOMUtils.getElement('paper-results').innerHTML = '';
        AppState.setCurrentPaperResults([]);
    },

    async importPaper(index) {
        const paper = AppState.getCurrentPaperResults()[index];
        const loading = LoadingUtils.showLoading('Adding to Library', `Importing "${paper.title.substring(0, 50)}..."`);

        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/import-paper`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ paper_data: paper, download_pdf: true })
            });

            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Failed to import paper.');
            }
            const result = await response.json();
            if (result.success) {
                loading.complete();
                LoadingUtils.showSuccess('Paper Added to Library');
                this.loadResearchLibrary();
            } else {
                throw new Error(result.error || 'An unknown error occurred.');
            }
        } catch (error) {
            loading.hide();
            console.error('Import error:', error);
            alert(`Error importing paper: ${error.message}`);
        }
    },

    handlePdfUpload(event) {
        const file = event.target.files[0];
        if (file && file.type === 'application/pdf') {
            this.uploadPdfFile(file);
        }
    },

    async uploadPdfFile(file) {
        const loading = LoadingUtils.showLoading('Uploading PDF', 'Analyzing document content...');
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/upload-pdf`, { method: 'POST', body: formData });
            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Failed to upload PDF.');
            }
            const result = await response.json();
            if (result.success) {
                loading.complete();
                LoadingUtils.showSuccess('PDF Uploaded');
                this.loadResearchLibrary();
            } else {
                throw new Error(result.error || 'An unknown error occurred.');
            }
        } catch (error) {
            loading.hide();
            console.error('Upload error:', error);
            alert(`Error uploading PDF: ${error.message}`);
        }
    },

    async loadResearchLibrary() {
        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/library`);
            const result = await response.json();
            if (result.success) {
                AppState.setResearchLibrary(result.papers);
                this.renderLibrary();
            }
        } catch (error) {
            console.error('Library load error:', error);
        }
    },

    renderLibrary() {
        const libraryPapers = DOMUtils.getElement('library-papers');
        const libraryCount = DOMUtils.getElement('library-count');
        libraryPapers.innerHTML = '';
        libraryCount.textContent = `${AppState.getResearchLibrary().length} paper${AppState.getResearchLibrary().length !== 1 ? 's' : ''}`;
        AppState.getResearchLibrary().forEach(paper => {
            const libraryItem = DOMUtils.createElement('div', 'library-item');
            libraryItem.innerHTML = `
                <div class="library-icon">📄</div>
                <div class="library-content" onclick="research.openPaperChat('${paper.id}')" title="${paper.metadata.title}">
                    <div class="library-title">${paper.metadata.title}</div>
                    <div class="library-authors">${paper.metadata.authors?.slice(0, 2).join(', ') || 'Unknown Authors'}</div>
                </div>
                <div style="display: flex; gap: 8px; margin-left: auto;">
                    <button class="btn btn-secondary btn-sm" onclick="research.openPaperChat('${paper.id}')">Chat</button>
                    <button class="btn btn-sm clear-all-btn" style="width: auto; margin-top:0;" onclick="research.deletePaper('${paper.id}')">Delete</button>
                </div>
            `;
            libraryPapers.appendChild(libraryItem);
        });
    },

    openPaperChat(paperId) {
        const paper = AppState.getResearchLibrary().find(p => p.id === paperId);
        if (!paper) return;
        AppState.setCurrentChatPaperId(paperId);
        DOMUtils.getElement('chat-paper-title').textContent = `Chat: ${paper.metadata.title}`;
        DOMUtils.getElement('chat-messages').innerHTML = '';
        DOMUtils.getElement('paper-chat-modal').classList.add('active');
        DOMUtils.getElement('alchemist-overlay').classList.add('active');
        this.addChatMessage('assistant', `I've loaded "${paper.metadata.title}". Ask me anything about this paper!`);
        setTimeout(() => DOMUtils.getElement('chat-input').focus(), 100);
    },

    closePaperChat() {
        this.stopChatMessage(); // Important: Stop any ongoing stream when closing
        DOMUtils.getElement('paper-chat-modal').classList.remove('active');
        DOMUtils.getElement('alchemist-overlay').classList.remove('active');
        AppState.setCurrentChatPaperId(null);
    },

    // NEW: Stop the ongoing stream
    stopChatMessage() {
        if (this.abortController) {
            this.abortController.abort();
            this.abortController = null;
            console.log('Chat stream stopped by user.');
        }
        // Always reset UI state
        DOMUtils.getElement('chat-stop-btn').style.display = 'none';
        const chatInput = DOMUtils.getElement('chat-input');
        chatInput.disabled = false;
        chatInput.focus();
    },

    // REWRITTEN: Handles streaming chat
    async sendChatMessage(question) {
        if (!AppState.currentChatPaperId || this.abortController) return;

        this.addChatMessage('user', question);
        const assistantMessageDiv = this.addChatMessage('assistant', '▍');
        const chatMessagesContainer = DOMUtils.getElement('chat-messages');

        const stopBtn = DOMUtils.getElement('chat-stop-btn');
        const chatInput = DOMUtils.getElement('chat-input');
        stopBtn.style.display = 'inline-flex';
        chatInput.disabled = true;

        this.abortController = new AbortController();

        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/chat-stream`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    paper_id: AppState.currentChatPaperId,
                    question: question
                }),
                signal: this.abortController.signal, // This allows us to cancel the request
            });

            if (!response.ok || !response.body) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Failed to start stream.');
            }

            assistantMessageDiv.textContent = ''; // Clear the initial cursor
            const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;

                const lines = value.split('\n');
                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        try {
                            const data = JSON.parse(line.substring(6));
                            if (data.content) {
                                assistantMessageDiv.textContent += data.content;
                                chatMessagesContainer.scrollTop = chatMessagesContainer.scrollHeight;
                            }
                            if (data.error) {
                                throw new Error(data.error);
                            }
                        } catch (e) { /* Ignore incomplete JSON lines */ }
                    }
                }
            }
        } catch (error) {
            if (error.name === 'AbortError') {
                assistantMessageDiv.textContent += '\n\n[Generation stopped by user]';
            } else {
                assistantMessageDiv.textContent = `Error: ${error.message}`;
            }
        } finally {
            this.stopChatMessage(); // Reset UI state
        }
    },

    // MODIFIED: This function now needs to return the created element
    addChatMessage(sender, text) {
        const chatMessages = DOMUtils.getElement('chat-messages');
        const messageDiv = DOMUtils.createElement('div', `chat-message ${sender}`);
        messageDiv.textContent = text;
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return messageDiv; // Return the element
    },

    async generateResearchCompilation() {
        const prompt = DOMUtils.getElement('research-prompt').value.trim();
        if (!prompt) {
            alert('Please describe what you want to research and compile.');
            return;
        }
        if (AppState.getResearchLibrary().length === 0) {
            alert('Please add some papers to your library first.');
            return;
        }
        const progress = LoadingUtils.showResearchProgress();
        try {
            const paperIds = AppState.getResearchLibrary().map(paper => paper.id);
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/research-chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question: prompt, paper_ids: paperIds })
            });
            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Failed to generate compilation.');
            }
            const result = await response.json();
            if (result.success) {
                const currentContent = DOMUtils.getElement('latex-input').value;
                const insertion = `\n\n% --- Research Compilation ---\n${result.latex_content}\n% --- End Research ---\n\n`;
                DOMUtils.getElement('latex-input').value = currentContent + insertion;
                imageManager.updateMappingsAndUI();
                LoadingUtils.showSuccess('Research Compiled');
                setTimeout(() => { compilation.compileDocument(); }, 1000);
            } else {
                throw new Error(result.error || 'An unknown error occurred during compilation.');
            }
        } catch (error) {
            console.error('Research compilation error:', error);
            alert(`Research compilation failed: ${error.message}`);
        } finally {
            progress.hide();
        }
    },

    previewPaper(index) {
        const paper = AppState.getCurrentPaperResults()[index];
        alert(`Preview: ${paper.title}\n\nAuthors: ${paper.authors?.join(', ') || 'Unknown authors'}\n\nAbstract: ${paper.abstract}`);
    },

    async deletePaper(paperId) {
        if (!confirm('Are you sure you want to delete this paper from your library?')) {
            return;
        }
        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/cartographer/delete-paper`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ paper_id: paperId })
            });
            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Failed to delete paper on the server.');
            }
            const result = await response.json();
            if (result.success) {
                LoadingUtils.showSuccess('Paper deleted');
                if (AppState.currentChatPaperId === paperId) {
                    this.closePaperChat();
                }
                this.loadResearchLibrary();
            } else {
                throw new Error(result.error || 'An unknown error occurred.');
            }
        } catch (error) {
            console.error('Delete error:', error);
            alert(`Failed to delete paper: ${error.message}`);
        }
    }
};