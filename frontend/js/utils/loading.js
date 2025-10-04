// Loading animation utilities
const LoadingUtils = {
    showLoading(message, submessage = '') {
        const loadingText = document.getElementById('loading-text');
        const loadingSubtext = document.getElementById('loading-subtext');
        const progressFill = document.getElementById('progress-fill');
        const loadingOverlay = document.getElementById('loading-overlay');

        loadingText.textContent = message;
        loadingSubtext.textContent = submessage;
        progressFill.style.width = '0%';
        loadingOverlay.style.display = 'flex';

        let progress = 0;
        const interval = setInterval(() => {
            progress += Math.random() * 10;
            if (progress > 90) progress = 90;
            progressFill.style.width = `${progress}%`;
        }, 500);

        return {
            updateProgress: (value) => {
                progressFill.style.width = `${value}%`;
            },
            complete: () => {
                clearInterval(interval);
                progressFill.style.width = '100%';
                setTimeout(() => {
                    loadingOverlay.style.display = 'none';
                }, 500);
            },
            hide: () => {
                clearInterval(interval);
                loadingOverlay.style.display = 'none';
            }
        };
    },

    showSuccess(message) {
        const successText = document.getElementById('success-text');
        const successOverlay = document.getElementById('success-overlay');

        successText.textContent = message;
        successOverlay.style.display = 'flex';
        setTimeout(() => {
            successOverlay.style.display = 'none';
        }, 2000);
    },

    showChatProgress() {
        const chatProgress = document.getElementById('chat-progress');
        const chatTime = document.getElementById('chat-time');

        chatProgress.style.display = 'flex';
        let timeLeft = 10;
        chatTime.textContent = `~${timeLeft}s`;

        const timer = setInterval(() => {
            timeLeft--;
            if (timeLeft >= 0) {
                chatTime.textContent = `~${timeLeft}s`;
            } else {
                chatTime.textContent = 'Any moment...';
            }
        }, 1000);

        return {
            hide: () => {
                clearInterval(timer);
                chatProgress.style.display = 'none';
            }
        };
    },

    showResearchProgress() {
        const researchProgress = document.getElementById('research-progress');
        const researchTime = document.getElementById('research-time');

        researchProgress.style.display = 'flex';
        let timeLeft = 15;
        researchTime.textContent = `~${timeLeft}s`;

        const timer = setInterval(() => {
            timeLeft--;
            if (timeLeft >= 0) {
                researchTime.textContent = `~${timeLeft}s`;
            } else {
                researchTime.textContent = 'Almost done...';
            }
        }, 1000);

        return {
            hide: () => {
                clearInterval(timer);
                researchProgress.style.display = 'none';
            }
        };
    }
};