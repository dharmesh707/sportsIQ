
# Use Python 3.11 for compatibility with the project
FROM python:3.11-slim

# Prevent Python from buffering logs and writing bytecode
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV POSE_BACKEND=rtmpose
ENV XDG_CACHE_HOME=/opt/cache

# Set the working directory inside the container
WORKDIR /app
RUN mkdir -p /app/data /opt/cache

# Install system libraries required by OpenCV and MediaPipe
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first for better build caching
COPY backend/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Pre-download RTMPose lightweight (YOLOX-tiny + RTMPose-s) ONNX weights at build time
RUN python -c "from rtmlib import Body; Body(mode='lightweight', to_openpose=False, backend='onnxruntime', device='cpu')"

# Copy backend source code and pose model
# Copy backend source code, analysis scripts, and pose model
COPY backend/app ./app
COPY backend/data/reference ./data/reference
COPY backend/models ./models
COPY backend/scripts ./scripts

# Expose the FastAPI port
EXPOSE 8000

# Start the API
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
