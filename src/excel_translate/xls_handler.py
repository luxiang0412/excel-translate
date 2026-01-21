"""Handler for .xls files using xlrd/xlwt/xlutils."""

from pathlib import Path

import xlrd
from xlutils.copy import copy as xlutils_copy

from .base_handler import BaseExcelHandler, CellInfo


class XlsHandler(BaseExcelHandler):
    """Handler for .xls files using xlrd/xlwt/xlutils."""

    def __init__(self, file_path: str | Path):
        super().__init__(file_path)
        # Load workbook with formatting info preserved
        self.read_workbook = xlrd.open_workbook(
            self.file_path,
            formatting_info=True,
        )
        # Create a writable copy that preserves formatting
        self.write_workbook = xlutils_copy(self.read_workbook)

    def get_sheet_names(self) -> list[str]:
        """Get all sheet names in the workbook."""
        return self.read_workbook.sheet_names()

    def get_translatable_cells(self, sheet_names: list[str] | None = None) -> list[CellInfo]:
        """Get all cells that should be translated."""
        cells = []
        all_sheet_names = self.read_workbook.sheet_names()
        sheets_to_process = sheet_names or all_sheet_names

        for sheet_name in sheets_to_process:
            if sheet_name not in all_sheet_names:
                continue

            sheet = self.read_workbook.sheet_by_name(sheet_name)
            merged_cells = self._get_merged_cells(sheet)

            for row_idx in range(sheet.nrows):
                for col_idx in range(sheet.ncols):
                    if self._should_translate(sheet, row_idx, col_idx, merged_cells):
                        value = sheet.cell_value(row_idx, col_idx)
                        cells.append(
                            CellInfo(
                                sheet_name=sheet_name,
                                row=row_idx,
                                col=col_idx,
                                value=str(value),
                            )
                        )

        return cells

    def _get_merged_cells(self, sheet: xlrd.sheet.Sheet) -> set[tuple[int, int]]:
        """Get all cells that are part of a merged area but not the top-left cell.

        Args:
            sheet: The sheet to check.

        Returns:
            Set of (row, col) tuples that should be skipped.
        """
        merged = set()
        for rlo, rhi, clo, chi in sheet.merged_cells:
            for r in range(rlo, rhi):
                for c in range(clo, chi):
                    if r != rlo or c != clo:  # Skip the top-left cell
                        merged.add((r, c))
        return merged

    def _should_translate(
        self,
        sheet: xlrd.sheet.Sheet,
        row: int,
        col: int,
        merged_cells: set[tuple[int, int]],
    ) -> bool:
        """Check if a cell should be translated.

        Args:
            sheet: The sheet containing the cell.
            row: Row index (0-based).
            col: Column index (0-based).
            merged_cells: Set of cells to skip (part of merged area).

        Returns:
            True if the cell should be translated.
        """
        # Skip non-top-left cells of merged areas
        if (row, col) in merged_cells:
            return False

        cell_type = sheet.cell_type(row, col)
        value = sheet.cell_value(row, col)

        # Only translate text cells
        if cell_type != xlrd.XL_CELL_TEXT:
            return False

        # Skip empty strings
        if not isinstance(value, str) or not value.strip():
            return False

        # Skip formulas (xlrd doesn't preserve formulas, but check anyway)
        if value.startswith("="):
            return False

        # Skip pure numbers
        try:
            float(value.replace(",", ""))
            return False
        except ValueError:
            pass

        return True

    def update_cells(self, translations: dict[tuple[str, int, int], str]) -> None:
        """Update cells with translated values."""
        sheet_indices = {name: i for i, name in enumerate(self.read_workbook.sheet_names())}

        for (sheet_name, row, col), value in translations.items():
            sheet_idx = sheet_indices[sheet_name]
            write_sheet = self.write_workbook.get_sheet(sheet_idx)
            write_sheet.write(row, col, value)

    def save(self, output_path: str | Path) -> None:
        """Save the workbook to a file."""
        self.write_workbook.save(str(output_path))
