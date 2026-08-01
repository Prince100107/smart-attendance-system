import io
from datetime import datetime
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.models import Attendance, AttendanceSession, Student, Subject, Class, Department, Faculty

from openpyxl.utils import get_column_letter

class ReportService:

    @staticmethod
    def generate_excel_report(attendance_records, title="Attendance Report"):
        """Generate formatted Excel report using openpyxl."""
        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance"
        
        # Styling definitions
        font_title = Font(name="Arial", size=16, bold=True, color="FFFFFF")
        font_header = Font(name="Arial", size=11, bold=True, color="FFFFFF")
        font_body = Font(name="Arial", size=10)
        
        fill_title = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        fill_header = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
        fill_zebra = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
        
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )

        # Title Row
        ws.merge_cells("A1:G1")
        title_cell = ws["A1"]
        title_cell.value = f"SMART ATTENDANCE SYSTEM - {title.upper()}"
        title_cell.font = font_title
        title_cell.fill = fill_title
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 40

        # Subheader timestamp
        ws.merge_cells("A2:G2")
        sub_cell = ws["A2"]
        sub_cell.value = f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        sub_cell.font = Font(name="Arial", size=9, italic=True)
        sub_cell.alignment = Alignment(horizontal="right")
        ws.row_dimensions[2].height = 20

        # Table Headers
        headers = ["#", "Roll Number", "Student Name", "Subject", "Class", "Timestamp", "Status"]
        ws.append([]) # Row 3 blank
        ws.append(headers) # Row 4
        
        ws.row_dimensions[4].height = 28
        for col_num in range(1, 8):
            cell = ws.cell(row=4, column=col_num)
            cell.font = font_header
            cell.fill = fill_header
            cell.alignment = Alignment(horizontal="center", vertical="center")

        # Data Rows
        for i, rec in enumerate(attendance_records, start=1):
            row_idx = 4 + i
            student = rec.student
            sess = rec.session
            
            row_data = [
                i,
                student.roll_number if student else "N/A",
                student.name if student else "N/A",
                sess.subject.name if sess and sess.subject else "N/A",
                f"{sess.target_class.name} ({sess.target_class.section})" if sess and sess.target_class else "N/A",
                rec.timestamp.strftime("%Y-%m-%d %H:%M:%S") if rec.timestamp else "N/A",
                rec.status.upper()
            ]
            ws.append(row_data)
            ws.row_dimensions[row_idx].height = 22
            
            for col_num in range(1, 8):
                cell = ws.cell(row=row_idx, column=col_num)
                cell.font = font_body
                cell.border = thin_border
                cell.alignment = Alignment(horizontal="center" if col_num in [1, 2, 6, 7] else "left", vertical="center")
                if i % 2 == 0:
                    cell.fill = fill_zebra

        # Auto-fit Column Widths
        for col_idx in range(1, 8):
            max_len = 12
            for row_idx in range(4, 5 + len(attendance_records)):
                val = str(ws.cell(row=row_idx, column=col_idx).value or '')
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[get_column_letter(col_idx)].width = max_len + 4

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf

    @staticmethod
    def generate_pdf_report(attendance_records, title="Attendance Report"):
        """Generate PDF report using ReportLab."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#0F172A'),
            alignment=1, # Center
            spaceAfter=6
        )
        
        meta_style = ParagraphStyle(
            'ReportMeta',
            parent=styles['Normal'],
            fontName='Helvetica-Oblique',
            fontSize=9,
            textColor=colors.HexColor('#64748B'),
            alignment=2, # Right
            spaceAfter=15
        )

        elements = []
        elements.append(Paragraph(f"Smart Attendance System - {title}", title_style))
        elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", meta_style))
        elements.append(Spacer(1, 10))

        # Table Data Setup
        table_data = [["#", "Roll No", "Student Name", "Subject", "Class", "Time", "Status"]]
        
        for idx, rec in enumerate(attendance_records, start=1):
            student = rec.student
            sess = rec.session
            table_data.append([
                str(idx),
                student.roll_number if student else "-",
                student.name if student else "-",
                sess.subject.code if sess and sess.subject else "-",
                f"{sess.target_class.name}" if sess and sess.target_class else "-",
                rec.timestamp.strftime("%d-%b %H:%M") if rec.timestamp else "-",
                rec.status.upper()
            ])

        pdf_table = Table(table_data, colWidths=[25, 65, 130, 100, 90, 80, 50])
        pdf_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F766E')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F1F5F9')])
        ]))

        elements.append(pdf_table)
        doc.build(elements)
        buf.seek(0)
        return buf
