// DOM manipulation utilities
const DOMUtils = {
    getElement(id) {
        return document.getElementById(id);
    },

    createElement(tag, className = '', innerHTML = '') {
        const element = document.createElement(tag);
        if (className) element.className = className;
        if (innerHTML) element.innerHTML = innerHTML;
        return element;
    },

    showElement(id) {
        const element = this.getElement(id);
        if (element) element.style.display = 'block';
    },

    hideElement(id) {
        const element = this.getElement(id);
        if (element) element.style.display = 'none';
    },

    toggleElement(id) {
        const element = this.getElement(id);
        if (element) {
            element.style.display = element.style.display === 'none' ? 'block' : 'none';
        }
    },

    addEvent(id, event, handler) {
        const element = this.getElement(id);
        if (element) {
            element.addEventListener(event, handler);
        }
    },

    removeEvent(id, event, handler) {
        const element = this.getElement(id);
        if (element) {
            element.removeEventListener(event, handler);
        }
    }
};