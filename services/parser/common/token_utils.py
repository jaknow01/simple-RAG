"""
Token counting utilities for deepdoc compatibility.

Mirrors RAGFlow's common/token_utils.py implementation.
"""

import tiktoken

# Global encoder instance (lazy loaded)
_encoder = None


def _get_encoder():
    """Get or create the tiktoken encoder."""
    global _encoder
    if _encoder is None:
        _encoder = tiktoken.get_encoding("cl100k_base")
    return _encoder


def num_tokens_from_string(text: str) -> int:
    """
    Count the number of tokens in a string using tiktoken.

    Uses cl100k_base encoding (compatible with GPT-4, text-embedding-3-*).

    Args:
        text: The text to count tokens for

    Returns:
        Number of tokens in the text
    """
    if not text:
        return 0
    encoder = _get_encoder()
    return len(encoder.encode(text))


def truncate(text: str, max_len: int) -> str:
    """
    Truncate text to a maximum number of tokens.

    Args:
        text: The text to truncate
        max_len: Maximum number of tokens

    Returns:
        Truncated text
    """
    if not text:
        return text

    encoder = _get_encoder()
    tokens = encoder.encode(text)

    if len(tokens) <= max_len:
        return text

    return encoder.decode(tokens[:max_len])
