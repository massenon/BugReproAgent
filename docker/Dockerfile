FROM python:3.10-slim-bullseye

LABEL maintainer="BugReproAgent Authors"
LABEL description="Replication package for BugReproAgent (EMSE 2025)"

# System dependencies
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgl1 \
    libglib2.0-0 \
    android-tools-adb \
    git \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy package
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Install CLIP
RUN pip install --no-cache-dir \
    git+https://github.com/openai/CLIP.git

# Verify installation
RUN python -c "import vaderSentiment; from sentence_transformers import SentenceTransformer; print('OK')"

# Default entrypoint
ENTRYPOINT ["python", "source_code/agent/bugreproagent.py"]
CMD ["--help"]
