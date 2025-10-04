// Application constants and configuration
const CONSTANTS = {
    DEFAULT_LATEX: `\\documentclass{article}
\\usepackage{graphicx}
\\usepackage{amsmath}
\\usepackage{tikz}
\\usetikzlibrary{shapes,arrows,positioning}
\\usepackage{booktabs}
\\title{Asura Smart Canvas}
\\author{Your Name}
\\date{\\today}
\\begin{document}
\\maketitle
\\section{Introduction}
Welcome to Asura! This is an intelligent research assistant designed to streamline your workflow.
\\subsection{Getting Started}
- Use the left panel to search for academic papers or upload your own PDFs.
- Add papers to your library to chat with them or include them in an AI-powered research compilation.
- Use the Alchemist (Ctrl+K) to generate complex LaTeX like tables, equations, and diagrams from simple descriptions.
- Insert image placeholders using the button and map your uploaded images to them in the "Manage Mappings" modal.

\\section{Image Placeholders}
Here is an example of an image placeholder. Upload an image and it will be automatically mapped.
%%IMAGE1%%
\\section{Conclusion}
Happy researching!
%%IMAGE2%%
\\end{document}`,

    ALCHEMIST_COMMANDS: [
        {
            command: "/table",
            title: "Create Table",
            description: "Generate professional LaTeX tables from description",
            icon: "📊",
            type: "table"
        },
        {
            command: "/equation",
            title: "Create Equation",
            description: "Generate mathematical equations from description",
            icon: "Σ",
            type: "equation"
        },
        {
            command: "/diagram",
            title: "Create Diagram",
            description: "Generate TikZ diagrams from description",
            icon: "○",
            type: "diagram"
        }
    ],

    BACKEND_URL: "http://localhost:8000"
};