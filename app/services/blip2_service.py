"""
BLIP2 Service.

BLIP2を使用した画像キャプション生成とタグ抽出のサービスクラス。
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.config import settings
from app.exceptions import ServiceUnavailableError, ValidationError


@dataclass
class CaptionResult:
    """画像キャプション生成結果を保持するデータクラス。"""

    caption: str
    tags: list[str]
    confidence: Optional[float] = None


class BLIP2Service:
    """
    Service for BLIP2-based image captioning and tag extraction.

    Provides methods for generating image captions and extracting tags.
    """

    # Common stopwords to filter from tags
    STOPWORDS = {
        "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "must", "shall", "can", "need", "dare",
        "ought", "used", "to", "of", "in", "for", "on", "with", "at", "by",
        "from", "as", "into", "through", "during", "before", "after", "above",
        "below", "between", "under", "again", "further", "then", "once", "here",
        "there", "when", "where", "why", "how", "all", "each", "few", "more",
        "most", "other", "some", "such", "no", "nor", "not", "only", "own",
        "same", "so", "than", "too", "very", "just", "and", "but", "if", "or",
        "because", "until", "while", "this", "that", "these", "those", "it",
        "its", "which", "who", "whom", "what", "image", "picture", "photo",
        "showing", "shows", "displayed", "seen", "visible", "appears",
    }

    # Tag mapping for common objects (English to Japanese)
    TAG_MAPPING = {
        "person": "人物",
        "people": "人物",
        "man": "男性",
        "woman": "女性",
        "child": "子供",
        "building": "建物",
        "car": "車",
        "vehicle": "車両",
        "tree": "木",
        "sky": "空",
        "water": "水",
        "ocean": "海",
        "beach": "ビーチ",
        "mountain": "山",
        "forest": "森",
        "flower": "花",
        "animal": "動物",
        "dog": "犬",
        "cat": "猫",
        "bird": "鳥",
        "food": "食べ物",
        "table": "テーブル",
        "chair": "椅子",
        "computer": "コンピュータ",
        "phone": "電話",
        "book": "本",
        "city": "都市",
        "street": "通り",
        "road": "道路",
        "bridge": "橋",
        "house": "家",
        "room": "部屋",
        "window": "窓",
        "door": "ドア",
        "garden": "庭",
        "park": "公園",
        "sunset": "夕焼け",
        "sunrise": "日の出",
        "night": "夜",
        "day": "昼",
        "cloud": "雲",
        "rain": "雨",
        "snow": "雪",
        "factory": "工場",
        "machine": "機械",
        "equipment": "設備",
        "product": "製品",
        "meeting": "会議",
        "office": "オフィス",
        "presentation": "プレゼンテーション",
        "chart": "チャート",
        "graph": "グラフ",
        "document": "文書",
    }

    def __init__(self) -> None:
        """Initialize BLIP2Service."""
        self.enabled = settings.BLIP2_ENABLED
        self.model_name = settings.BLIP2_MODEL_NAME
        self.device = settings.BLIP2_DEVICE
        self.max_caption_length = settings.BLIP2_MAX_CAPTION_LENGTH
        self._model = None
        self._processor = None
        self._model_loaded = False

    def _check_enabled(self) -> None:
        """Check if BLIP2 is enabled."""
        if not self.enabled:
            raise ServiceUnavailableError(
                "BLIP2サービスは現在無効です。設定でBLIP2_ENABLED=Trueにしてください"
            )

    async def _load_model(self) -> None:
        """
        Lazy load the BLIP2 model.

        This method is called on first use to avoid loading the model at startup.
        """
        if self._model_loaded:
            return

        self._check_enabled()

        try:
            # Import transformers lazily to avoid import errors when not installed
            from transformers import Blip2ForConditionalGeneration, Blip2Processor
            import torch

            self._processor = Blip2Processor.from_pretrained(self.model_name)
            self._model = Blip2ForConditionalGeneration.from_pretrained(
                self.model_name,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            )

            if self.device == "cuda" and torch.cuda.is_available():
                self._model = self._model.to("cuda")
            else:
                self._model = self._model.to("cpu")

            self._model_loaded = True

        except ImportError:
            raise ServiceUnavailableError(
                "BLIP2モデルのロードに失敗しました。"
                "transformersとtorchをインストールしてください"
            )
        except Exception as e:
            raise ServiceUnavailableError(
                f"BLIP2モデルのロードに失敗しました: {str(e)}"
            )

    async def generate_caption(self, image_path: str) -> CaptionResult:
        """
        Generate caption for an image.

        Args:
            image_path: Path to the image file.

        Returns:
            CaptionResult with caption and extracted tags.

        Raises:
            ValidationError: If image file is invalid.
            ServiceUnavailableError: If BLIP2 is not available.
        """
        self._check_enabled()

        # Validate image path
        path = Path(image_path)
        if not path.exists():
            raise ValidationError(f"画像ファイルが見つかりません: {image_path}")

        if path.suffix.lower() not in settings.ALLOWED_IMAGE_EXTENSIONS:
            raise ValidationError(
                f"サポートされていない画像形式です: {path.suffix}"
            )

        await self._load_model()

        try:
            from PIL import Image
            import torch

            # Load and process image
            image = Image.open(image_path).convert("RGB")
            inputs = self._processor(image, return_tensors="pt")

            if self.device == "cuda" and torch.cuda.is_available():
                inputs = {k: v.to("cuda") for k, v in inputs.items()}

            # Generate caption
            with torch.no_grad():
                generated_ids = self._model.generate(
                    **inputs,
                    max_length=self.max_caption_length,
                    num_beams=5,
                    early_stopping=True,
                )

            caption = self._processor.batch_decode(
                generated_ids, skip_special_tokens=True
            )[0].strip()

            # Extract tags from caption
            tags = self._extract_tags_from_caption(caption)

            return CaptionResult(
                caption=caption,
                tags=tags,
            )

        except Exception as e:
            raise ValidationError(f"キャプション生成に失敗しました: {str(e)}")

    async def generate_caption_mock(self, image_path: str) -> CaptionResult:
        """
        Generate a mock caption for testing without the actual model.

        Args:
            image_path: Path to the image file.

        Returns:
            CaptionResult with mock caption and tags.
        """
        # Validate image path
        path = Path(image_path)
        if not path.exists():
            raise ValidationError(f"画像ファイルが見つかりません: {image_path}")

        # Generate mock caption based on filename
        filename = path.stem.lower()

        # Simple mock logic based on filename patterns
        if any(word in filename for word in ["factory", "plant", "工場"]):
            caption = "a factory building with industrial equipment"
            tags = ["工場", "設備", "建物"]
        elif any(word in filename for word in ["meeting", "会議"]):
            caption = "people having a meeting in an office room"
            tags = ["会議", "オフィス", "人物"]
        elif any(word in filename for word in ["product", "製品"]):
            caption = "a product on display"
            tags = ["製品", "展示"]
        elif any(word in filename for word in ["chart", "graph", "グラフ"]):
            caption = "a chart showing data and statistics"
            tags = ["チャート", "データ", "グラフ"]
        else:
            caption = "an image showing various objects"
            tags = ["画像"]

        return CaptionResult(
            caption=caption,
            tags=tags,
        )

    def _extract_tags_from_caption(self, caption: str) -> list[str]:
        """
        Extract meaningful tags from a caption.

        Args:
            caption: Generated caption text.

        Returns:
            List of extracted tags.
        """
        # Normalize caption
        caption_lower = caption.lower()

        # Remove punctuation and split into words
        words = re.findall(r'\b[a-z]+\b', caption_lower)

        # Filter stopwords and short words
        meaningful_words = [
            word for word in words
            if word not in self.STOPWORDS and len(word) > 2
        ]

        # Map to Japanese tags where possible
        tags = []
        seen = set()

        for word in meaningful_words:
            if word in self.TAG_MAPPING:
                tag = self.TAG_MAPPING[word]
            else:
                tag = word

            if tag not in seen:
                tags.append(tag)
                seen.add(tag)

        # Limit number of tags
        return tags[:10]

    async def batch_generate_captions(
        self,
        image_paths: list[str],
    ) -> list[CaptionResult]:
        """
        Generate captions for multiple images.

        Args:
            image_paths: List of image file paths.

        Returns:
            List of CaptionResults.
        """
        results = []
        batch_size = settings.BLIP2_BATCH_SIZE

        for i in range(0, len(image_paths), batch_size):
            batch = image_paths[i:i + batch_size]

            for image_path in batch:
                try:
                    if self.enabled:
                        result = await self.generate_caption(image_path)
                    else:
                        result = await self.generate_caption_mock(image_path)
                    results.append(result)
                except Exception as e:
                    # Add empty result for failed images
                    results.append(CaptionResult(
                        caption=f"Error: {str(e)}",
                        tags=[],
                    ))

        return results

    def suggest_tags_from_caption(
        self,
        caption: str,
        existing_tags: Optional[list[str]] = None,
    ) -> list[str]:
        """
        Suggest tags from a caption, excluding existing tags.

        Args:
            caption: Caption text.
            existing_tags: List of existing tags to exclude.

        Returns:
            List of suggested tags.
        """
        extracted = self._extract_tags_from_caption(caption)

        if existing_tags:
            existing_set = set(existing_tags)
            extracted = [tag for tag in extracted if tag not in existing_set]

        return extracted

    async def analyze_image(self, image_path: str) -> dict:
        """
        Analyze an image and return comprehensive results.

        Args:
            image_path: Path to the image file.

        Returns:
            Dictionary with caption, tags, and metadata.
        """
        if self.enabled:
            result = await self.generate_caption(image_path)
        else:
            result = await self.generate_caption_mock(image_path)

        return {
            "caption": result.caption,
            "tags": result.tags,
            "tag_count": len(result.tags),
            "model": self.model_name if self.enabled else "mock",
            "enabled": self.enabled,
        }
