"""Base handler for Excel files."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .translator import Translator


@dataclass
class CellInfo:
    """Information about a cell to be translated."""

    sheet_name: str
    row: int
    col: int
    value: str


class BaseExcelHandler(ABC):
    """Abstract base class for Excel handlers."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {self.file_path}")

    @abstractmethod
    def get_translatable_cells(self, sheet_names: list[str] | None = None) -> list[CellInfo]:
        """Get all cells that should be translated.

        Args:
            sheet_names: Optional list of sheet names to process. If None, process all sheets.

        Returns:
            List of CellInfo objects for cells that need translation.
        """
        pass

    @abstractmethod
    def update_cells(self, translations: dict[tuple[str, int, int], str]) -> None:
        """Update cells with translated values.

        Args:
            translations: Dictionary mapping (sheet_name, row, col) to translated text.
        """
        pass

    @abstractmethod
    def save(self, output_path: str | Path) -> None:
        """Save the workbook to a file.

        Args:
            output_path: Path to save the file.
        """
        pass

    @abstractmethod
    def get_sheet_names(self) -> list[str]:
        """Get all sheet names in the workbook.

        Returns:
            List of sheet names.
        """
        pass

    def translate(
        self,
        translator: "Translator",
        output_path: str | Path,
        sheet_names: list[str] | None = None,
        progress_callback: Callable[[int, int], None] | None = None,
    ) -> int:
        """Translate the workbook and save to output path.

        Args:
            translator: Translator instance to use.
            output_path: Path to save the translated file.
            sheet_names: Optional list of sheet names to process.
            progress_callback: Optional callback for progress updates (current, total).

        Returns:
            Number of cells translated.
        """
        cells = self.get_translatable_cells(sheet_names)
        total_cells = len(cells)

        if total_cells == 0:
            self.save(output_path)
            return 0

        translations: dict[tuple[str, int, int], str] = {}
        batch_size = translator.config.batch_size

        for i in range(0, total_cells, batch_size):
            batch = cells[i : i + batch_size]
            texts = [cell.value for cell in batch]

            translated = translator.translate_batch(texts)

            for cell, trans in zip(batch, translated):
                translations[(cell.sheet_name, cell.row, cell.col)] = trans

            if progress_callback:
                progress_callback(min(i + batch_size, total_cells), total_cells)

        self.update_cells(translations)
        self.save(output_path)

        return total_cells


def get_handler(file_path: str | Path) -> BaseExcelHandler:
    """Factory function to get the appropriate handler for a file.

    Args:
        file_path: Path to the Excel file.

    Returns:
        An appropriate handler instance.

    Raises:
        ValueError: If the file format is not supported.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".xlsx":
        from .xlsx_handler import XlsxHandler

        return XlsxHandler(file_path)
    elif suffix == ".xls":
        from .xls_handler import XlsHandler

        return XlsHandler(file_path)
    else:
        raise ValueError(f"Unsupported file format: {suffix}. Supported formats: .xlsx, .xls")
