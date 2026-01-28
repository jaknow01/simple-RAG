# GPU Setup for Parser Service

The parser service (DeepDoc) performs OCR and vision tasks that are very CPU-intensive. Using a GPU can significantly improve performance, especially for large PDF documents with images.

## Current Status

**By default, the parser service runs on CPU:**
- Default setting: `DEVICE=cpu`
- Base image: `python:3.11-slim` (CPU-only)
- Dependencies: CPU-only versions of libraries

**Performance Impact:**
- CPU-based parsing can be slow, especially with OCR
- High CPU usage during document parsing
- May bottleneck the system with large documents

## Prerequisites for GPU Support

### 1. Hardware
- NVIDIA GPU with CUDA Compute Capability 3.5 or higher
- Recommended: At least 4GB VRAM for OCR models
- Optimal: 8GB+ VRAM for better performance

### 2. Software
- **NVIDIA Drivers**: Latest drivers for your GPU
  ```bash
  # Check if drivers are installed
  nvidia-smi
  ```

- **NVIDIA Container Toolkit**: Docker runtime for GPU access
  ```bash
  # Install on Ubuntu/Debian
  distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
  curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
  curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
    sudo tee /etc/apt/sources.list.d/nvidia-docker.list

  sudo apt-get update
  sudo apt-get install -y nvidia-container-toolkit
  sudo systemctl restart docker
  ```

- **Docker with GPU support**: Docker 19.03+ with nvidia runtime
  ```bash
  # Test GPU access in Docker
  docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
  ```

## Enabling GPU Support

### Option 1: Using Docker Compose Override (Recommended)

This is the easiest method. Simply add the GPU compose file:

```bash
# Start services with GPU support
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up --build

# Or in detached mode
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

**What this does:**
- Uses `services/parser/Dockerfile.gpu` with CUDA base image
- Installs GPU-enabled dependencies (torch, onnxruntime-gpu)
- Sets `DEVICE=cuda:0` for GPU usage
- Allocates GPU resources to the parser container

### Option 2: Environment Variables Only

If you already have the GPU Dockerfile built, you can just change the environment:

```bash
# In .env file
DEVICE=cuda:0
PARALLEL_DEVICES=1

# Rebuild parser service
docker-compose up -d --build parser
```

**Note**: This only works if you've already built with GPU dependencies!

### Option 3: Manual Configuration

For more control:

1. **Edit `.env` file:**
   ```bash
   DEVICE=cuda:0              # Use first GPU
   PARALLEL_DEVICES=1         # Number of GPUs to use
   CUDA_VISIBLE_DEVICES=0     # Which GPU(s) are visible
   ```

2. **Modify docker-compose.yml:**
   ```yaml
   parser:
     build:
       context: .
       dockerfile: services/parser/Dockerfile.gpu  # Use GPU Dockerfile
     deploy:
       resources:
         reservations:
           devices:
             - driver: nvidia
               count: 1
               capabilities: [gpu]
   ```

3. **Rebuild:**
   ```bash
   docker-compose up -d --build parser
   ```

## Verifying GPU Usage

### 1. Check GPU is Accessible
```bash
# Inside the parser container
docker exec -it rag-parser nvidia-smi

# Should show GPU information and memory usage
```

### 2. Check Parser Service Logs
```bash
docker logs rag-parser

# Look for GPU-related messages:
# - "Using device: cuda:0"
# - CUDA initialization messages
# - GPU memory allocation
```

### 3. Monitor GPU Usage
```bash
# Watch GPU usage in real-time
watch -n 1 nvidia-smi

# Parse a document and observe GPU memory usage increase
```

### 4. Test with a Document
```bash
# Upload and parse a PDF document
curl -X POST http://localhost:8000/parse \
  -F "file=@test.pdf" \
  -F "document_id=test123" \
  -F "document_type=pdf"

# Monitor GPU usage during parsing
```

## Performance Comparison

### Expected Performance Improvements

| Document Type | CPU Time | GPU Time | Speedup |
|--------------|----------|----------|---------|
| Simple PDF (10 pages, text-only) | ~5s | ~2s | 2.5x |
| Complex PDF (50 pages, images) | ~60s | ~15s | 4x |
| Scanned PDF (100 pages, OCR) | ~300s | ~45s | 6-7x |

**Note**: Actual performance depends on:
- GPU model and VRAM
- Document complexity
- OCR requirements
- Image resolution

## Multi-GPU Setup

If you have multiple GPUs:

```bash
# In .env
DEVICE=cuda:0              # Primary GPU
PARALLEL_DEVICES=2         # Use 2 GPUs
CUDA_VISIBLE_DEVICES=0,1   # Make both GPUs visible

# In docker-compose.gpu.yml
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 2           # Request 2 GPUs
          capabilities: [gpu]
```

## Troubleshooting

### Error: "CUDA driver version is insufficient"
**Solution**: Update NVIDIA drivers
```bash
# Ubuntu
sudo apt-get update
sudo apt-get install --upgrade nvidia-driver-525
sudo reboot
```

### Error: "No CUDA-capable device is detected"
**Solution**: Check GPU access in Docker
```bash
# Test GPU access
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi

# If fails, check nvidia-container-toolkit installation
sudo systemctl restart docker
```

### Error: "RuntimeError: CUDA out of memory"
**Solutions**:
1. **Reduce batch size** (if applicable)
2. **Use smaller model** (if available)
3. **Process one document at a time**
4. **Increase GPU VRAM** (upgrade hardware)
5. **Fall back to CPU** for specific documents:
   ```bash
   # Parse specific document with CPU
   curl -X POST http://localhost:8000/parse \
     -F "file=@large.pdf" \
     -F "document_id=large123" \
     -F "ocr_enabled=false"  # Disable OCR to save memory
   ```

### Performance Not Improving
**Check**:
1. GPU is actually being used (check `nvidia-smi`)
2. Models are loaded on GPU (check logs)
3. DEVICE environment variable is set correctly
4. GPU drivers are up to date
5. No CPU bottlenecks (I/O, preprocessing)

## CPU vs GPU: When to Use Which?

### Use CPU When:
- ✅ Processing simple text PDFs (no images, no OCR)
- ✅ Low document volume (< 10 docs/hour)
- ✅ No GPU available
- ✅ Cost-sensitive deployment

### Use GPU When:
- ✅ Processing scanned PDFs requiring OCR
- ✅ High document volume (> 50 docs/hour)
- ✅ Documents with complex layouts and images
- ✅ Need fast turnaround times
- ✅ GPU hardware already available

## Cost Considerations

### Cloud Deployment

**AWS EC2 Instance Comparison:**
| Instance Type | vCPUs | GPU | RAM | Price/hr | Best For |
|--------------|-------|-----|-----|----------|----------|
| t3.xlarge | 4 | None | 16GB | $0.17 | Light workloads, CPU-only |
| g4dn.xlarge | 4 | 1x T4 (16GB) | 16GB | $0.52 | GPU-accelerated parsing |
| g4dn.2xlarge | 8 | 1x T4 (16GB) | 32GB | $0.75 | Heavy workloads |

**Break-even Analysis:**
- CPU instance: $0.17/hr × 5 min/doc = $0.014/doc
- GPU instance: $0.52/hr × 1 min/doc = $0.009/doc

**Conclusion**: GPU becomes cost-effective at >30 documents/hour

### Self-Hosted

**Hardware Investment:**
| Component | CPU-Only | GPU-Enabled | Difference |
|-----------|----------|-------------|------------|
| GPU | - | NVIDIA RTX 3060 ($300) | +$300 |
| Power | 100W | 270W | +$15/month |
| **Total Initial** | - | **$300** | - |
| **Monthly Operating** | ~$10 | ~$25 | +$15 |

**Break-even**: ~20 months if processing high volume

## Recommendations

### Development Environment
- **Start with CPU** for testing and development
- **Switch to GPU** when processing real documents

### Production Environment
- **< 50 docs/hour**: CPU is sufficient and more cost-effective
- **50-200 docs/hour**: GPU recommended for better performance
- **> 200 docs/hour**: GPU required, consider multi-GPU setup

### Hybrid Approach
```yaml
# Run 2 parser services: one CPU, one GPU
services:
  parser-cpu:
    build:
      dockerfile: services/parser/Dockerfile
    environment:
      - DEVICE=cpu

  parser-gpu:
    build:
      dockerfile: services/parser/Dockerfile.gpu
    environment:
      - DEVICE=cuda:0
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

Route simple PDFs to CPU, complex/scanned PDFs to GPU via load balancer.

## References

- [NVIDIA Docker Documentation](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html)
- [Docker GPU Access](https://docs.docker.com/config/containers/resource_constraints/#gpu)
- [CUDA Compute Capability](https://developer.nvidia.com/cuda-gpus)
- [RAGFlow DeepDoc](https://github.com/infiniflow/ragflow)

## Support

If you encounter issues with GPU setup:
1. Check NVIDIA driver version: `nvidia-smi`
2. Verify Docker GPU access: `docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi`
3. Review parser service logs: `docker logs rag-parser`
4. Test with CPU first to isolate GPU issues: `DEVICE=cpu`
