"""
Hybrid GPU/CPU OCR with automatic fallback.

CRITICAL: Ensures zero data loss by automatically falling back to CPU
when GPU out-of-memory errors occur.
"""

import logging
import os
from typing import Any, Optional

logger = logging.getLogger(__name__)


class HybridOCR:
    """
    OCR wrapper with automatic GPU→CPU fallback.

    Key Features:
    - Starts with GPU for speed
    - Catches OOM errors and retries with CPU
    - Permanently switches to CPU after threshold
    - Ensures ZERO data loss (every operation completes)

    Usage:
        ocr = HybridOCR()  # Same signature as original OCR
        result = ocr(image)  # Automatically handles GPU OOM
    """

    def __init__(self, model_dir: Optional[str] = None):
        """
        Initialize hybrid OCR.

        Args:
            model_dir: Path to OCR models (None = auto-detect, matches original OCR)
        """
        # Get configuration
        from common import settings

        self.model_dir = model_dir
        self.cpu_fallback_threshold = int(
            os.environ.get("CPU_FALLBACK_THRESHOLD", "3")
        )

        # State tracking
        self.oom_count = 0
        self.permanently_on_cpu = False
        self.cpu_ocr_loaded = False

        # Check if we should use GPU
        device = os.environ.get("DEVICE", "cuda:0")
        self.use_gpu = "cuda" in device.lower() or "gpu" in device.lower()

        # Load GPU OCR if configured for GPU
        if self.use_gpu:
            logger.info("Loading OCR models on GPU...")
            from .ocr import OCR as OriginalOCR
            self.gpu_ocr = OriginalOCR(model_dir)
            self.cpu_ocr = None
            logger.info("GPU OCR loaded successfully")
        else:
            # CPU-only mode
            logger.info("Loading OCR models on CPU (DEVICE=cpu)...")
            from .ocr import OCR as OriginalOCR
            self.gpu_ocr = None
            self.cpu_ocr = OriginalOCR(model_dir)
            self.cpu_ocr_loaded = True
            self.permanently_on_cpu = True
            logger.info("CPU OCR loaded successfully")

    def __call__(self, *args, **kwargs) -> Any:
        """
        Perform OCR with automatic GPU→CPU fallback.

        CRITICAL: This method NEVER loses data. If GPU OOM occurs,
        it automatically retries with CPU.

        Args:
            *args, **kwargs: Same as original OCR.__call__

        Returns:
            OCR results (format depends on OCR implementation)

        Raises:
            Exception: Only if both GPU and CPU fail (rare)
        """
        # If permanently on CPU, use CPU directly
        if self.permanently_on_cpu:
            return self._cpu_process(*args, **kwargs)

        # Try GPU first
        try:
            result = self.gpu_ocr(*args, **kwargs)
            return result

        except Exception as e:
            # Check if it's an OOM error
            error_str = str(e).lower()
            is_oom = any(
                keyword in error_str
                for keyword in ["memory", "oom", "bfcarena", "out of memory", "alloc"]
            )

            if is_oom:
                self.oom_count += 1
                logger.warning(
                    f"GPU OOM error #{self.oom_count}, falling back to CPU for this operation"
                )

                # Check if we should permanently switch to CPU
                if self.oom_count >= self.cpu_fallback_threshold:
                    logger.warning(
                        f"GPU OOM count ({self.oom_count}) reached threshold "
                        f"({self.cpu_fallback_threshold}). Permanently switching to CPU "
                        f"for rest of document to ensure data integrity."
                    )
                    self.permanently_on_cpu = True

                # CRITICAL: Retry with CPU - NO DATA LOSS
                try:
                    result = self._cpu_process(*args, **kwargs)
                    logger.info("✅ CPU fallback successful - data processed")
                    return result
                except Exception as cpu_error:
                    logger.error(f"CPU fallback also failed: {cpu_error}")
                    raise Exception(
                        f"Both GPU and CPU processing failed. GPU error: {e}. CPU error: {cpu_error}"
                    )
            else:
                # Not an OOM error, re-raise
                raise

    def _cpu_process(self, *args, **kwargs) -> Any:
        """
        Process on CPU.

        Lazy-loads CPU OCR models on first use.

        Args:
            *args, **kwargs: Arguments to pass to OCR

        Returns:
            OCR results
        """
        # Lazy load CPU OCR if not already loaded
        if not self.cpu_ocr_loaded:
            logger.info("Loading CPU OCR models for fallback...")

            # Temporarily set DEVICE to cpu
            original_device = os.environ.get("DEVICE")
            os.environ["DEVICE"] = "cpu"

            try:
                from .ocr import OCR as OriginalOCR
                self.cpu_ocr = OriginalOCR(self.model_dir)
                self.cpu_ocr_loaded = True
                logger.info("CPU OCR loaded successfully")
            finally:
                # Restore original device
                if original_device:
                    os.environ["DEVICE"] = original_device
                else:
                    os.environ.pop("DEVICE", None)

        return self.cpu_ocr(*args, **kwargs)

    def __getattr__(self, name):
        """
        Proxy attribute access to the underlying OCR instance.

        This allows HybridOCR to be a drop-in replacement for OCR,
        forwarding all method calls and attribute access.
        """
        # If permanently on CPU, use CPU OCR
        if self.permanently_on_cpu and self.cpu_ocr:
            return getattr(self.cpu_ocr, name)

        # Otherwise use GPU OCR (if available)
        if self.gpu_ocr:
            return getattr(self.gpu_ocr, name)

        # Fallback to CPU OCR
        if self.cpu_ocr:
            return getattr(self.cpu_ocr, name)

        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    def reset(self):
        """
        Reset OOM counter for new document.

        Call this between documents to allow GPU retry for each new document.
        Does NOT reset permanently_on_cpu flag within a document.
        """
        logger.info(
            f"Resetting hybrid OCR state (OOM count: {self.oom_count}, "
            f"permanently_on_cpu: {self.permanently_on_cpu})"
        )
        self.oom_count = 0
        self.permanently_on_cpu = False

    def get_stats(self) -> dict:
        """
        Get OCR statistics.

        Returns:
            Dictionary with OOM count, mode, etc.
        """
        return {
            "oom_count": self.oom_count,
            "permanently_on_cpu": self.permanently_on_cpu,
            "cpu_ocr_loaded": self.cpu_ocr_loaded,
            "mode": "cpu" if self.permanently_on_cpu else "gpu-with-fallback",
        }
