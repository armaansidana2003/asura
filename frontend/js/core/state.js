// Application state management
const AppState = {
    // Image management state
    uploadedFiles: [],
    placeholderMappings: {},
    placeholderLocations: [],

    // Alchemist state
    currentCommand: null,
    commandHistory: [],

    // Research state
    currentPaperResults: [],
    researchLibrary: [],
    currentChatPaperId: null,

    // Initialize state
    init() {
        this.uploadedFiles = [];
        this.placeholderMappings = {};
        this.placeholderLocations = [];
        this.currentPaperResults = [];
        this.researchLibrary = [];
        this.currentChatPaperId = null;
        this.currentCommand = null;
        this.commandHistory = [];
    },

    // Getters
    getUploadedFiles() {
        return this.uploadedFiles;
    },

    getPlaceholderMappings() {
        return this.placeholderMappings;
    },

    getPlaceholderLocations() {
        return this.placeholderLocations;
    },

    getResearchLibrary() {
        return this.researchLibrary;
    },

    getCurrentPaperResults() {
        return this.currentPaperResults;
    },

    // Setters
    setUploadedFiles(files) {
        this.uploadedFiles = files;
    },

    setPlaceholderMappings(mappings) {
        this.placeholderMappings = mappings;
    },

    setPlaceholderLocations(locations) {
        this.placeholderLocations = locations;
    },

    setResearchLibrary(library) {
        this.researchLibrary = library;
    },

    setCurrentPaperResults(results) {
        this.currentPaperResults = results;
    },

    setCurrentChatPaperId(paperId) {
        this.currentChatPaperId = paperId;
    },

    setCurrentCommand(command) {
        this.currentCommand = command;
    },

    // Utility methods
    addToUploadedFiles(files) {
        this.uploadedFiles.push(...files);
    },

    removeFromUploadedFiles(index) {
        this.uploadedFiles.splice(index, 1);
    },

    clearUploadedFiles() {
        this.uploadedFiles = [];
    },

    addToResearchLibrary(paper) {
        this.researchLibrary.push(paper);
    },

    removeFromResearchLibrary(paperId) {
        this.researchLibrary = this.researchLibrary.filter(p => p.id !== paperId);
    },

    updatePlaceholderMapping(placeholderName, mapping) {
        this.placeholderMappings[placeholderName] = mapping;
    },

    removePlaceholderMapping(placeholderName) {
        delete this.placeholderMappings[placeholderName];
    }
};