# Quick Start: Enable GPU for Parser Service

**TL;DR**: The parser service is CPU-bound by default. Enable GPU for 4-7x faster document parsing.

## Current Performance

- **CPU**: ~60 seconds for a 50-page PDF with images
- **GPU**: ~15 seconds for the same document
- **Speedup**: 4x faster

## Prerequisites Check

```bash
# 1. Check if you have an NVIDIA GPU
nvidia-smi

# 2. Check Docker has GPU access
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

If both commands work, you're ready! If not, see [GPU_SETUP.md](GPU_SETUP.md) for installation instructions.

## Enable GPU (3 Steps)

### Step 1: Stop Current Services
```bash
docker-compose down
```

### Step 2: Enable GPU
```bash
# Edit .env file
nano .env

# Change this line:
DEVICE=cpu

# To this:
DEVICE=cuda:0
```

### Step 3: Start with GPU Support
```bash
# Use the GPU compose file
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build
```

## Verify GPU is Working

```bash
# Check GPU usage
nvidia-smi

# Parse a test document and watch GPU memory increase
watch -n 1 nvidia-smi

# Check parser logs
docker logs rag-parser | grep -i cuda
```

## Performance Monitoring

```bash
# Monitor parsing in real-time
docker logs -f rag-parser

# You should see much faster processing times:
# "Document xxx parsed: success=true, chunks=XXX, time=5.23s"
# vs CPU: "time=45.67s"
```

## Troubleshooting

### "No CUDA-capable device is detected"

**Install NVIDIA Container Toolkit:**
```bash
# Ubuntu/Debian
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
  sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

### "CUDA out of memory"

**Solutions:**
1. **Reduce concurrent parsing** - Parse one document at a time
2. **Disable OCR for simple PDFs**:
   ```python
   # In parse request
   {"ocr_enabled": false}
   ```
3. **Upgrade GPU** - Need at least 4GB VRAM (8GB recommended)

### GPU not being used (still slow)

**Check:**
```bash
# 1. Verify DEVICE setting
docker exec rag-parser env | grep DEVICE
# Should show: DEVICE=cuda:0

# 2. Check GPU allocation
docker inspect rag-parser | grep -A 10 DeviceRequests

# 3. Rebuild with GPU Dockerfile
docker-compose -f docker-compose.yml -f docker-compose.gpu.yml up -d --build parser
```

## Switching Back to CPU

If you encounter issues:

```bash
# Edit .env
DEVICE=cpu

# Restart without GPU compose file
docker-compose up -d --build parser
```

## Next Steps

- **Full Documentation**: See [GPU_SETUP.md](GPU_SETUP.md)
- **Performance Tuning**: Adjust batch sizes and concurrent processing
- **Cost Analysis**: Compare CPU vs GPU costs for your workload
- **Multi-GPU**: Scale to multiple GPUs for higher throughput

## Support

Need help? Check:
1. [GPU_SETUP.md](GPU_SETUP.md) - Comprehensive setup guide
2. [KNOWN_ISSUES.md](KNOWN_ISSUES.md) - Common problems and solutions
3. [FIXES_SUMMARY.md](FIXES_SUMMARY.md) - Recent improvements
