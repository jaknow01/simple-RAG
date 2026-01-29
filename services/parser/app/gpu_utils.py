"""
GPU memory detection and allocation utilities.

Automatically detects available GPU memory and calculates optimal
per-model allocation for platform-independent deployment.
"""

import logging
import os
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)


def get_gpu_memory_mb() -> Optional[int]:
    """
    Get total GPU memory in MB.

    Returns:
        Total GPU memory in MB, or None if GPU not available
    """
    try:
        # Try nvidia-smi first
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode == 0:
            memory_mb = int(result.stdout.strip().split('\n')[0])
            logger.info(f"Detected GPU memory: {memory_mb} MB")
            return memory_mb

    except (FileNotFoundError, subprocess.TimeoutExpired, ValueError) as e:
        logger.warning(f"Could not detect GPU memory via nvidia-smi: {e}")

    # Try PyTorch CUDA (if available)
    try:
        import torch
        if torch.cuda.is_available():
            memory_bytes = torch.cuda.get_device_properties(0).total_memory
            memory_mb = int(memory_bytes / (1024 * 1024))
            logger.info(f"Detected GPU memory via PyTorch: {memory_mb} MB")
            return memory_mb
    except (ImportError, Exception) as e:
        logger.warning(f"Could not detect GPU memory via PyTorch: {e}")

    logger.warning("GPU memory detection failed, will use defaults")
    return None


def calculate_ocr_memory_limit(
    total_gpu_mb: Optional[int],
    num_models: int = 3,
    allocation_percent: float = 0.8,
    default_per_model_mb: int = 1024
) -> int:
    """
    Calculate optimal per-model GPU memory limit.

    Strategy:
    - Use allocation_percent (default 80%) of total GPU memory
    - Divide equally among num_models (default 3: detector, recognizer, layout)
    - Fall back to default_per_model_mb if GPU detection fails

    Args:
        total_gpu_mb: Total GPU memory in MB (None if detection failed)
        num_models: Number of ONNX models that will be loaded
        allocation_percent: Percentage of GPU memory to use (0.0-1.0)
        default_per_model_mb: Fallback value if GPU detection fails

    Returns:
        Memory limit per model in MB

    Examples:
        # 6 GB GPU (like RTX 3060 Laptop)
        >>> calculate_ocr_memory_limit(6144, num_models=3, allocation_percent=0.8)
        1638  # 6144 * 0.8 / 3 = 1638 MB per model

        # 12 GB GPU (like RTX 3060 Desktop)
        >>> calculate_ocr_memory_limit(12288, num_models=3, allocation_percent=0.8)
        3276  # 12288 * 0.8 / 3 = 3276 MB per model

        # 24 GB GPU (like RTX 3090 or 4090)
        >>> calculate_ocr_memory_limit(24576, num_models=3, allocation_percent=0.8)
        6553  # 24576 * 0.8 / 3 = 6553 MB per model

        # GPU detection failed
        >>> calculate_ocr_memory_limit(None)
        1024  # Uses default
    """
    if total_gpu_mb is None:
        logger.warning(f"GPU memory unknown, using default {default_per_model_mb} MB per model")
        return default_per_model_mb

    # Calculate allocation
    total_allocation_mb = int(total_gpu_mb * allocation_percent)
    per_model_mb = int(total_allocation_mb / num_models)

    # Sanity check: ensure at least 512 MB per model
    if per_model_mb < 512:
        logger.warning(
            f"Calculated per-model memory ({per_model_mb} MB) is very low. "
            f"GPU may have insufficient memory ({total_gpu_mb} MB total)."
        )
        per_model_mb = max(per_model_mb, 512)

    logger.info(
        f"GPU allocation: {total_gpu_mb} MB total → "
        f"{total_allocation_mb} MB ({allocation_percent*100:.0f}%) → "
        f"{per_model_mb} MB per model (÷{num_models} models)"
    )

    return per_model_mb


def configure_gpu_memory() -> dict[str, str]:
    """
    Auto-configure GPU memory settings based on available hardware.

    Returns:
        Dictionary of environment variables to set
    """
    device = os.environ.get("DEVICE", "cuda:0")

    # Only configure if using GPU
    if "cuda" not in device.lower() and "gpu" not in device.lower():
        logger.info(f"Device is {device}, skipping GPU memory configuration")
        return {}

    # Detect GPU memory
    total_gpu_mb = get_gpu_memory_mb()

    # Calculate optimal allocation
    per_model_mb = calculate_ocr_memory_limit(
        total_gpu_mb=total_gpu_mb,
        num_models=3,  # Text detector, text recognizer, layout recognizer
        allocation_percent=0.8,  # Use 80% of GPU memory
        default_per_model_mb=1024  # Fallback if detection fails
    )

    # Build configuration
    config = {
        "OCR_GPU_MEM_LIMIT_MB": str(per_model_mb),
        "OCR_ARENA_EXTEND_STRATEGY": "kSameAsRequested",
        "OCR_BATCH_SIZE": "8",  # Conservative default
    }

    logger.info(f"GPU memory configuration: {config}")
    return config


def apply_gpu_config():
    """
    Apply GPU configuration to environment variables.

    Call this early in application startup before loading ONNX models.
    """
    config = configure_gpu_memory()

    for key, value in config.items():
        # Only set if not already set (allow manual override)
        if key not in os.environ:
            os.environ[key] = value
            logger.info(f"Set {key}={value}")
        else:
            logger.info(f"{key} already set to {os.environ[key]} (keeping manual override)")


if __name__ == "__main__":
    # Test GPU detection
    logging.basicConfig(level=logging.INFO)

    print("\n=== GPU Memory Detection Test ===\n")

    total_mb = get_gpu_memory_mb()
    if total_mb:
        print(f"✅ Detected: {total_mb} MB")

        print("\n=== Allocation Examples ===\n")
        for gpu_mb, name in [(6144, "RTX 3060 Laptop"), (12288, "RTX 3060 Desktop"), (24576, "RTX 3090/4090")]:
            per_model = calculate_ocr_memory_limit(gpu_mb)
            print(f"{name} ({gpu_mb} MB): {per_model} MB per model")
    else:
        print("❌ GPU detection failed")

    print("\n=== Current Configuration ===\n")
    config = configure_gpu_memory()
    for key, value in config.items():
        print(f"{key}={value}")
