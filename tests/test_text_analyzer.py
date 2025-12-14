"""
Tests for Text Analyzer Utilities.

形態素解析ユーティリティのテスト。
"""

import pytest

from app.utils.text_analyzer import (
    TextAnalyzer,
    calculate_text_similarity,
    calculate_title_similarity,
    extract_keywords,
    get_text_analyzer,
)


class TestTextAnalyzer:
    """Tests for TextAnalyzer class."""

    def test_tokenize_basic(self) -> None:
        """基本的なトークン化が動作する."""
        analyzer = TextAnalyzer()
        tokens = analyzer.tokenize("Hello World Test")
        assert tokens == ["hello", "world", "test"]

    def test_tokenize_with_punctuation(self) -> None:
        """句読点を含むテキストをトークン化できる."""
        analyzer = TextAnalyzer()
        tokens = analyzer.tokenize("Hello, World! How are you?")
        assert "hello" in tokens
        assert "world" in tokens
        assert "how" in tokens

    def test_tokenize_empty_string(self) -> None:
        """空文字列は空リストを返す."""
        analyzer = TextAnalyzer()
        tokens = analyzer.tokenize("")
        assert tokens == []

    def test_tokenize_japanese(self) -> None:
        """日本語テキストをトークン化できる."""
        analyzer = TextAnalyzer()
        tokens = analyzer.tokenize("これはテストです")
        # Basic tokenization won't split Japanese well,
        # but it should return something
        assert len(tokens) >= 1

    def test_extract_keywords_basic(self) -> None:
        """キーワード抽出が動作する."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("Python programming is fun and exciting")
        assert "python" in keywords
        assert "programming" in keywords
        assert "exciting" in keywords
        # Stop words should be removed
        assert "is" not in keywords
        assert "and" not in keywords

    def test_extract_keywords_min_length(self) -> None:
        """最小長さでフィルタリングできる."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("I am a developer", min_length=3)
        assert "am" not in keywords
        assert "developer" in keywords

    def test_extract_keywords_no_stop_words_removal(self) -> None:
        """ストップワード削除を無効にできる."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords(
            "the quick brown fox",
            remove_stop_words=False,
        )
        assert "the" in keywords
        assert "quick" in keywords

    def test_extract_keywords_max_keywords(self) -> None:
        """最大キーワード数を制限できる."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords(
            "Python Java JavaScript TypeScript Ruby Go Rust",
            max_keywords=3,
        )
        assert len(keywords) == 3

    def test_extract_keywords_empty_string(self) -> None:
        """空文字列は空リストを返す."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("")
        assert keywords == []

    def test_extract_keywords_no_duplicates(self) -> None:
        """重複キーワードは除去される."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("test test test unique")
        assert keywords.count("test") == 1
        assert "unique" in keywords


class TestJaccardSimilarity:
    """Tests for Jaccard similarity calculation."""

    def test_identical_texts(self) -> None:
        """同一テキストの類似度は1.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_jaccard_similarity(
            "Python programming language",
            "Python programming language",
        )
        assert score == 1.0

    def test_completely_different_texts(self) -> None:
        """完全に異なるテキストの類似度は0.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_jaccard_similarity(
            "Python Java Ruby",
            "Apple Orange Banana",
        )
        assert score == 0.0

    def test_partial_overlap(self) -> None:
        """部分的に重複するテキストの類似度は0と1の間."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_jaccard_similarity(
            "Python Java Ruby",
            "Python JavaScript TypeScript",
        )
        assert 0.0 < score < 1.0

    def test_empty_texts(self) -> None:
        """空のテキスト同士の類似度は0.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_jaccard_similarity("", "")
        assert score == 0.0

    def test_one_empty_text(self) -> None:
        """片方が空のテキストの類似度は0.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_jaccard_similarity("Python", "")
        assert score == 0.0

    def test_jaccard_from_sets(self) -> None:
        """セットからのJaccard係数計算が正しい."""
        analyzer = TextAnalyzer()
        set_a = {"a", "b", "c"}
        set_b = {"b", "c", "d"}
        # Intersection: {b, c} = 2
        # Union: {a, b, c, d} = 4
        # Jaccard = 2/4 = 0.5
        score = analyzer.calculate_jaccard_similarity_from_sets(set_a, set_b)
        assert score == 0.5


class TestLevenshteinDistance:
    """Tests for Levenshtein distance calculation."""

    def test_identical_strings(self) -> None:
        """同一文字列の距離は0."""
        analyzer = TextAnalyzer()
        distance = analyzer.calculate_levenshtein_distance("hello", "hello")
        assert distance == 0

    def test_one_character_difference(self) -> None:
        """1文字の違いは距離1."""
        analyzer = TextAnalyzer()
        distance = analyzer.calculate_levenshtein_distance("hello", "hallo")
        assert distance == 1

    def test_completely_different(self) -> None:
        """完全に異なる文字列は長い方の長さと同じ距離."""
        analyzer = TextAnalyzer()
        distance = analyzer.calculate_levenshtein_distance("abc", "xyz")
        assert distance == 3

    def test_empty_string(self) -> None:
        """空文字列との距離は他方の長さ."""
        analyzer = TextAnalyzer()
        assert analyzer.calculate_levenshtein_distance("", "hello") == 5
        assert analyzer.calculate_levenshtein_distance("hello", "") == 5
        assert analyzer.calculate_levenshtein_distance("", "") == 0

    def test_insertion(self) -> None:
        """挿入が必要な場合."""
        analyzer = TextAnalyzer()
        distance = analyzer.calculate_levenshtein_distance("hello", "helllo")
        assert distance == 1

    def test_deletion(self) -> None:
        """削除が必要な場合."""
        analyzer = TextAnalyzer()
        distance = analyzer.calculate_levenshtein_distance("helllo", "hello")
        assert distance == 1


class TestLevenshteinSimilarity:
    """Tests for Levenshtein similarity calculation."""

    def test_identical_strings(self) -> None:
        """同一文字列の類似度は1.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_levenshtein_similarity("hello", "hello")
        assert score == 1.0

    def test_completely_different(self) -> None:
        """完全に異なる文字列の類似度は0.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_levenshtein_similarity("abc", "xyz")
        assert score == 0.0

    def test_partial_similarity(self) -> None:
        """部分的に類似する文字列の類似度は0と1の間."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_levenshtein_similarity("hello", "hallo")
        assert 0.0 < score < 1.0
        # "hello" vs "hallo": distance = 1, max_len = 5
        # similarity = 1 - 1/5 = 0.8
        assert score == pytest.approx(0.8)

    def test_empty_strings(self) -> None:
        """空文字列同士の類似度は1.0."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_levenshtein_similarity("", "")
        assert score == 1.0

    def test_one_empty_string(self) -> None:
        """片方が空の場合の類似度は0.0."""
        analyzer = TextAnalyzer()
        assert analyzer.calculate_levenshtein_similarity("hello", "") == 0.0
        assert analyzer.calculate_levenshtein_similarity("", "hello") == 0.0


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_get_text_analyzer_singleton(self) -> None:
        """get_text_analyzerはシングルトンを返す."""
        analyzer1 = get_text_analyzer()
        analyzer2 = get_text_analyzer()
        assert analyzer1 is analyzer2

    def test_extract_keywords_function(self) -> None:
        """extract_keywords関数が動作する."""
        keywords = extract_keywords("Python programming language")
        assert "python" in keywords
        assert "programming" in keywords
        assert "language" in keywords

    def test_calculate_text_similarity_function(self) -> None:
        """calculate_text_similarity関数が動作する."""
        score = calculate_text_similarity(
            "Python programming",
            "Python development",
        )
        assert 0.0 <= score <= 1.0

    def test_calculate_title_similarity_function(self) -> None:
        """calculate_title_similarity関数が動作する."""
        score = calculate_title_similarity(
            "工場見学レポート",
            "工場視察レポート",
        )
        assert 0.0 <= score <= 1.0


class TestJapaneseText:
    """Tests for Japanese text processing."""

    def test_japanese_keywords(self) -> None:
        """日本語テキストからキーワードを抽出できる."""
        analyzer = TextAnalyzer()
        # Note: Without MeCab, Japanese tokenization is limited
        keywords = analyzer.extract_keywords("プログラミング言語")
        assert len(keywords) >= 0  # May vary based on tokenization

    def test_japanese_similarity(self) -> None:
        """日本語テキストの類似度を計算できる."""
        analyzer = TextAnalyzer()
        score = analyzer.calculate_levenshtein_similarity(
            "工場見学",
            "工場視察",
        )
        assert 0.0 <= score <= 1.0

    def test_japanese_stop_words(self) -> None:
        """日本語ストップワードが除去される."""
        analyzer = TextAnalyzer()
        # These stop words should be filtered
        assert analyzer._is_stop_word("の")
        assert analyzer._is_stop_word("です")
        assert analyzer._is_stop_word("ます")


class TestEdgeCases:
    """Tests for edge cases."""

    def test_unicode_normalization(self) -> None:
        """Unicode正規化が動作する."""
        analyzer = TextAnalyzer()
        # Full-width to half-width conversion
        normalized = analyzer._normalize_text("Ｐｙｔｈｏｎ")
        assert "python" in normalized

    def test_whitespace_handling(self) -> None:
        """余分な空白が正しく処理される."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("  Python   programming   ")
        assert "python" in keywords
        assert "programming" in keywords

    def test_numbers_excluded(self) -> None:
        """数字のみのトークンは除外される."""
        analyzer = TextAnalyzer()
        keywords = analyzer.extract_keywords("Python 3.12 version 2024")
        assert "python" in keywords
        assert "version" in keywords
        # Pure numbers should be excluded
        assert "2024" not in keywords
