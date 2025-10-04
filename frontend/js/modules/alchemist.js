// Alchemist module for AI-powered LaTeX generation
const alchemist = {
    init() {
        this.setupEventListeners();
        this.renderCommandSuggestions(CONSTANTS.ALCHEMIST_COMMANDS);
    },

    setupEventListeners() {
        document.addEventListener('keydown', (e) => {
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                this.showCommandPalette();
            }

            if (e.key === 'Escape') {
                if (DOMUtils.getElement('command-palette').classList.contains('active')) {
                    this.hideCommandPalette();
                }
                if (DOMUtils.getElement('alchemist-generator').classList.contains('active')) {
                    this.hideAlchemistGenerator();
                }
                if (DOMUtils.getElement('ai-guardian').style.display === 'flex') {
                    aiGuardian.hideAIGuardian();
                }
                if (DOMUtils.getElement('paper-chat-modal').classList.contains('active')) {
                    research.closePaperChat();
                }
            }
        });

        // Command input filtering
        DOMUtils.addEvent('command-input', 'input', (e) => {
            const query = e.target.value.toLowerCase();
            if (query.startsWith('/')) {
                const filteredCommands = CONSTANTS.ALCHEMIST_COMMANDS.filter(cmd =>
                    cmd.command.toLowerCase().includes(query) ||
                    cmd.title.toLowerCase().includes(query) ||
                    cmd.description.toLowerCase().includes(query)
                );
                this.renderCommandSuggestions(filteredCommands);
            } else {
                this.renderCommandSuggestions(CONSTANTS.ALCHEMIST_COMMANDS);
            }
        });

        DOMUtils.addEvent('command-input', 'keydown', (e) => {
            if (e.key === 'Enter') {
                const firstSuggestion = DOMUtils.getElement('command-suggestions')
                    .querySelector('.command-suggestion');
                if (firstSuggestion) {
                    const commandIndex = Array.from(
                        DOMUtils.getElement('command-suggestions').children
                    ).indexOf(firstSuggestion);
                    this.selectCommand(CONSTANTS.ALCHEMIST_COMMANDS[commandIndex]);
                }
            }
        });

        // FIX #1: Attach event listener programmatically to the Generate button
        const generateBtn = document.querySelector('#alchemist-generator .generator-btn.primary');
        if (generateBtn) {
            generateBtn.addEventListener('click', () => this.generateWithAlchemist());
        }

        const cancelBtn = document.querySelector('#alchemist-generator .generator-btn.secondary');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.hideAlchemistGenerator());
        }
    },

    showCommandPalette() {
        DOMUtils.getElement('command-palette').classList.add('active');
        DOMUtils.getElement('alchemist-overlay').classList.add('active');
        DOMUtils.getElement('command-input').value = '';
        DOMUtils.getElement('command-input').focus();
        this.renderCommandSuggestions(CONSTANTS.ALCHEMIST_COMMANDS);
    },

    hideCommandPalette() {
        DOMUtils.getElement('command-palette').classList.remove('active');
        DOMUtils.getElement('alchemist-overlay').classList.remove('active');
    },

    renderCommandSuggestions(commands) {
        const commandSuggestions = DOMUtils.getElement('command-suggestions');
        commandSuggestions.innerHTML = '';

        commands.forEach((cmd, index) => {
            const suggestion = DOMUtils.createElement('div', 'command-suggestion');
            suggestion.innerHTML = `
                <div class="command-icon">${cmd.icon}</div>
                <div class="command-info">
                    <div class="command-title">${cmd.command}</div>
                    <div class="command-desc">${cmd.description}</div>
                </div>
            `;
            suggestion.addEventListener('click', () => this.selectCommand(cmd));
            commandSuggestions.appendChild(suggestion);
        });
    },

    selectCommand(command) {
        AppState.setCurrentCommand(command);
        this.hideCommandPalette();
        this.showAlchemistGenerator(command);
    },

    showAlchemistGenerator(command) {
        DOMUtils.getElement('generator-title').textContent = `The Alchemist - ${command.title}`;

        const examples = {
            'table': 'Create a 3-column table with Model, Accuracy, F1-Score columns and sample data...',
            'equation': 'Schrodinger\'s equation: i * h-bar * partial derivative of Psi with respect to t = H * Psi',
            'diagram': 'Create a TikZ flowchart with three nodes: Input Data -> Processing Step -> Output Results'
        };

        DOMUtils.getElement('generator-prompt').placeholder =
            `Describe the ${command.type} you want to create...\n\nExamples:\n${examples[command.type] || 'Describe what you want to create...'}`;

        DOMUtils.getElement('generator-prompt').value = '';
        DOMUtils.getElement('generator-loading').classList.remove('active');
        DOMUtils.getElement('generator-prompt-container').style.display = 'block';
        DOMUtils.getElement('alchemist-generator').classList.add('active');
        DOMUtils.getElement('alchemist-overlay').classList.add('active');

        setTimeout(() => DOMUtils.getElement('generator-prompt').focus(), 100);
    },

    hideAlchemistGenerator() {
        DOMUtils.getElement('alchemist-generator').classList.remove('active');
        DOMUtils.getElement('alchemist-overlay').classList.remove('active');
        AppState.setCurrentCommand(null);
    },

    async generateWithAlchemist() {
        const prompt = DOMUtils.getElement('generator-prompt').value.trim();
        if (!prompt) {
            alert('Please describe what you want to create.');
            return;
        }

        const currentCommand = AppState.currentCommand;
        if (!currentCommand) {
            alert('No command selected.');
            return;
        }

        DOMUtils.getElement('generator-prompt-container').style.display = 'none';
        DOMUtils.getElement('generator-loading').classList.add('active');

        try {
            const response = await fetch(`${CONSTANTS.BACKEND_URL}/alchemist/generate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    command_type: currentCommand.type,
                    user_prompt: prompt,
                    context: DOMUtils.getElement('latex-input').value
                })
            });

            if (!response.ok) {
                const errorResult = await response.json();
                throw new Error(errorResult.detail || 'Generation failed on the server.');
            }

            const result = await response.json();

            if (result.success) {
                this.insertGeneratedLaTeX(result.latex_code);
                this.hideAlchemistGenerator();
                setTimeout(() => {
                    compilation.compileDocument();
                }, 1000);
            } else {
                throw new Error(result.error || 'An unknown error occurred.');
            }
        } catch (error) {
            alert(`Generation failed: ${error.message}`);
            console.error('Alchemist error:', error);
            DOMUtils.getElement('generator-prompt-container').style.display = 'block';
            DOMUtils.getElement('generator-loading').classList.remove('active');
        }
    },

    insertGeneratedLaTeX(latexCode) {
        const textarea = DOMUtils.getElement('latex-input');
        const startPos = textarea.selectionStart;
        const endPos = textarea.selectionEnd;
        const before = textarea.value.substring(0, startPos);
        const after = textarea.value.substring(endPos, textarea.value.length);
        const insertion = `\n\n% --- Generated by The Alchemist ---\n${latexCode}\n% --- End Generated Content ---\n\n`;

        textarea.value = before + insertion + after;
        imageManager.updateMappingsAndUI();

        const newCursorPos = startPos + insertion.length;
        textarea.setSelectionRange(newCursorPos, newCursorPos);
        textarea.focus();
    }
};