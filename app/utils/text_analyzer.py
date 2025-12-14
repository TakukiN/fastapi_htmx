"""
Text Analysis Utilities.

テキスト解析のためのユーティリティを提供する。
形態素解析、類似度計算、キーワード抽出などの機能を含む。
"""

import logging
import re
from typing import List, Optional, Set

logger = logging.getLogger(__name__)


class TextAnalyzer:
    """
    Text analyzer for Japanese and English text processing.

    Provides functionality for tokenization, keyword extraction,
    and text similarity calculations.

    Note:
        For full Japanese morphological analysis, consider using
        MeCab, Janome, or SudachiPy. This implementation provides
        a basic fallback that works without external dependencies.

    Example:
        ```python
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("これはサンプルテキストです")
        print(keywords)
        ```
    """

    # Common Japanese stop words
    JAPANESE_STOP_WORDS: Set[str] = {
        "の", "に", "は", "を", "た", "が", "で", "て", "と", "し", "れ", "さ",
        "ある", "いる", "も", "する", "から", "な", "こと", "として", "い", "や",
        "など", "なっ", "ない", "この", "ため", "その", "あっ", "よう", "また",
        "もの", "という", "あり", "まで", "られ", "なる", "へ", "か", "だ", "これ",
        "それ", "による", "なり", "ん", "です", "ます", "ました", "でした",
    }

    # Common English stop words
    ENGLISH_STOP_WORDS: Set[str] = {
        "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "were", "been",
        "be", "have", "has", "had", "do", "does", "did", "will", "would",
        "could", "should", "may", "might", "must", "shall", "can", "need",
        "dare", "ought", "used", "it", "its", "this", "that", "these", "those",
        "i", "you", "he", "she", "we", "they", "what", "which", "who", "whom",
        "whose", "where", "when", "why", "how", "all", "each", "every", "both",
        "few", "more", "most", "other", "some", "such", "no", "nor", "not",
        "only", "own", "same", "so", "than", "too", "very", "just", "also",
    }

    # Minimum word length for keywords
    MIN_KEYWORD_LENGTH = 2

    def __init__(self, use_mecab: bool = False) -> None:
        """
        Initialize text analyzer.

        Args:
            use_mecab: Whether to use MeCab for Japanese analysis.
                      Falls back to basic analysis if MeCab is unavailable.
        """
        self._mecab = None
        self._use_mecab = use_mecab

        if use_mecab:
            try:
                import MeCab
                self._mecab = MeCab.Tagger("-Owakati")
                logger.info("MeCab initialized successfully")
            except ImportError:
                logger.warning("MeCab not available, falling back to basic analysis")
                self._use_mecab = False

    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words.

        Args:
            text: Input text to tokenize.

        Returns:
            List[str]: List of tokens.
        """
        if not text:
            return []

        text = self._normalize_text(text)

        if self._use_mecab and self._mecab is not None:
            return self._tokenize_with_mecab(text)

        return self._tokenize_basic(text)

    def _tokenize_with_mecab(self, text: str) -> List[str]:
        """Tokenize Japanese text using MeCab."""
        if self._mecab is None:
            return self._tokenize_basic(text)

        result = self._mecab.parse(text)
        if result:
            return result.strip().split()
        return []

    def _tokenize_basic(self, text: str) -> List[str]:
        """
        Basic tokenization without external dependencies.

        Splits on whitespace and common punctuation.
        """
        # Split on whitespace and punctuation
        tokens = re.split(r'[\s\.,;:!?\(\)\[\]\{\}"\'\-/\\]+', text)
        return [t for t in tokens if t]

    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for processing.

        - Convert to lowercase
        - Normalize unicode
        - Remove extra whitespace
        """
        import unicodedata

        # Normalize unicode (NFKC normalizes full-width to half-width)
        text = unicodedata.normalize("NFKC", text)
        # Convert to lowercase for English
        text = text.lower()
        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text

    def extract_keywords(
        self,
        text: str,
        min_length: Optional[int] = None,
        remove_stop_words: bool = True,
        max_keywords: Optional[int] = None,
    ) -> List[str]:
        """
        Extract keywords from text.

        Args:
            text: Input text.
            min_length: Minimum keyword length. Defaults to MIN_KEYWORD_LENGTH.
            remove_stop_words: Whether to remove stop words. Defaults to True.
            max_keywords: Maximum number of keywords to return. Defaults to None (all).

        Returns:
            List[str]: List of extracted keywords.
        """
        if not text:
            return []

        min_len = min_length or self.MIN_KEYWORD_LENGTH
        tokens = self.tokenize(text)

        keywords = []
        for token in tokens:
            # Skip short tokens
            if len(token) < min_len:
                continue

            # Skip stop words
            if remove_stop_words and self._is_stop_word(token):
                continue

            # Skip pure numbers
            if token.isdigit():
                continue

            keywords.append(token)

        # Remove duplicates while preserving order
        seen: Set[str] = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)

        if max_keywords is not None:
            return unique_keywords[:max_keywords]

        return unique_keywords

    def _is_stop_word(self, word: str) -> bool:
        """Check if word is a stop word."""
        word_lower = word.lower()
        return (
            word_lower in self.JAPANESE_STOP_WORDS
            or word_lower in self.ENGLISH_STOP_WORDS
        )

    def calculate_jaccard_similarity(
        self,
        text_a: str,
        text_b: str,
    ) -> float:
        """
        Calculate Jaccard similarity between two texts.

        Jaccard coefficient = |A ∩ B| / |A ∪ B|

        Args:
            text_a: First text.
            text_b: Second text.

        Returns:
            float: Jaccard similarity score (0.0 to 1.0).
        """
        keywords_a = set(self.extract_keywords(text_a))
        keywords_b = set(self.extract_keywords(text_b))

        return self._jaccard_coefficient(keywords_a, keywords_b)

    def calculate_jaccard_similarity_from_sets(
        self,
        set_a: Set[str],
        set_b: Set[str],
    ) -> float:
        """
        Calculate Jaccard similarity between two sets.

        Args:
            set_a: First set of strings.
            set_b: Second set of strings.

        Returns:
            float: Jaccard similarity score (0.0 to 1.0).
        """
        return self._jaccard_coefficient(set_a, set_b)

    def _jaccard_coefficient(self, set_a: Set[str], set_b: Set[str]) -> float:
        """Calculate Jaccard coefficient for two sets."""
        if not set_a and not set_b:
            return 0.0

        intersection = len(set_a & set_b)
        union = len(set_a | set_b)

        return intersection / union if union > 0 else 0.0

    def calculate_levenshtein_distance(self, str_a: str, str_b: str) -> int:
        """
        Calculate Levenshtein (edit) distance between two strings.

        Args:
            str_a: First string.
            str_b: Second string.

        Returns:
            int: Edit distance (number of operations to transform str_a to str_b).
        """
        if not str_a:
            return len(str_b)
        if not str_b:
            return len(str_a)

        # Normalize strings
        str_a = self._normalize_text(str_a)
        str_b = self._normalize_text(str_b)

        # Create distance matrix
        len_a, len_b = len(str_a), len(str_b)

        # Use space-optimized version (only keep two rows)
        prev_row = list(range(len_b + 1))
        curr_row = [0] * (len_b + 1)

        for i in range(1, len_a + 1):
            curr_row[0] = i

            for j in range(1, len_b + 1):
                if str_a[i - 1] == str_b[j - 1]:
                    curr_row[j] = prev_row[j - 1]
                else:
                    curr_row[j] = 1 + min(
                        prev_row[j],      # deletion
                        curr_row[j - 1],  # insertion
                        prev_row[j - 1],  # substitution
                    )

            prev_row, curr_row = curr_row, prev_row

        return prev_row[len_b]

    def calculate_levenshtein_similarity(self, str_a: str, str_b: str) -> float:
        """
        Calculate similarity based on Levenshtein distance.

        Similarity = 1 - (distance / max_length)

        Args:
            str_a: First string.
            str_b: Second string.

        Returns:
            float: Similarity score (0.0 to 1.0).
        """
        if not str_a and not str_b:
            return 1.0
        if not str_a or not str_b:
            return 0.0

        distance = self.calculate_levenshtein_distance(str_a, str_b)
        max_length = max(len(str_a), len(str_b))

        return 1.0 - (distance / max_length) if max_length > 0 else 0.0

    def extract_nouns(self, text: str) -> List[str]:
        """
        Extract nouns from text.

        Note: This is a simplified implementation. For accurate noun extraction,
        use MeCab or another morphological analyzer.

        Args:
            text: Input text.

        Returns:
            List[str]: List of extracted nouns.
        """
        # For basic implementation, just extract keywords
        # MeCab integration would provide actual POS tagging
        return self.extract_keywords(text, min_length=2)


# Global text analyzer instance
_analyzer: Optional[TextAnalyzer] = None


def get_text_analyzer(use_mecab: bool = False) -> TextAnalyzer:
    """
    Get or create global text analyzer instance.

    Args:
        use_mecab: Whether to use MeCab for Japanese analysis.

    Returns:
        TextAnalyzer: Text analyzer instance.
    """
    global _analyzer

    if _analyzer is None:
        _analyzer = TextAnalyzer(use_mecab=use_mecab)

    return _analyzer


def extract_keywords(
    text: str,
    min_length: int = 2,
    remove_stop_words: bool = True,
) -> List[str]:
    """
    Convenience function to extract keywords from text.

    Args:
        text: Input text.
        min_length: Minimum keyword length.
        remove_stop_words: Whether to remove stop words.

    Returns:
        List[str]: List of extracted keywords.
    """
    analyzer = get_text_analyzer()
    return analyzer.extract_keywords(
        text,
        min_length=min_length,
        remove_stop_words=remove_stop_words,
    )


def calculate_text_similarity(text_a: str, text_b: str) -> float:
    """
    Calculate similarity between two texts using Jaccard coefficient.

    Args:
        text_a: First text.
        text_b: Second text.

    Returns:
        float: Similarity score (0.0 to 1.0).
    """
    analyzer = get_text_analyzer()
    return analyzer.calculate_jaccard_similarity(text_a, text_b)


def calculate_title_similarity(title_a: str, title_b: str) -> float:
    """
    Calculate similarity between two titles using Levenshtein distance.

    Args:
        title_a: First title.
        title_b: Second title.

    Returns:
        float: Similarity score (0.0 to 1.0).
    """
    analyzer = get_text_analyzer()
    return analyzer.calculate_levenshtein_similarity(title_a, title_b)
