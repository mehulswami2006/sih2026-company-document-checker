with open("backend/main.py", "r") as f:
    content = f.read()

import_statement = """
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from fastapi.responses import StreamingResponse
import io
"""

if "from reportlab.platypus import" not in content:
    content = content.replace("from fastapi import Depends, FastAPI,", import_statement + "\\nfrom fastapi import Depends, FastAPI,")

with open("backend/main.py", "w") as f:
    f.write(content)

print("Imports added")
