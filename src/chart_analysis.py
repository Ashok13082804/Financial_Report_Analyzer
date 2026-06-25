"""
chart_analysis.py
Very small placeholder for chart recognition/analysis.
For real projects integrate:
 - image segmentation to find charts
 - axis parsing, tick extraction
 - numeric extraction (OCR on charts' labels)
 - trend detection and percent-change calculation
This module provides a simple heuristic: if filename contains 'chart' or 'bar' it returns a sample analysis.
"""
from pathlib import Path

def analyze_charts(image_paths):
    analyses = {}
    for p in image_paths:
        name = Path(p).name.lower()
        if any(k in name for k in ("chart", "bar", "plot")):
            analyses[p] = {
                "detected_chart_type": "bar_chart",
                "trend": "increasing",
                "notes": "Sample detection based on filename heuristic. Replace with actual image analysis."
            }
        else:
            analyses[p] = {
                "detected_chart_type": None,
                "trend": None,
                "notes": "No chart detected by filename heuristic."
            }
    return analyses
