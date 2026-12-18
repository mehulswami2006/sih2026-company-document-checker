import re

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

pdf_endpoint = """
@app.get("/api/clearpath/export/pdf")
def export_clearpath_pdf(
    applicant_id: Optional[int] = None,
    db: Session = Depends(get_clearpath_db),
):
    \"\"\"
    Export a full ClearPath compliance status report as PDF.
    Uses ReportLab. Returns a downloadable PDF file.
    \"\"\"
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle('Title', fontName='Helvetica-Bold', fontSize=18, textColor=colors.HexColor("#0038FF"), spaceAfter=10)
    h2_style = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=14, textColor=colors.HexColor("#0D0D0D"), spaceAfter=10, spaceBefore=20)
    normal_style = styles['Normal']
    
    # 1. Header
    elements.append(Paragraph("ClearPath — Approval Status Report", title_style))
    elements.append(Paragraph(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC", normal_style))
    elements.append(Paragraph("Government of Maharashtra — SIH26130", normal_style))
    elements.append(Spacer(1, 20))
    
    # Fetch Data
    apps_query = db.query(ApplicationORM)
    if applicant_id:
        apps_query = apps_query.filter(ApplicationORM.applicant_id == applicant_id)
    applications = apps_query.all()
    
    inspections_query = db.query(InspectionORM)
    if applicant_id:
        inspections_query = inspections_query.filter(InspectionORM.application_id.in_([a.id for a in applications]))
    inspections = inspections_query.all()
    
    # 2. Stats Table
    total = len(applications)
    approved = sum(1 for a in applications if a.status == 'APPROVED')
    pending = sum(1 for a in applications if a.status in ['SUBMITTED', 'UNDER_REVIEW'])
    
    from timeline import compute_sla_status
    breaches = 0
    apps_data = []
    for a in applications:
        sla = compute_sla_status(a)
        if sla.get('status') == 'BREACHED':
            breaches += 1
        apps_data.append((a, sla))
        
    stats_data = [
        ["Total Applications", "Approved", "Pending", "SLA Breaches"],
        [str(total), str(approved), str(pending), str(breaches)]
    ]
    t = Table(stats_data, colWidths=[130]*4)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0D0D0D")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, 1), colors.white),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1"))
    ]))
    elements.append(Paragraph("Summary Statistics", h2_style))
    elements.append(t)
    elements.append(Spacer(1, 20))
    
    # 3. Applications Table
    elements.append(Paragraph("Applications", h2_style))
    app_table_data = [["ID", "Type", "Status", "SLA Status", "Deadline"]]
    for a, sla in apps_data:
        app_table_data.append([
            f"#{a.id}",
            a.approval_type[:30] + ('...' if len(a.approval_type) > 30 else ''),
            a.status,
            sla.get('status', '—').replace('_', ' '),
            sla.get('sla_deadline', '—')[:10] if sla.get('sla_deadline') else '—'
        ])
        
    t_apps = Table(app_table_data, colWidths=[40, 200, 100, 90, 90])
    t_apps.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0038FF")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1")),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
    ]))
    # Add some color coding for rows based on SLA
    for i, (a, sla) in enumerate(apps_data, start=1):
        status_color = colors.black
        if sla.get('status') == 'ON_TRACK' or a.status == 'APPROVED':
            status_color = colors.HexColor("#1A6B1A") # ok
        elif sla.get('status') == 'AT_RISK':
            status_color = colors.HexColor("#8B5000") # warn
        elif sla.get('status') == 'BREACHED' or a.status == 'REJECTED':
            status_color = colors.HexColor("#B91010") # danger
        t_apps.setStyle(TableStyle([('TEXTCOLOR', (3, i), (3, i), status_color)]))
        
    elements.append(t_apps)
    elements.append(Spacer(1, 20))
    
    # 4. Inspections Table
    if inspections:
        elements.append(Paragraph("Inspections", h2_style))
        ins_table_data = [["ID", "App ID", "Inspector", "Status", "Scheduled"]]
        for ins in inspections:
            ins_table_data.append([
                f"#{ins.id}",
                f"#{ins.application_id}",
                ins.inspector_name[:25],
                ins.status,
                ins.scheduled_at.strftime('%Y-%m-%d %H:%M') if ins.scheduled_at else '—'
            ])
        t_ins = Table(ins_table_data, colWidths=[40, 60, 180, 100, 140])
        t_ins.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0038FF")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#E8E6E1")),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
        ]))
        elements.append(t_ins)
        elements.append(Spacer(1, 20))
        
    # 5. Footer
    elements.append(Spacer(1, 30))
    elements.append(Paragraph("Generated by ClearPath · SIH26130 · Government of Maharashtra", normal_style))
    
    doc.build(elements)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=clearpath-report.pdf"}
    )
"""

# Insert imports at the top
if "from reportlab" not in content:
    content = content.replace("from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form", import_statement + "\nfrom fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form")

# Insert endpoint before existing export routes
if "/api/clearpath/export/pdf" not in content:
    content = content.replace('@app.get("/api/export/csv")', pdf_endpoint + '\n@app.get("/api/export/csv")')

with open("backend/main.py", "w") as f:
    f.write(content)

print("Backend patched.")
