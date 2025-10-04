// LaTeX compilation module
const compilation = {
    async compileDocument() {
        let progressInterval;
        const totalDuration = 15;
        let elapsed = 0;

        try {
            const progressOverlay = DOMUtils.getElement('progress-overlay');
            const progressBar = DOMUtils.getElement('progress-bar');
            const progressText = DOMUtils.getElement('progress-text');
            const pdfViewer = DOMUtils.getElement('pdf-viewer');

            progressOverlay.style.display = 'flex';
            progressBar.style.width = '0%';
            progressText.textContent = `Compiling... Estimated time remaining: ${totalDuration}s`;
            pdfViewer.src = 'about:blank';

            progressInterval = setInterval(() => {
                elapsed++;
                let progress = Math.min(95, 10 + (elapsed / totalDuration) * 85);
                progressBar.style.width = `${progress}%`;
                const timeLeft = Math.max(0, totalDuration - elapsed);
                progressText.textContent = `Compiling... Estimated time remaining: ${timeLeft}s`;
                if (timeLeft === 0) {
                    progressText.textContent = `Finalizing document...`;
                }
            }, 1000);

            let processedContent = DOMUtils.getElement('latex-input').value;

            // Convert the placeholder format to the advanced format that backend understands
            for (const [pName, mapping] of Object.entries(AppState.getPlaceholderMappings())) {
                if (mapping && mapping.file) {
                    const placeholderRegex = new RegExp(`%%${pName}%%`, 'g');
                    const size = mapping.size || '0.8';
                    const caption = mapping.caption || '';

                    // Convert to the advanced format: %%INSERT_IMAGE: filename|size=X|caption=Y%%
                    const replacement = `%%INSERT_IMAGE: ${mapping.file.name}|size=${size}|caption=${caption}%%`;
                    processedContent = processedContent.replace(placeholderRegex, replacement);
                    console.log(`Converted ${pName} to advanced format for: ${mapping.file.name}`);
                }
            }

            const formData = new FormData();
            formData.append('latex_content', processedContent);

            // Add uploaded files
            AppState.getUploadedFiles().forEach(file => {
                formData.append('images', file);
                console.log(`Adding image to form data: ${file.name}`);
            });

            console.log('Sending to backend:', processedContent.substring(0, 500));

            const response = await fetch(`${CONSTANTS.BACKEND_URL}/compile`, {
                method: 'POST',
                body: formData
            });

            progressBar.style.width = '100%';

            if (response.ok && response.headers.get("Content-Type") === "application/pdf") {
                const blob = await response.blob();
                pdfViewer.src = URL.createObjectURL(blob);
                console.log('PDF compiled successfully');
            } else {
                const result = await response.json();
                console.error('Compilation failed:', result);
                if (result.ai_suggestion) {
                    aiGuardian.showAIGuardian(result.ai_suggestion, result.log, result.error_line);
                } else {
                    alert(`Compilation Failed!\n--- LOG ---\n${result.log}`);
                }
            }
        } catch (error) {
            alert('Fatal Error: Could not connect to the backend.');
            console.error("Fetch error:", error);
        } finally {
            clearInterval(progressInterval);
            DOMUtils.getElement('progress-overlay').style.display = 'none';
        }
    }
};