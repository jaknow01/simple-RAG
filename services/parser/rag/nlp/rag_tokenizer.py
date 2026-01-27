"""
RAG Tokenizer adapter for deepdoc compatibility.

Provides a simplified tokenizer that mirrors RAGFlow's rag_tokenizer interface.
"""

import re
import unicodedata


class RagTokenizer:
    """
    Simple tokenizer for RAG text processing.

    Provides tokenization compatible with RAGFlow's RagTokenizer interface.
    """

    def __init__(self):
        # Patterns for tokenization
        self._word_pattern = re.compile(r"\b\w+\b", re.UNICODE)
        self._cjk_pattern = re.compile(r"[\u4e00-\u9fff]")
        self._punct_pattern = re.compile(r"[^\w\s]", re.UNICODE)

    def tokenize(self, text: str) -> str:
        """
        Tokenize text into space-separated tokens.

        Handles both English words and CJK characters.

        Args:
            text: Text to tokenize

        Returns:
            Space-separated tokens
        """
        if not text:
            return ""

        # Normalize unicode
        text = unicodedata.normalize("NFKC", text)

        tokens = []
        i = 0
        current_word = []

        while i < len(text):
            char = text[i]

            # Check if CJK character
            if self._cjk_pattern.match(char):
                # Flush current word
                if current_word:
                    tokens.append("".join(current_word))
                    current_word = []
                # Add CJK char as its own token
                tokens.append(char)
            elif char.isalnum():
                current_word.append(char.lower())
            elif char.isspace():
                if current_word:
                    tokens.append("".join(current_word))
                    current_word = []
            else:
                # Punctuation - flush current word
                if current_word:
                    tokens.append("".join(current_word))
                    current_word = []

            i += 1

        # Flush remaining word
        if current_word:
            tokens.append("".join(current_word))

        return " ".join(tokens)

    def fine_grained_tokenize(self, tokens: str) -> str:
        """
        Perform fine-grained tokenization on already tokenized text.

        Splits compound words and handles special cases.

        Args:
            tokens: Space-separated tokens from tokenize()

        Returns:
            More finely tokenized space-separated string
        """
        if not tokens:
            return ""

        result = []
        for token in tokens.split():
            # Split on common delimiters within words
            parts = re.split(r"[-_./]", token)
            result.extend(p for p in parts if p)

        return " ".join(result)

    def tag(self, text: str) -> list[tuple[str, str]]:
        """
        Basic POS tagging (simplified).

        Args:
            text: Text to tag

        Returns:
            List of (word, tag) tuples
        """
        tokens = self.tokenize(text).split()
        # Simple heuristic tagging
        tagged = []
        for token in tokens:
            if token.isdigit():
                tagged.append((token, "NUM"))
            elif self._cjk_pattern.match(token):
                tagged.append((token, "CJK"))
            else:
                tagged.append((token, "WORD"))
        return tagged

    def freq(self, text: str) -> dict[str, int]:
        """
        Get word frequency counts.

        Args:
            text: Text to count

        Returns:
            Dictionary of word -> count
        """
        tokens = self.tokenize(text).split()
        freq_dict: dict[str, int] = {}
        for token in tokens:
            freq_dict[token] = freq_dict.get(token, 0) + 1
        return freq_dict

    def tradi2simp(self, text: str) -> str:
        """
        Convert traditional Chinese to simplified (no-op in this implementation).

        Args:
            text: Text with traditional Chinese

        Returns:
            Same text (conversion not implemented)
        """
        # Full conversion would require a mapping table
        # For now, return as-is
        return text

    def strQ2B(self, text: str) -> str:
        """
        Convert full-width characters to half-width.

        Args:
            text: Text with full-width characters

        Returns:
            Text with half-width characters
        """
        result = []
        for char in text:
            code = ord(char)
            # Full-width space
            if code == 0x3000:
                result.append(" ")
            # Full-width ASCII variants (0xFF01-0xFF5E -> 0x21-0x7E)
            elif 0xFF01 <= code <= 0xFF5E:
                result.append(chr(code - 0xFEE0))
            else:
                result.append(char)
        return "".join(result)
