"""Translator module using OpenAI-compatible API."""

import re
import time
from dataclasses import dataclass

from openai import OpenAI


@dataclass
class TranslatorConfig:
    """Configuration for the translator."""

    api_key: str
    base_url: str | None = None
    model: str = "gpt-4o-mini"
    source_lang: str = "auto"
    target_lang: str = "zh"
    batch_size: int = 20
    max_retries: int = 3
    retry_delay: float = 1.0


class Translator:
    """Translate text using OpenAI-compatible API."""

    def __init__(self, config: TranslatorConfig):
        self.config = config
        self.client = OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
        )

    # Placeholder for newlines within cell content
    NEWLINE_PLACEHOLDER = "{{NEWLINE}}"

    def translate_batch(self, texts: list[str]) -> list[str]:
        """Translate a batch of texts.

        Args:
            texts: List of texts to translate.

        Returns:
            List of translated texts in the same order.
        """
        if not texts:
            return []

        # Replace newlines within texts with placeholder to avoid confusion with line separators
        escaped_texts = [text.replace("\n", self.NEWLINE_PLACEHOLDER) for text in texts]

        # Build the prompt with numbered texts
        numbered_texts = "\n".join(f"{i+1}. {text}" for i, text in enumerate(escaped_texts))

        if self.config.source_lang == "auto":
            source_instruction = "自动检测源语言"
        else:
            source_instruction = f"源语言: {self.config.source_lang}"

        prompt = f"""请将以下文本翻译成{self.config.target_lang}。{source_instruction}。

要求：
1. 保持原有格式和编号
2. 每行对应翻译，不要合并或拆分行
3. 只输出翻译结果，不要添加任何解释
4. 保持数字、标点符号的原有格式
5. 保留文本中的 {{{{NEWLINE}}}} 标记不变，这是换行符占位符

待翻译文本：
{numbered_texts}

请按照相同的编号格式输出翻译结果："""

        for attempt in range(self.config.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "你是一个专业的翻译助手，擅长保持原文格式进行精确翻译。",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.3,
                )

                result = response.choices[0].message.content or ""
                translations = self._parse_batch_response(result, len(texts))
                # Restore newlines from placeholder
                return [t.replace(self.NEWLINE_PLACEHOLDER, "\n") for t in translations]

            except Exception as e:
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay * (attempt + 1))
                else:
                    raise RuntimeError(f"Translation failed after {self.config.max_retries} attempts: {e}") from e

        return texts  # Fallback to original texts

    def _parse_batch_response(self, response: str, expected_count: int) -> list[str]:
        """Parse the batch translation response.

        Args:
            response: The raw response from the API.
            expected_count: Expected number of translations.

        Returns:
            List of translated texts.
        """
        lines = response.strip().split("\n")
        translations = []

        # Pattern to match numbered lines like "1. text" or "1、text" or "1) text"
        pattern = re.compile(r"^\d+[.、)]\s*(.*)$")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            match = pattern.match(line)
            if match:
                translations.append(match.group(1))
            elif translations:
                # If we already have some translations and this line doesn't match,
                # it might be a continuation of the previous translation
                translations[-1] += " " + line

        # Ensure we have the expected number of translations
        while len(translations) < expected_count:
            translations.append("")

        return translations[:expected_count]

    def translate_single(self, text: str) -> str:
        """Translate a single text.

        Args:
            text: Text to translate.

        Returns:
            Translated text.
        """
        result = self.translate_batch([text])
        return result[0] if result else text
