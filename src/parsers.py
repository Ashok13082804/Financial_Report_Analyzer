"""
src/parsers.py
Parsers for extracting text and tables from PDF, Excel, Word, and CSV financial statements.
"""

import csv
import io
from pathlib import Path
import pandas as pd

# Optional imports handled gracefully
try:
    import pypdf
except ImportError:
    pypdf = None

try:
    import docx
except ImportError:
    docx = None

def parse_pdf(file_path):
    """
    Extracts text from a PDF file using pypdf.
    """
    if pypdf is None:
        return {"text": "PDF parsing library not installed.", "pages": []}
    
    pages_text = []
    full_text = []
    try:
        reader = pypdf.PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            t = page.extract_text() or ""
            pages_text.append({"page_number": i + 1, "text": t})
            full_text.append(t)
    except Exception as e:
        return {"error": f"Failed to parse PDF: {str(e)}", "text": "", "pages": []}
        
    return {
        "text": "\n".join(full_text),
        "pages": pages_text
    }

def parse_excel(file_path):
    """
    Reads an Excel spreadsheet, returning data sheets as tables.
    """
    sheets_data = {}
    try:
        xl = pd.ExcelFile(file_path)
        for sheet_name in xl.sheet_names:
            df = xl.parse(sheet_name)
            # Replace NaN with None for JSON compliance
            df = df.where(pd.notnull(df), None)
            sheets_data[sheet_name] = {
                "headers": list(df.columns),
                "rows": df.values.tolist()
            }
    except Exception as e:
        return {"error": f"Failed to parse Excel: {str(e)}"}
        
    return sheets_data

def parse_docx(file_path):
    """
    Extracts paragraphs and tables from a Word (.docx) document.
    """
    if docx is None:
        return {"text": "Word parsing library not installed.", "paragraphs": [], "tables": []}
        
    paragraphs = []
    tables_data = []
    try:
        doc = docx.Document(file_path)
        for p in doc.paragraphs:
            if p.text.strip():
                paragraphs.append(p.text)
                
        # Parse tables
        for table in doc.tables:
            table_rows = []
            for row in table.rows:
                row_cells = [cell.text.strip() for cell in row.cells]
                if any(row_cells):
                    table_rows.append(row_cells)
            if table_rows:
                tables_data.append(table_rows)
    except Exception as e:
        return {"error": f"Failed to parse Word document: {str(e)}", "text": ""}
        
    return {
        "text": "\n".join(paragraphs),
        "paragraphs": paragraphs,
        "tables": tables_data
    }

def parse_csv(file_path):
    """
    Reads a CSV file and converts it to a standard table schema.
    """
    try:
        df = pd.read_csv(file_path)
        df = df.where(pd.notnull(df), None)
        return {
            "Default": {
                "headers": list(df.columns),
                "rows": df.values.tolist()
            }
        }
    except Exception as e:
        return {"error": f"Failed to parse CSV: {str(e)}"}

def extract_content(file_path):
    """
    High-level entrypoint that detects extension and routes to appropriate parser.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()
    
    if suffix == ".pdf":
        res = parse_pdf(file_path)
        return {
            "type": "pdf",
            "text": res.get("text", ""),
            "structured_data": {},
            "pages": res.get("pages", [])
        }
    elif suffix in (".xls", ".xlsx"):
        res = parse_excel(file_path)
        # Construct plain text version of excel sheet tables for RAG search
        text_lines = []
        for sheet, data in res.items():
            if "error" in data:
                continue
            text_lines.append(f"Sheet: {sheet}")
            headers = ", ".join([str(h) for h in data["headers"]])
            text_lines.append(f"Columns: {headers}")
            for row in data["rows"][:50]: # limit text dump
                text_lines.append(", ".join([str(v) if v is not None else "" for v in row]))
        return {
            "type": "excel",
            "text": "\n".join(text_lines),
            "structured_data": res,
            "pages": []
        }
    elif suffix == ".docx":
        res = parse_docx(file_path)
        # Append tables to text block for search
        text_parts = [res.get("text", "")]
        for tbl in res.get("tables", []):
            for row in tbl:
                text_parts.append(" | ".join(row))
        return {
            "type": "docx",
            "text": "\n".join(text_parts),
            "structured_data": {"tables": res.get("tables", [])},
            "pages": []
        }
    elif suffix == ".csv":
        res = parse_csv(file_path)
        # Plain text
        text_lines = []
        for sheet, data in res.items():
            if "error" in data:
                continue
            headers = ", ".join([str(h) for h in data["headers"]])
            text_lines.append(f"Columns: {headers}")
            for row in data["rows"][:100]:
                text_lines.append(", ".join([str(v) if v is not None else "" for v in row]))
        return {
            "type": "csv",
            "text": "\n".join(text_lines),
            "structured_data": res,
            "pages": []
        }
    else:
        raise ValueError(f"Unsupported file format: {suffix}")
