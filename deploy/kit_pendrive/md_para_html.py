"""Converte documentos Markdown em HTML autocontido (abre com dois cliques).

Uso: python md_para_html.py <saida.html> <entrada.md> [titulo]
"""
import sys
from pathlib import Path

import markdown

CSS = """body{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;line-height:1.5;color:#1c1c1c}
h1{border-bottom:3px solid #2e7d32;padding-bottom:6px}h2{color:#2e7d32;margin-top:28px}h3{margin-top:20px}
code,pre{background:#f2f2f2;border-radius:4px}code{padding:1px 5px}pre{padding:10px;overflow-x:auto}
table{border-collapse:collapse;margin:10px 0}th,td{border:1px solid #ccc;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#e8f5e9}blockquote{border-left:4px solid #f9a825;background:#fffde7;margin:12px 0;padding:6px 14px}
@media print{body{max-width:none}}"""


def main():
    saida, entrada = Path(sys.argv[1]), Path(sys.argv[2])
    titulo = sys.argv[3] if len(sys.argv) > 3 else entrada.stem
    corpo = markdown.markdown(entrada.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
    saida.write_text(f'<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>{titulo}</title>'
                     f"<style>{CSS}</style><body>{corpo}</body></html>", encoding="utf-8")


if __name__ == "__main__":
    main()
