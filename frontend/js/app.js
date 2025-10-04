// Main application initialization

// FIX #1: Make the module objects global so onclick attributes in HTML can find them
window.imageManager = imageManager;
window.compilation = compilation;
window.aiGuardian = aiGuardian;
window.alchemist = alchemist;
window.research = research;


document.addEventListener('DOMContentLoaded', () => {
    // Initialize application state
    AppState.init();

    // Set default LaTeX content
    DOMUtils.getElement('latex-input').value = CONSTANTS.DEFAULT_LATEX;

    // Initialize all modules
    imageManager.init();
    alchemist.init();
    research.init();

    console.log('Asura Research Assistant initialized successfully!');
});