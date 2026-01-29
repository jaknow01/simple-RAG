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
        ocr = HybridOCR(model_dir, device_id=0)
        result = ocr(image)  # Automatically handles GPU OOM
    """

    def __init__(
        self,
        model_dir: str,
        device_id: Optional[int] = None,
        cpu_fallback_threshold: int = 3,
    ):
        """
        Initialize hybrid OCR.

        Args:
            model_dir: Path to OCR models
            device_id: GPU device ID (None for CPU, 0+ for GPU)
            cpu_fallback_threshold: Switch to CPU after N OOM errors
        """
        self.model_dir = model_dir
        self.initial_device_id = device_id
        self.cpu_fallback_threshold = cpu_fallback_threshold

        # State tracking
        self.oom_count = 0
        self.permanently_on_cpu = False
        self.cpu_ocr_loaded = False

        # Load GPU OCR if device_id specified
        if device_id is not None:
            logger.info(f"Loading OCR models on GPU (device {device_id})...")
            from .ocr import OCR
            self.gpu_ocr = OCR(model_dir, device_id=device_id)
            self.cpu_ocr = None
            logger.info("GPU OCR loaded successfully")
        else:
            # CPU-only mode
            logger.info("Loading OCR models on CPU...")
            from .ocr import OCR
            self.gpu_ocr = None
            self.cpu_ocr = OCR(model_dir, device_id=None)
            self.cpu_ocr_loaded = True
            self.permanently_on_cpu = True
            logger.info("CPU OCR loaded successfully")

    def __call__(self, img: Any) -> Any:
        """
        Perform OCR with automatic GPU→CPU fallback.

        CRITICAL: This method NEVER loses data. If GPU OOM occurs,
        it automatically retries with CPU.

        Args:
            img: Input image (numpy array or PIL Image)

        Returns:
            OCR results (format depends on OCR implementation)

        Raises:
            Exception: Only if both GPU and CPU fail (rare)
        """
        # If permanently on CPU, use CPU directly
        if self.permanently_on_cpu:
            return self._cpu_process(img)

        # Try GPU first
        try:
            result = self.gpu_ocr(img)
            return result

        except Exception as e:
            # Check if it's an OOM error
            error_str = str(e).lower()
            is_oom = any(
                keyword in error_str
                for keyword in ["memory", "oom", "bfcarena", "out of memory"]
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
                    result = self._cpu_process(img)
                    logger.info("CPU fallback successful - data processed")
                    return result
                except Exception as cpu_error:
                    logger.error(f"CPU fallback also failed: {cpu_error}")
                    raise Exception(
                        f"Both GPU and CPU processing failed. GPU error: {e}. CPU error: {cpu_error}"
                    )
            else:
                # Not an OOM error, re-raise
                raise

    def _cpu_process(self, img: Any) -> Any:
        """
        Process image on CPU.

        Lazy-loads CPU OCR models on first use.

        Args:
            img: Input image

        Returns:
            OCR results
        """
        # Lazy load CPU OCR if not already loaded
        if not self.cpu_ocr_loaded:
            logger.info("Loading CPU OCR models for fallback...")
            from .ocr import OCR
            self.cpu_ocr = OCR(self.model_dir, device_id=None)
            self.cpu_ocr_loaded = True
            logger.info("CPU OCR loaded successfully")

        return self.cpu_ocr(img)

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


def create_ocr_instance(model_dir: str, device_id: Optional[int] = None) -> Any:
    """
    Factory function to create OCR instance with hybrid fallback.

    Args:
        model_dir: Path to OCR models
        device_id: GPU device ID (None for CPU, 0+ for GPU)

    Returns:
        HybridOCR instance (if device_id is not None) or regular OCR (if CPU-only)
    """
    # Check environment variable for fallback configuration
    enable_fallback = os.environ.get("ENABLE_CPU_FALLBACK", "true").lower() == "true"
    fallback_threshold = int(os.environ.get("CPU_FALLBACK_THRESHOLD", "3"))

    if device_id is not None and enable_fallback:
        logger.info(
            f"Creating hybrid OCR with GPU {device_id} and CPU fallback "
            f"(threshold={fallback_threshold})"
        )
        return HybridOCR(
            model_dir,
            device_id=device_id,
            cpu_fallback_threshold=fallback_threshold,
        )
    else:
        # Regular OCR without fallback
        logger.info(f"Creating standard OCR (device_id={device_id}, no fallback)")
        from .ocr import OCR
        return OCR(model_dir, device_id=device_id)
