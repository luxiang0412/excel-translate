"""Handler for .xlsx files using openpyxl."""

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.cell.cell import Cell, MergedCell

from .base_handler import BaseExcelHandler, CellInfo


class XlsxHandler(BaseExcelHandler):
    """Handler for .xlsx files using openpyxl."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        # Load workbook with all formatting preserved
        self.workbook = load_workbook(
            self.file_path,
            data_only=False,  # Keep formulas
        )

    def get_sheet_names(self) -> list[str]:
        """Get all sheet names in the workbook."""
        return self.workbook.sheetnames

    def get_translatable_cells(self, sheet_names: list[str] | None = None) -> list[CellInfo]:
        """Get all cells that should be translated."""
        cells = []
        sheets_to_process = sheet_names or self.workbook.sheetnames

        for sheet_name in sheets_to_process:
            if sheet_name not in self.workbook.sheetnames:
                continue

            sheet = self.workbook[sheet_name]

            for row_idx, row in enumerate(sheet.iter_rows(), start=1):
                for col_idx, cell in enumerate(row, start=1):
                    if self._should_translate(cell):
                        cells.append(
                            CellInfo(
                                sheet_name=sheet_name,
                                row=row_idx,
                                col=col_idx,
                                value=str(cell.value),
                            )
                        )

        return cells

    def _should_translate(self, cell: Cell | MergedCell) -> bool:
        """Check if a cell should be translated.

        Args:
            cell: The cell to check.

        Returns:
            True if the cell should be translated.
        """
        # Skip merged cells (they are placeholders for the merged area)
        if isinstance(cell, MergedCell):
            return False

        value = cell.value

        # Skip empty cells
        if value is None:
            return False

        # Skip non-string values
        if not isinstance(value, str):
            return False

        # Skip empty strings
        value = value.strip()
        if not value:
            return False

        # Skip formulas
        if value.startswith("="):
            return False

        # Skip pure numbers (including negative and decimal)
        try:
            float(value.replace(",", ""))
            return False
        except ValueError:
            pass

        return True

    def update_cells(self, translations: dict[tuple[str, int, int], str]) -> None:
        """Update cells with translated values."""
        for (sheet_name, row, col), value in translations.items():
            sheet = self.workbook[sheet_name]
            cell = sheet.cell(row=row, column=col)
            # Only update the value; all other properties (font, fill, border, etc.) are preserved
            cell.value = value

    def save(self, output_path: str | Path) -> None:
        """Save the workbook to a file."""
        self.workbook.save(output_path)
