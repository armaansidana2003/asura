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
*   **One-Click Import:** Found a paper you like? One click adds it to your personal library, downloads the PDF, and makes it ready for AI analysis.

### 📚 The Librarian & The Knowledge Base

Your library is the heart of your research. Asura turns your collection of PDFs into a searchable, intelligent knowledge base.

*   **PDF Management:** Download papers directly from search results or upload your own PDFs.
*   **Automatic BibTeX:** Asura automatically generates a clean BibTeX entry for every paper you import and adds it to your project's `references.bib` file.
*   **Vector Embeddings:** When you add a paper, Asura reads and "understands" it, storing its knowledge in a local vector database for lightning-fast semantic search.

### 💬 AI Paper Chat: Have a Conversation with Your Research

Don't just read papers—understand them. Ask questions in plain English and get instant, context-aware answers based on the paper's content.

*   **Deep Understanding:** Ask about methodology, key findings, or definitions of complex terms across documents of any length.
*   **Multi-Paper Synthesis:** Ask questions across your entire library to synthesize information from multiple sources at once.
*   **Streaming & Cancellable:** Get real-time answers and maintain full control by stopping generation at any time.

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
*   **RAG & Vector Search:** ChromaDB & Sentence-Transformers
*   **Deployment:** Docker & Docker Compose
*   **LaTeX Compilation:** TeX Live

---

## 🚀 Getting Started

Asura runs entirely in Docker and is designed for a simple, universal setup. The same commands work on Windows, macOS, and Linux.

### Prerequisites

*   **Docker:** You must have Docker installed and running.
    *   **macOS & Windows:** Install **[Docker Desktop](https://www.docker.com/products/docker-desktop/)**.
    *   **Linux:** Install **[Docker Engine](https://docs.docker.com/engine/install/)** and the **[Docker Compose Plugin](https://docs.docker.com/compose/install/)**.
*   **(Optional) NVIDIA GPU:** For a massive performance boost, you must have an NVIDIA GPU and the [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) installed on your system.

### Installation & Launch

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/armaansidana2003/asura.git
    cd asura
    ```

2.  **(Optional) Enable GPU Acceleration:**
    Asura works on your CPU by default. If you have a compatible NVIDIA GPU, enable hardware acceleration by renaming one file.
    *   In **Windows Command Prompt**: `rename compose.override.yml compose.override.yml.bak` (This is just an example, the file name might be different in your repo)
    *   In **macOS or Linux Terminal**: `mv compose.override.yml.example compose.override.yml`

3.  **Build and Run Asura:**
    This single command builds all the necessary Docker images and starts the application.
    ```bash
    docker-compose up --build -d
    ```
    > **First-Time Setup Note:** The initial build can take a significant amount of time (10-30 minutes depending on your internet and machine). It has to download the base Python image, install a full TeX Live distribution (~5GB), and then download the `codellama:7b` AI model (~4GB). Subsequent startups will be much faster.

4.  **Access Asura:**
    Once the startup process is complete (you can monitor progress with `docker-compose logs -f`), navigate to **`http://127.0.0.1:8080`** in your web browser.

### Troubleshooting

If you encounter errors after making changes or pulling updates, your Docker cache may be causing issues. To force a complete, clean rebuild, run the following commands:

1.  **Stop and remove everything:**
    ```bash
    docker-compose down -v
    ```
2.  **Clean up Docker system cache (optional but recommended):**
    ```bash
    docker system prune -af
    ```
3.  **Rebuild from scratch:**
    ```bash
    docker-compose up --build -d
    ```

### Managing Asura

*   **To view the application logs:** `docker-compose logs -f`
*   **To stop the application:** `docker-compose down`

---

## 🙌 Contributing & Contact

Asura is a source-available project, and contributions are welcome! Feel free to open an issue to report a bug, suggest a feature, or create a pull request.

-   **Creator:** Armaan Sidana
-   **LinkedIn:** [https://www.linkedin.com/in/armaan-sidana/](https://www.linkedin.com/in/armaan-sidana/)
-   **GitHub Issues:** [https://github.com/armaansidana2003/asura/issues](https://github.com/armaansidana2003/asura/issues)

## 📄 License

This project is licensed under the **PolyForm Shield 1.0.0** license. You can view the full license text in the [LICENSE](LICENSE) file.

**TL;DR:** You are free to use, modify, and distribute this software for **non-commercial purposes only**. Any use of this software in a commercial product, service, or business is strictly prohibited.