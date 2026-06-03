"""PDF payslip generation using ReportLab."""
import io
from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle)

BRAND = colors.HexColor("#1d4ed8")
LIGHT = colors.HexColor("#eff6ff")


def _kes(v):
    return f"KES {float(v):,.2f}"


def render_payslip_pdf(payslip):
    """Return bytes of a PDF payslip for the given Payslip instance."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=18 * mm, bottomMargin=18 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm, title="Payslip")
    styles = getSampleStyleSheet()
    company = settings.COMPANY
    elements = []

    title = ParagraphStyle("title", parent=styles["Title"], textColor=BRAND, fontSize=18, spaceAfter=2)
    elements.append(Paragraph(company["NAME"], title))
    elements.append(Paragraph(f"{company['ADDRESS']} · {company['EMAIL']}", styles["Normal"]))
    elements.append(Spacer(1, 6))
    head = ParagraphStyle("head", parent=styles["Heading2"], textColor=colors.HexColor("#0f172a"))
    elements.append(Paragraph(f"Payslip — {payslip.period.label}", head))
    elements.append(Spacer(1, 8))

    emp = payslip.employee
    meta = [
        ["Employee", emp.full_name, "Employee No.", emp.employee_number],
        ["Type", emp.get_employee_type_display(), "Position", emp.position or "—"],
        ["KRA PIN", emp.kra_pin or "—", "Pay Period", payslip.period.label],
        ["Date Generated", payslip.created_at.strftime("%d %b %Y"), "Net Pay", _kes(payslip.net_pay)],
    ]
    meta_table = Table(meta, colWidths=[28 * mm, 56 * mm, 28 * mm, 56 * mm])
    meta_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.grey),
        ("TEXTCOLOR", (2, 0), (2, -1), colors.grey),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BACKGROUND", (3, 3), (3, 3), LIGHT),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 12))

    earnings = [
        ["EARNINGS", "Amount"],
        ["Basic Salary", _kes(payslip.basic_salary)],
        ["Allowances", _kes(payslip.allowances)],
        ["Overtime", _kes(payslip.overtime)],
        ["Gross Pay", _kes(payslip.gross_pay)],
    ]
    if emp.employee_type == "casual":
        earnings.insert(1, ["Days Worked", str(payslip.days_worked)])

    deductions = [
        ["DEDUCTIONS", "Amount"],
        ["PAYE", _kes(payslip.paye)],
        ["NSSF", _kes(payslip.nssf)],
        ["SHIF", _kes(payslip.shif)],
        ["Housing Levy", _kes(payslip.housing_levy)],
        ["Other", _kes(payslip.other_deductions)],
        ["Total Deductions", _kes(payslip.total_deductions)],
    ]

    def styled(data):
        t = Table(data, colWidths=[55 * mm, 35 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("LINEBELOW", (0, -1), (-1, -1), 0.6, BRAND),
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, LIGHT]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    side = Table([[styled(earnings), styled(deductions)]], colWidths=[92 * mm, 92 * mm])
    side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    elements.append(side)
    elements.append(Spacer(1, 14))

    net = Table([["NET PAY", _kes(payslip.net_pay)]], colWidths=[120 * mm, 64 * mm])
    net.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 13),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (0, 0), 10),
        ("RIGHTPADDING", (1, 0), (1, 0), 10),
    ]))
    elements.append(net)
    elements.append(Spacer(1, 18))
    foot = ParagraphStyle("foot", parent=styles["Normal"], fontSize=7.5, textColor=colors.grey)
    elements.append(Paragraph(
        "This is a computer-generated payslip and does not require a signature. "
        "Statutory deductions are calculated per the rates configured in the system.", foot))

    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
