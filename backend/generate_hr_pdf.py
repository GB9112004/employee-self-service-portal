from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

out_path = Path(__file__).resolve().parent / "data" / "hr_policy.pdf"
out_path.parent.mkdir(parents=True, exist_ok=True)

pages = [
    [
        "Page 1 - Leave and Work From Home Policy",
        "",
        "1. Annual Leave: Full-time employees receive 18 paid annual leaves per calendar year.",
        "   Unused annual leave (up to 6 days) may be carried forward to the next year.",
        "2. Sick Leave: Employees are entitled to 12 paid sick leaves per year.",
        "   A medical certificate is required for sick leave exceeding 3 consecutive days.",
        "3. Work From Home (WFH): Eligible employees may work remotely up to 2 days per week.",
        "   WFH requests must be approved in advance by the reporting manager.",
    ],
    [
        "Page 2 - Reimbursements and Travel Policy",
        "",
        "1. Expense Claims: Submit business travel, internet, or client meal bills within 30 days.",
        "   Attach clear GST invoices/receipts when uploading claims to the finance portal.",
        "2. Broadband Allowance: Employees working in hybrid mode can claim up to Rs. 1,000/month.",
        "3. Approval Flow: Claims under Rs. 5,000 are approved by the reporting manager.",
        "   Claims above Rs. 5,000 require additional sign-off from the Department Head.",
        "4. Payout Timeline: Approved reimbursements are credited with the next payroll cycle.",
    ],
    [
        "Page 3 - IT Assets, Access Requests, and Security",
        "",
        "1. Laptop & Hardware Issues: Raise a Jira ticket under Issue Type 'Task' or 'Bug'.",
        "   Include your Employee ID, asset tag, and a brief description of the issue.",
        "2. VPN & Software Access: Software installations and VPN access require manager approval.",
        "   Standard access requests are fulfilled within 2 business days by IT Support.",
        "3. Password & Security: Never share corporate credentials or OTPs over chat or email.",
        "   Report suspected phishing emails immediately to security@example.com.",
    ],
    [
        "Page 4 - Onboarding, Code of Conduct, and Escalation",
        "",
        "1. Onboarding: New hires receive their laptop, email ID, and reporting manager details",
        "   on Day 1. Complete mandatory compliance modules within 14 days of joining.",
        "2. Working Hours: Standard hours are 9:30 AM to 6:30 PM IST, Monday to Friday.",
        "3. Escalation Matrix:",
        "   - Level 1: Contact your assigned Reporting Manager for leave, WFH, or approvals.",
        "   - Level 2: Raise an HR Helpdesk ticket (hr-helpdesk@example.com) for policy disputes.",
    ],
]

c = canvas.Canvas(str(out_path), pagesize=letter)

for page_num, lines in enumerate(pages, start=1):
    text = c.beginText(50, 740)
    text.setFont("Helvetica-Bold", 14)
    text.textLine(lines[0])
    text.setFont("Helvetica", 11)
    for line in lines[1:]:
        text.textLine(line)
    c.drawText(text)
    c.setFont("Helvetica", 9)
    c.drawString(50, 40, f"Sample HR Policy Document | Page {page_num} of {len(pages)}")
    c.showPage()

c.save()
print(f"Generated {len(pages)}-page PDF at {out_path}")
