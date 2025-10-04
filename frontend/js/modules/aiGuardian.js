// AI Guardian module for LaTeX error debugging
const aiGuardian = {
    currentAIError: null,

    showAIGuardian(aiSuggestion, errorLog, errorLine) {
        this.currentAIError = {
            suggestion: aiSuggestion,
            log: errorLog,
            line: errorLine || 1
        };

        const guardianExplanation = DOMUtils.getElement('guardian-explanation');
        const guardianSuggestion = DOMUtils.getElement('guardian-suggestion');

        guardianExplanation.textContent = aiSuggestion.explanation || 'The AI Guardian detected a LaTeX compilation error.';
        guardianSuggestion.textContent = aiSuggestion.suggestion || 'Check the compilation log for details.';

        DOMUtils.getElement('ai-guardian').style.display = 'block';
        DOMUtils.getElement('ai-guardian-overlay').style.display = 'block';
    },

    hideAIGuardian() {
        DOMUtils.getElement('ai-guardian').style.display = 'none';
        DOMUtils.getElement('ai-guardian-overlay').style.display = 'none';
        this.currentAIError = null;
    },

    applyAIFix() {
        if (this.currentAIError && this.currentAIError.suggestion) {
            const suggestion = this.currentAIError.suggestion;

            if (suggestion.fix_type === "missing_package") {
                this.handleMissingPackage(suggestion);
            } else {
                this.handleGeneralFix(suggestion);
            }

            imageManager.updateMappingsAndUI();
            this.hideAIGuardian();

            // Auto-recompile after fix
            setTimeout(() => {
                compilation.compileDocument();
            }, 500);
        }
    },

    handleMissingPackage(suggestion) {
        const latexInput = DOMUtils.getElement('latex-input');
        const lines = latexInput.value.split('\n');
        const insertLine = suggestion.insert_line || 0;

        // Insert the package at the specified line
        lines.splice(insertLine, 0, suggestion.suggestion);
        latexInput.value = lines.join('\n');

        LoadingUtils.showSuccess(`Added missing package: ${suggestion.missing_package}`);
    },

    handleGeneralFix(suggestion) {
        let fixedCode = this.extractFixFromAIResponse(suggestion.explanation, suggestion.suggestion);
        const latexInput = DOMUtils.getElement('latex-input');

        if (fixedCode) {
            this.applyFixToEditor(fixedCode);
        } else {
            // Fallback: insert the suggestion directly
            const cursorPos = latexInput.selectionStart;
            latexInput.value = latexInput.value.substring(0, cursorPos) +
                suggestion.suggestion +
                latexInput.value.substring(cursorPos);
            latexInput.setSelectionRange(cursorPos + suggestion.suggestion.length,
                cursorPos + suggestion.suggestion.length);
        }
    },

    extractFixFromAIResponse(explanation, suggestion) {
        // First, check if it's a package inclusion
        const packageMatch = suggestion.match(/\\usepackage\{([^}]+)\}/);
        if (packageMatch) {
            return suggestion;
        }

        // Pattern matching for other fixes
        const latexPatterns = [
            /\\section\{[^}]+\}/g,
            /\\subsection\{[^}]+\}/g,
            /\\begin\{document\}/g,
            /\\end\{document\}/g,
            /\\usepackage\{[^}]+\}/g,
            /\\includegraphics(\[[^\]]*\])?\{[^}]+\}/g,
        ];

        for (const pattern of latexPatterns) {
            const matches = suggestion.match(pattern);
            if (matches && matches.length > 0) {
                return matches[0];
            }
        }

        if (explanation.includes('\\sction') || explanation.includes('typo')) {
            return '\\section{Introduction}';
        }

        if (explanation.includes('missing') && explanation.includes('{')) {
            return '}';
        }

        if (explanation.includes('missing') && explanation.includes('\\end{document}')) {
            return '\\end{document}';
        }

        return null;
    },

    applyFixToEditor(fixedCode) {
        const latexInput = DOMUtils.getElement('latex-input');
        const content = latexInput.value;
        const lines = content.split('\n');

        if (this.currentAIError && this.currentAIError.line && this.currentAIError.line <= lines.length) {
            const errorLineIndex = this.currentAIError.line - 1;
            const errorLine = lines[errorLineIndex];

            if (errorLine.includes('\\sction')) {
                lines[errorLineIndex] = errorLine.replace('\\sction', '\\section');
            } else if (errorLine.includes('\\secion')) {
                lines[errorLineIndex] = errorLine.replace('\\secion', '\\section');
            } else if (errorLine.includes('\\subsction')) {
                lines[errorLineIndex] = errorLine.replace('\\subsction', '\\subsection');
            } else if (errorLine.trim() === '\\begin{document}' && fixedCode === '}') {
                const previousLineIndex = errorLineIndex - 1;
                if (previousLineIndex >= 0) {
                    lines[previousLineIndex] = lines[previousLineIndex] + '}';
                }
            } else if (fixedCode) {
                if (fixedCode === '\\section{Introduction}') {
                    lines[errorLineIndex] = '\\section{Introduction}';
                } else if (fixedCode === '\\end{document}') {
                    lines.push('\\end{document}');
                } else {
                    lines[errorLineIndex] = fixedCode;
                }
            }

            latexInput.value = lines.join('\n');
        } else {
            this.applySmartFix(content, fixedCode);
        }
    },

    applySmartFix(content, fixedCode) {
        let newContent = content;

        newContent = newContent.replace(/\\sction/g, '\\section');
        newContent = newContent.replace(/\\secion/g, '\\section');
        newContent = newContent.replace(/\\subsction/g, '\\subsection');

        if (!newContent.includes('\\end{document}') && fixedCode === '\\end{document}') {
            newContent += '\n\\end{document}';
        }

        const openBraces = (newContent.match(/{/g) || []).length;
        const closeBraces = (newContent.match(/}/g) || []).length;
        if (openBraces > closeBraces && fixedCode === '}') {
            const lines = newContent.split('\n');
            for (let i = lines.length - 1; i >= 0; i--) {
                if (lines[i].includes('{') && !lines[i].includes('}')) {
                    lines[i] = lines[i] + '}';
                    break;
                }
            }
            newContent = lines.join('\n');
        }

        DOMUtils.getElement('latex-input').value = newContent;
    }
};