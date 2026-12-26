"""Runs inside .venv-docling only: finds table cells with Docling and writes them as JSON.

    .venv-docling\\Scripts\\python.exe scripts\\docling_worker.py <pdf> <out dir> <page> [<page> ...]

One file per page: [{"bbox": [x0, y0, x1, y1], "header_rows": n, "cells": [[...]]}], top-left origin. OCR stays off, so
every character comes from the PDF text layer. Pages printed sideways must already be turned upright in <pdf>.
"""

import json
import os
import sys
import time
from pathlib import Path


def main(pdf: str, out: str, *pages: str) -> None:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
    from docling.document_converter import DocumentConverter, PdfFormatOption

    options = PdfPipelineOptions(do_ocr=False, do_table_structure=True)
    options.table_structure_options.mode = TableFormerMode.ACCURATE
    options.table_structure_options.do_cell_matching = True
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    for page in map(int, pages):
        started = time.monotonic()
        document = converter.convert(pdf, page_range=(page, page)).document
        height = document.pages[page].size.height
        tables = []
        for table in document.tables:
            box = table.prov[0].bbox.to_top_left_origin(height)
            grid = table.data.grid
            seen, cells = set(), []
            for row in grid:
                texts = []
                for cell in row:
                    place = (cell.start_row_offset_idx, cell.start_col_offset_idx)
                    texts.append("" if place in seen else cell.text)  # a spanning cell counts once
                    seen.add(place)
                cells.append(texts)
            header = 0
            while header < len(grid) and any(cell.column_header for cell in grid[header]):
                header += 1
            tables.append({"bbox": [box.l, box.t, box.r, box.b], "header_rows": header, "cells": cells})
        target = Path(out) / f"{page:04d}.json"
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(tables, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, target)
        print(f"page {page}: {len(tables)} tables, {time.monotonic() - started:.1f} s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
