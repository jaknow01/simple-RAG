"""
NLP utilities adapter for deepdoc compatibility.

Mirrors RAGFlow's rag/nlp module implementation.
"""

import re
from typing import Any

import chardet

from .rag_tokenizer import RagTokenizer

# Singleton tokenizer instance
rag_tokenizer = RagTokenizer()

# List of codecs to try for encoding detection
ALL_CODECS = [
    "utf-8", "gb2312", "gbk", "utf-16", "big5", "cp437",
    "cp850", "cp852", "cp855", "cp857", "cp858", "cp860",
    "cp861", "cp862", "cp863", "cp864", "cp865", "cp866",
    "cp869", "cp874", "cp932", "cp936", "cp949", "cp950",
    "cp1006", "cp1026", "cp1125", "cp1140", "cp1250", "cp1251",
    "cp1252", "cp1253", "cp1254", "cp1255", "cp1256", "cp1257",
    "cp1258", "euc_jp", "euc_jis_2004", "euc_jisx0213", "euc_kr",
    "gb18030", "hz", "iso2022_jp", "iso2022_jp_1", "iso2022_jp_2",
    "iso2022_jp_2004", "iso2022_jp_3", "iso2022_jp_ext", "iso2022_kr",
    "latin_1", "iso8859_2", "iso8859_3", "iso8859_4", "iso8859_5",
    "iso8859_6", "iso8859_7", "iso8859_8", "iso8859_9", "iso8859_10",
    "iso8859_11", "iso8859_13", "iso8859_14", "iso8859_15", "iso8859_16",
    "johab", "koi8_r", "koi8_t", "koi8_u", "kz1048", "mac_cyrillic",
    "mac_greek", "mac_iceland", "mac_latin2", "mac_roman", "mac_turkish",
    "ptcp154", "shift_jis", "shift_jis_2004", "shift_jisx0213",
    "utf_32", "utf_32_be", "utf_32_le", "utf_16_be", "utf_16_le",
    "utf_7", "utf_8_sig",
]


def find_codec(blob: bytes) -> str:
    """
    Detect the character encoding of a byte string.

    Uses chardet for initial detection, then tries a list of common
    codecs if confidence is low.

    Args:
        blob: Byte string to detect encoding for

    Returns:
        Detected encoding name (defaults to utf-8 if detection fails)
    """
    if not blob:
        return "utf-8"

    # Try chardet first
    sample = blob[:1024] if len(blob) > 1024 else blob
    detected = chardet.detect(sample)

    if detected and detected.get("confidence", 0) > 0.5:
        encoding = detected.get("encoding", "utf-8")
        if encoding and encoding.lower() == "ascii":
            return "utf-8"
        if encoding:
            return encoding.lower()

    # Try each codec
    for codec in ALL_CODECS:
        try:
            sample.decode(codec)
            return codec
        except (UnicodeDecodeError, LookupError):
            pass

        # Also try full blob if sample failed
        try:
            blob.decode(codec)
            return codec
        except (UnicodeDecodeError, LookupError):
            pass

    return "utf-8"


def is_chinese(text: str) -> bool:
    """
    Check if text is predominantly Chinese.

    Args:
        text: Text to check

    Returns:
        True if more than 20% of characters are CJK
    """
    if not text:
        return False

    # Count CJK characters (Chinese, Japanese Kanji, Korean Hanja)
    cjk_pattern = re.compile(r"[\u4e00-\u9fff]")
    cjk_count = len(cjk_pattern.findall(text))
    total_chars = len(text.replace(" ", "").replace("\n", ""))

    if total_chars == 0:
        return False

    return cjk_count / total_chars > 0.2


def is_english(texts: str | list[str]) -> bool:
    """
    Check if text is predominantly English.

    Args:
        texts: Text or list of texts to check

    Returns:
        True if more than 80% of characters are ASCII/Latin
    """
    if isinstance(texts, list):
        text = " ".join(texts)
    else:
        text = texts

    if not text:
        return False

    # English pattern: ASCII letters, numbers, punctuation
    english_pattern = re.compile(r"[a-zA-Z0-9\s\.,;:!?\-\'\"()\[\]{}]")
    english_count = len(english_pattern.findall(text))
    total_chars = len(text)

    if total_chars == 0:
        return False

    return english_count / total_chars > 0.8


__all__ = [
    "rag_tokenizer",
    "find_codec",
    "is_chinese",
    "is_english",
]
