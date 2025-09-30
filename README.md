<p align="center">
  <img src="https://i.imgur.com/3jVdUfT.png" alt="Asura Logo" width="500">
</p>

<h1 align="center">Asura</h1>
<p align="center"><i>(Armaan Sidana's Unique Research Assistant)</i></p>

<p align="center">
  <strong>An open-source, self-hosted, AI-native workspace to supercharge your academic research and writing.</strong>
</p>

<p align="center">
    <a href="https://github.com/armaansidana2003/asura/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-PolyForm%20Shield%201.0.0-3a5ccc?style=for-the-badge" alt="License"></a>
    <a href="https://github.com/armaansidana2003/asura/stargazers"><img src="https://img.shields.io/github/stars/armaansidana2003/asura?style=for-the-badge&color=yellow" alt="Stars"></a>
    <a href="https://github.com/armaansidana2003/asura/network/members"><img src="https://img.shields.io/github/forks/armaansidana2003/asura?style=for-the-badge&color=green" alt="Forks"></a>
</p>

> In ancient lore, "Asur" means demon. Asura is your ultimate weapon to **slay the demons of academic research**—writer's block, endless paper trails, formatting nightmares, and tedious literature reviews.

---

## ✨ Why Asura? The AI-Native Advantage

Overleaf is a great collaborative editor. Asura is a complete, AI-powered **research environment** you run on your own machine.

*   🧠 **Truly Intelligent:** AI isn't an afterthought; it's woven into every step of your workflow, from understanding papers to fixing your code.
*   🔒 **100% Private & Self-Hosted:** Your research, papers, and prompts never leave your machine. No subscriptions, no data tracking. Powered by Ollama.
*   ⚙️ **Unified Workflow:** Stop juggling a dozen different tools. Find, read, understand, cite, and write all in one seamless interface.

---

## 🔬 Core Features: A Tour of Your Arsenal

### 🗺️ The Cartographer: Your Guide to Knowledge

Never get lost in the sea of literature again. The Cartographer is your intelligent discovery engine.

*   **Massive Search:** Instantly query over 50 million academic papers from leading sources like **arXiv** and **Semantic Scholar**.
*   **Intelligent Ranking:** Results are sorted by relevance to get you to the most important information, faster.
*   **One-Click Import:** Found a paper you like? One click adds it to your personal library.

### 📚 The Librarian: Your Personal Research Vault

Your library is the heart of your research. The Librarian keeps it organized, accessible, and intelligent.

*   **PDF Management:** Download papers directly from search results or upload your own PDFs.
*   **Automatic BibTeX:** Asura automatically generates a clean BibTeX entry for every paper you import and adds it to your project's `references.bib` file.
*   **Centralized Library:** See all your collected research in one clean, searchable view.

### 💬 AI Paper Chat: Have a Conversation with Your Research

Don't just read papers—understand them. Ask questions in plain English and get instant, context-aware answers based on the paper's content.

*   **Deep Understanding:** Ask about methodology, key findings, or definitions of complex terms.
*   **Summarization:** Request summaries of the abstract, introduction, or conclusion.
*   **Cross-Reference (coming soon):** Ask questions across your entire library to synthesize information from multiple sources at once.

### ⚗️ The Alchemist: Transmute Ideas into Perfect LaTeX

Stop wrestling with complex LaTeX syntax. Describe what you want, and The Alchemist creates it for you. Simply press `Ctrl+K`.

*   **Tables from Text:** Describe a table—"a 3-column table comparing model accuracy and F1-score"—and get clean, professional `booktabs` code.
*   **Equations from Words:** Describe a formula—"Einstein's field equation"—and get perfectly formatted mathematical LaTeX.
*   **Diagrams from Descriptions:** Describe a flowchart or a neural network, and get a ready-to-use TikZ diagram.

### 🛡️ The AI Guardian: Your Personal LaTeX Debugger

LaTeX compilation errors are cryptic and frustrating. The AI Guardian analyzes your errors and provides clear, actionable suggestions to fix them.

*   **Error Analysis:** Instead of a confusing log file, get a plain-English explanation of what went wrong (e.g., "You have a typo in the `\section` command").
*   **Intelligent Suggestions:** The Guardian provides a code snippet with the suggested fix.
*   **One-Click Apply:** Apply the suggested fix directly to your editor and recompile instantly.

---

## 🛠️ Tech Stack

*   **Backend:** FastAPI (Python)
*   **Frontend:** Vanilla HTML, CSS, JavaScript
*   **AI:** Ollama with the `codellama:7b` model
*   **Deployment:** Docker & Docker Compose
*   **LaTeX Compilation:** TeX Live

---

## 🚀 Getting Started

Asura runs entirely in Docker. All you need is a machine with Docker installed.

### Prerequisites

*   **macOS & Windows:** Install **[Docker Desktop](https://www.docker.com/products/docker-desktop/)**.
*   **Linux:** Install **[Docker Engine](https://docs.docker.com/engine/install/)** and the **[Docker Compose Plugin](https://docs.docker.com/compose/install/)**.

_A GPU is recommended for the best AI performance but is not required._

### Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/armaansidana2003/asura.git
    cd asura
    ```

2.  **Build and run the application:**
    ```bash
    docker-compose up --build -d
    ```
    > **Note:** The first time you run this, Ollama will download the `codellama:7b` model (~4GB). This may take several minutes depending on your internet connection. Subsequent startups will be much faster.

3.  **Open Asura:**
    Once the build is complete, navigate to **`http://127.0.0.1:8080`** in your browser.

---

## 🙌 Contributing

Asura is a source-available project, and contributions are welcome! Feel free to open an issue to report a bug, suggest a feature, or create a pull request.

## 📄 License

This project is licensed under the **PolyForm Shield 1.0.0** license. You can view the full license text in the [LICENSE](LICENSE) file.

**TL;DR:** You are free to use, modify, and distribute this software for **non-commercial purposes only**. Any use of this software in a commercial product, service, or business is strictly prohibited.