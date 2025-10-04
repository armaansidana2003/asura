// Image management module
const imageManager = {
    init() {
        this.setupEventListeners();
        this.updateMappingsAndUI();
    },

    setupEventListeners() {
        // Image input handler
        DOMUtils.addEvent('image-input', 'change', (e) => this.handleFiles(e.target.files));

        // Editor event listeners
        const latexInput = DOMUtils.getElement('latex-input');
        if (latexInput) {
            latexInput.addEventListener('input', () => this.updateMappingsAndUI());
            latexInput.addEventListener('mousemove', (e) => this.handleEditorMouseMove(e));
            latexInput.addEventListener('mouseleave', () => this.hideTooltip());
            latexInput.addEventListener('click', (e) => this.handleEditorClick(e));
        }

        // Drag and drop for image upload
        const imageUploader = DOMUtils.getElement('image-uploader');
        if (imageUploader) {
            imageUploader.addEventListener('dragover', (e) => {
                e.preventDefault();
                imageUploader.style.background = 'var(--bg-tertiary)';
            });

            imageUploader.addEventListener('dragleave', () => {
                imageUploader.style.background = '';
            });

            imageUploader.addEventListener('drop', (e) => {
                e.preventDefault();
                imageUploader.style.background = '';
                this.handleFiles(e.dataTransfer.files);
            });
        }
    },

    updateMappingsAndUI() {
        const content = DOMUtils.getElement('latex-input').value;
        const placeholderLocations = [];
        const regex = /%%(IMAGE\d+)%%/g;
        let match;

        while ((match = regex.exec(content)) !== null) {
            placeholderLocations.push({
                name: match[1],
                startIndex: match.index,
                endIndex: match.index + match[0].length
            });
        }

        AppState.setPlaceholderLocations(placeholderLocations);

        const uniquePlaceholderNames = [...new Set(placeholderLocations.map(p => p.name))];
        const mappedFiles = Object.values(AppState.getPlaceholderMappings())
            .filter(m => m && m.file)
            .map(m => m.file);

        const unmappedFiles = AppState.getUploadedFiles().filter(f => !mappedFiles.includes(f));

        // Auto-map unmapped files to placeholders
        uniquePlaceholderNames.forEach(pName => {
            if (!AppState.getPlaceholderMappings()[pName] && unmappedFiles.length > 0) {
                AppState.updatePlaceholderMapping(pName, {
                    file: unmappedFiles.shift(),
                    size: '0.8',
                    caption: ''
                });
            }
        });

        this.renderImageList();
        this.renderPlaceholderList(uniquePlaceholderNames);
        this.updateMappingsButton(uniquePlaceholderNames.length);
        this.updateImageCounter();
    },

    updateImageCounter() {
        const count = AppState.getUploadedFiles().length;
        const imageCounter = DOMUtils.getElement('image-counter');
        const clearAllBtn = DOMUtils.getElement('clear-all-btn');

        if (count === 0) {
            imageCounter.textContent = 'No images uploaded';
            clearAllBtn.style.display = 'none';
        } else {
            imageCounter.textContent = `${count} image${count !== 1 ? 's' : ''} uploaded`;
            clearAllBtn.style.display = 'block';
        }
    },

    deleteImage(index) {
        const fileToRemove = AppState.getUploadedFiles()[index];
        AppState.removeFromUploadedFiles(index);

        // Remove mappings for this file
        Object.keys(AppState.getPlaceholderMappings()).forEach(key => {
            if (AppState.getPlaceholderMappings()[key] &&
                AppState.getPlaceholderMappings()[key].file === fileToRemove) {
                AppState.getPlaceholderMappings()[key].file = null;
            }
        });

        this.updateMappingsAndUI();
    },

    clearAllImages() {
        if (AppState.getUploadedFiles().length > 0) {
            if (confirm(`Are you sure you want to remove all ${AppState.getUploadedFiles().length} images?`)) {
                AppState.clearUploadedFiles();
                Object.keys(AppState.getPlaceholderMappings()).forEach(key => {
                    AppState.getPlaceholderMappings()[key].file = null;
                });
                this.updateMappingsAndUI();
            }
        }
    },

    handleEditorClick(event) {
        const pos = event.target.selectionStart;
        const clickedPlaceholder = AppState.getPlaceholderLocations().find(p =>
            pos >= p.startIndex && pos <= p.endIndex
        );

        if (clickedPlaceholder) {
            this.showTooltip(clickedPlaceholder.name, event);
        } else {
            this.hideTooltip();
        }
    },

    showTooltip(placeholderName, event) {
        const mapping = AppState.getPlaceholderMappings()[placeholderName];
        const tooltip = DOMUtils.getElement('image-tooltip');
        const tooltipImg = DOMUtils.getElement('tooltip-img');

        if (mapping && mapping.file) {
            tooltipImg.src = URL.createObjectURL(mapping.file);
            tooltip.style.left = `${event.clientX + 15}px`;
            tooltip.style.top = `${event.clientY + 15}px`;
            tooltip.style.display = 'block';
        } else {
            this.hideTooltip();
        }
    },

    handleEditorMouseMove(event) {
        const pos = event.target.selectionStart;
        const hoveredPlaceholder = AppState.getPlaceholderLocations().find(p =>
            pos >= p.startIndex && pos <= p.endIndex
        );

        if (hoveredPlaceholder) {
            this.showTooltip(hoveredPlaceholder.name, event);
        } else {
            this.hideTooltip();
        }
    },

    hideTooltip() {
        DOMUtils.getElement('image-tooltip').style.display = 'none';
    },

    insertPlaceholder() {
        const latexInput = DOMUtils.getElement('latex-input');
        const content = latexInput.value;
        const existingPlaceholders = content.match(/%%IMAGE(\d+)%%/g) || [];
        const existingNumbers = existingPlaceholders.map(p => parseInt(p.match(/\d+/)[0]));

        let nextNum = 1;
        while (existingNumbers.includes(nextNum)) {
            nextNum++;
        }

        const newPlaceholder = `%%IMAGE${nextNum}%%`;
        const pos = latexInput.selectionStart;

        latexInput.value = content.substring(0, pos) + newPlaceholder + content.substring(pos);
        latexInput.focus();
        latexInput.setSelectionRange(pos + newPlaceholder.length, pos + newPlaceholder.length);

        this.updateMappingsAndUI();
    },

    handleFiles(files) {
        AppState.addToUploadedFiles(Array.from(files));
        this.updateMappingsAndUI();
    },

    renderImageList() {
        const imageListDiv = DOMUtils.getElement('image-list');
        imageListDiv.innerHTML = '';

        AppState.getUploadedFiles().forEach((file, index) => {
            const assetDiv = DOMUtils.createElement('div', 'image-asset');
            assetDiv.draggable = true;
            assetDiv.ondragstart = (ev) => ev.dataTransfer.setData("fileIndex", index);

            const thumb = DOMUtils.createElement('img', 'thumbnail');
            thumb.src = URL.createObjectURL(file);

            const filename = DOMUtils.createElement('span', 'filename', file.name);

            const deleteBtn = DOMUtils.createElement('button', 'delete-btn', '×');
            deleteBtn.title = 'Remove this image';
            deleteBtn.onclick = (e) => {
                e.stopPropagation();
                this.deleteImage(index);
            };

            assetDiv.appendChild(thumb);
            assetDiv.appendChild(filename);
            assetDiv.appendChild(deleteBtn);
            imageListDiv.appendChild(assetDiv);
        });
    },

    renderPlaceholderList(placeholderNames) {
        const modalPlaceholderListDiv = DOMUtils.getElement('modal-placeholder-list');
        modalPlaceholderListDiv.innerHTML = '';

        placeholderNames.sort().forEach(pName => {
            const slotDiv = DOMUtils.createElement('div', 'placeholder-slot');
            slotDiv.dataset.placeholderName = pName;
            slotDiv.draggable = true;
            slotDiv.ondragstart = (ev) => ev.dataTransfer.setData("sourcePlaceholderName", pName);
            slotDiv.ondragover = (ev) => {
                ev.preventDefault();
                ev.target.closest('.placeholder-slot').classList.add('drag-over');
            };
            slotDiv.ondragleave = (ev) => ev.target.closest('.placeholder-slot').classList.remove('drag-over');
            slotDiv.ondrop = (ev) => this.dropOnPlaceholder(ev);

            const label = DOMUtils.createElement('span', 'placeholder-label', pName);
            const mapping = AppState.getPlaceholderMappings()[pName];

            const contentDiv = DOMUtils.createElement('div', 'placeholder-slot-content');
            const controlsDiv = DOMUtils.createElement('div', 'placeholder-controls');

            if (mapping && mapping.file) {
                const thumb = DOMUtils.createElement('img', 'thumbnail');
                thumb.src = URL.createObjectURL(mapping.file);

                const filename = DOMUtils.createElement('span', 'filename', mapping.file.name);

                const sizeControlDiv = DOMUtils.createElement('div', 'control-row');

                const sizeLabel = DOMUtils.createElement('label', '', 'Size:');
                sizeLabel.style.fontSize = '12px';
                sizeLabel.style.color = 'var(--text-secondary)';

                const sizeInput = DOMUtils.createElement('input');
                sizeInput.type = 'text';
                sizeInput.value = mapping.size || '0.8';
                sizeInput.style.width = '50px';
                sizeInput.style.background = 'var(--bg-primary)';
                sizeInput.style.color = 'var(--text-primary)';
                sizeInput.style.border = '1px solid var(--border-color)';
                sizeInput.style.borderRadius = 'var(--radius-sm)';
                sizeInput.style.padding = '4px';
                sizeInput.style.textAlign = 'center';
                sizeInput.onchange = (e) => {
                    AppState.getPlaceholderMappings()[pName].size = e.target.value;
                };
                sizeInput.onclick = (e) => e.stopPropagation();

                sizeControlDiv.appendChild(sizeLabel);
                sizeControlDiv.appendChild(sizeInput);

                const captionControlDiv = DOMUtils.createElement('div', 'caption-control');

                const captionLabel = DOMUtils.createElement('label', '', 'Figure Caption:');
                captionLabel.htmlFor = `caption-${pName}`;

                const captionInput = DOMUtils.createElement('input');
                captionInput.type = 'text';
                captionInput.id = `caption-${pName}`;
                captionInput.placeholder = 'Enter custom caption...';
                captionInput.value = mapping.caption || '';
                captionInput.onchange = (e) => {
                    AppState.getPlaceholderMappings()[pName].caption = e.target.value;
                };
                captionInput.onclick = (e) => e.stopPropagation();

                const captionHint = DOMUtils.createElement('div', 'caption-hint');
                captionHint.textContent = mapping.caption ?
                    `Will display as: "${mapping.caption}"` : 'Leave empty for filename';

                captionControlDiv.appendChild(captionLabel);
                captionControlDiv.appendChild(captionInput);
                captionControlDiv.appendChild(captionHint);

                controlsDiv.appendChild(sizeControlDiv);
                controlsDiv.appendChild(captionControlDiv);

                contentDiv.appendChild(thumb);
                contentDiv.appendChild(filename);
            } else {
                const noImageText = DOMUtils.createElement('span', 'filename', 'No image mapped');
                noImageText.style.color = 'var(--text-secondary)';
                contentDiv.appendChild(noImageText);
            }

            slotDiv.appendChild(label);
            slotDiv.appendChild(contentDiv);
            slotDiv.appendChild(controlsDiv);
            modalPlaceholderListDiv.appendChild(slotDiv);
        });
    },

    updateMappingsButton(placeholderCount) {
        const mappingsBtn = DOMUtils.getElement('manage-mappings-btn');
        const mappedPlaceholders = Object.keys(AppState.getPlaceholderMappings()).filter(pName => {
            const uniqueNames = new Set(AppState.getPlaceholderLocations().map(p => p.name));
            return uniqueNames.has(pName) &&
                AppState.getPlaceholderMappings()[pName] &&
                AppState.getPlaceholderMappings()[pName].file;
        });

        const mappedCount = mappedPlaceholders.length;
        mappingsBtn.textContent = `Manage Mappings (${mappedCount}/${placeholderCount})`;
    },

    dropOnPlaceholder(ev) {
        ev.preventDefault();
        const targetSlot = ev.target.closest('.placeholder-slot');
        targetSlot.classList.remove('drag-over');
        const targetPlaceholderName = targetSlot.dataset.placeholderName;
        const fileIndex = ev.dataTransfer.getData("fileIndex");
        const sourcePlaceholderName = ev.dataTransfer.getData("sourcePlaceholderName");

        if (fileIndex !== "") {
            const currentMapping = AppState.getPlaceholderMappings()[targetPlaceholderName] || {};
            AppState.updatePlaceholderMapping(targetPlaceholderName, {
                file: AppState.getUploadedFiles()[fileIndex],
                size: currentMapping.size || '0.8',
                caption: currentMapping.caption || ''
            });
        } else if (sourcePlaceholderName !== "" && sourcePlaceholderName !== targetPlaceholderName) {
            // Swap mappings
            const temp = AppState.getPlaceholderMappings()[targetPlaceholderName];
            AppState.updatePlaceholderMapping(
                targetPlaceholderName,
                AppState.getPlaceholderMappings()[sourcePlaceholderName]
            );
            AppState.updatePlaceholderMapping(sourcePlaceholderName, temp);
        }

        this.updateMappingsAndUI();
    },

    openMappingsModal() {
        DOMUtils.getElement('mappings-modal').style.display = 'flex';
    },

    closeMappingsModal() {
        DOMUtils.getElement('mappings-modal').style.display = 'none';
    }
};