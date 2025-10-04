FROM python:3.9-slim

WORKDIR /app

# Install system dependencies including a COMPLETE TeX Live installation and required tools
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    texlive-full \
    texlive-fonts-extra \
    texlive-science \
    texlive-latex-extra \
    texlive-latex-recommended \
    texlive-bibtex-extra \
    texlive-publishers \
    texlive-fonts-recommended \
    texlive-xetex \
    lmodern \
    fonts-inconsolata \
    curl \
    unzip \
    # Install specific missing packages using apt
    && apt-get install -y texlive-science texlive-pictures texlive-luatex \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Manually install missing packages that aren't in Debian repos
RUN mkdir -p /usr/local/share/texmf/tex/latex && \
    cd /usr/local/share/texmf/tex/latex && \
    # Download and install sectsty manually
    curl -fsSL https://mirrors.ctan.org/macros/latex/contrib/sectsty.zip -o sectsty.zip && \
    unzip -q sectsty.zip && \
    rm sectsty.zip && \
    # Update TeX file database
    mktexlsr

# Copy the requirements file first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/research_data

# Expose the port the app runs on
EXPOSE 8000

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]