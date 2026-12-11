"""Generate fictional sample PDFs for demoing the RAG project.

Creates 5 domain documents (~50 pages each) plus 1 questions PDF.
Content is fictional and intentionally includes facts that support the
demo questions in docs/sample_documents/00_demo_questions.pdf.
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

OUT_DIR = Path(__file__).resolve().parents[1] / "docs" / "sample_documents"


def styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="DocTitle", parent=ss["Title"], fontSize=20, leading=24, spaceAfter=12, textColor=colors.HexColor("#1a3a5c")))
    ss.add(ParagraphStyle(name="DocSub", parent=ss["Normal"], fontSize=10, leading=13, spaceAfter=6, textColor=colors.HexColor("#333333")))
    ss.add(ParagraphStyle(name="Section", parent=ss["Heading2"], fontSize=13, leading=16, spaceBefore=8, spaceAfter=6, textColor=colors.HexColor("#1a3a5c")))
    ss.add(ParagraphStyle(name="SubSection", parent=ss["Heading3"], fontSize=11, leading=14, spaceBefore=6, spaceAfter=4, textColor=colors.HexColor("#1a3a5c")))
    ss.add(ParagraphStyle(name="BodySmall", parent=ss["Normal"], fontSize=9.5, leading=12, spaceAfter=5))
    ss.add(ParagraphStyle(name="Cell", parent=ss["Normal"], fontSize=8.5, leading=10))
    ss.add(ParagraphStyle(name="CellHdr", parent=ss["Normal"], fontSize=8.5, leading=10, textColor=colors.white))
    ss.add(ParagraphStyle(name="Note", parent=ss["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#444444"), backColor=colors.HexColor("#f5f7fa"), borderPadding=4, spaceBefore=4, spaceAfter=6))
    return ss


def doc_template(path: Path):
    return SimpleDocTemplate(str(path), pagesize=A4, rightMargin=46, leftMargin=46, topMargin=46, bottomMargin=40)


def heading(story, ss, text, level=1):
    style = "Section" if level == 1 else "SubSection"
    story.append(Paragraph(text, ss[style]))


def para(story, ss, text):
    story.append(Paragraph(text, ss["BodySmall"]))


def bullets(story, ss, items, ordered=False):
    flow = []
    for it in items:
        flow.append(ListItem(Paragraph(it, ss["BodySmall"])))
    story.append(ListFlowable(flow, bulletType="1" if ordered else "bullet", leftIndent=12, bulletFontSize=8))


def note(story, ss, text):
    story.append(Paragraph(text, ss["Note"]))


def table(story, ss, headers, rows, col_widths=None):
    data = [[Paragraph(h, ss["CellHdr"]) for h in headers]]
    for row in rows:
        data.append([Paragraph(str(c), ss["Cell"]) for c in row])
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a3a5c")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f6fa")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.06 * inch))


def cover(story, ss, title, subtitle, meta_lines):
    story.append(Paragraph(title, ss["DocTitle"]))
    story.append(Paragraph(subtitle, ss["DocSub"]))
    for m in meta_lines:
        para(story, ss, m)
    note(story, ss, "<b>Notice:</b> This is a fictional sample document created for demonstrating the Private AI Knowledge Assistant (RAG) project. Names, policies, numbers, and contacts are invented for testing and do not represent any real organization.")
    story.append(Spacer(1, 0.05 * inch))


def filler(story, ss, prefix, count, topic):
    for i in range(1, count + 1):
        para(
            story,
            ss,
            f"<b>{prefix} {i} ({topic}):</b> The organization shall maintain documented records for this item, "
            f"review it during the scheduled internal audit cycle, and ensure the responsible owner confirms "
            f"compliance. Any exception must be approved in writing by the designated approver, recorded with a "
            f"case reference number, and retained for a minimum of three years. Employees and stakeholders must "
            f"follow the published procedure, escalate ambiguities to the owning department, and use the latest "
            f"approved version of the related form or template. Changes to this control must be versioned, "
            f"communicated to affected teams, and reflected in the next training refresh."
        )



def generate_corporate():
    ss = styles()
    path = OUT_DIR / "01_corporate_hr_policies.pdf"
    story = []
    cover(story, ss,
          "Asterix Global Services Pvt. Ltd. - HR Policy &amp; Employee Handbook",
          "Corporate HR, Travel, Leave, Payroll, and Employee Services Manual (Fictional Sample)",
          [
              "<b>Document ID:</b> AGS-HR-HB-2026-01 | <b>Version:</b> 3.2 | <b>Effective date:</b> 01-Jan-2026",
              "<b>Prepared by:</b> Human Resources Department | <b>Approved by:</b> Head - People Operations",
              "<b>Applies to:</b> All employees (full-time, probation, contract where stated) across Pune, Mumbai, and Bengaluru offices",
          ])

    heading(story, ss, "1. About This Handbook")
    para(story, ss, "This handbook consolidates Asterix Global Services Pvt. Ltd. (AGS) policies for employee conduct, leave, travel, reimbursement, benefits, remote work, transfers, separation, and HR operations. It is the primary reference for employees and managers. Where a policy conflicts with a signed employment contract or applicable law, the contract or law prevails and HR must be contacted for clarification.")
    para(story, ss, "For policy questions, contact HR Operations at <b>hr.operations@asterixglobal.example</b> (extension 2101). For payroll and reimbursement processing, contact Finance - Accounts Payable at <b>accounts.payable@asterixglobal.example</b> (extension 2240). For IT access and VPN support, contact IT Helpdesk at <b>it.helpdesk@asterixglobal.example</b> (extension 2300).")

    heading(story, ss, "2. Employment Categories and Probation")
    para(story, ss, "AGS classifies employees as full-time permanent, probationary, fixed-term contract, intern, or consultant. Employment category determines eligibility for specific benefits and notice periods.")
    table(story, ss,
          ["Category", "Typical duration", "Notice period", "Key notes"],
          [
              ["Probationary (full-time)", "6 months from date of joining (extendable by up to 3 months)", "30 days", "Confirmation based on performance review; some benefits limited until confirmation."],
              ["Permanent (confirmed)", "Ongoing after confirmation", "60 days", "Full benefits as per policy and statutory rules."],
              ["Fixed-term contract", "As per contract", "As per contract (minimum 15 days)", "Benefits as stated in contract; statutory benefits apply where required."],
              ["Intern", "3-6 months", "7 days", "Stipend and project-based access only; no leave encashment."],
              ["Consultant", "As per SOW", "As per SOW", "Not covered by employee leave/benefit policies unless explicitly stated."],
          ])

    heading(story, ss, "3. Working Hours, Attendance, and Office Locations")
    para(story, ss, "Standard working hours are 9:30 AM to 6:30 PM, Monday to Friday, with a 60-minute break. Core collaboration hours are 10:00 AM to 4:00 PM IST. Offices: Pune (Head Office, Baner), Mumbai (Client Delivery Center, Andheri East), Bengaluru (Technology Center, Whitefield).")
    bullets(story, ss, [
        "Employees must record attendance in HRMS daily (web or mobile).",
        "Up to 2 late arrivals per month (up to 30 minutes) may be regularized with manager approval.",
        "Habitual late attendance may trigger a performance and conduct review.",
        "Public holidays follow the location-specific holiday calendar published by HR by 15 December for the next year.",
    ])

    heading(story, ss, "4. Leave Policy")
    para(story, ss, "Leave balances are visible in HRMS. Leave year runs from January 1 to December 31. Planned leave should be applied in advance; emergency leave must be regularized within 2 working days.")
    table(story, ss,
          ["Leave type", "Annual entitlement (confirmed)", "Carry forward", "Key rule"],
          [
              ["Casual Leave (CL)", "7 days", "No", "For short personal needs; max 2 consecutive days without supporting note unless emergency."],
              ["Sick Leave (SL)", "10 days", "No", "Medical certificate required for more than 2 consecutive days."],
              ["Privilege Leave (PL)", "18 days", "Yes, up to 45 days accumulated", "Planned leave; apply at least 3 working days in advance."],
              ["Maternity Leave", "As per applicable law (currently 26 weeks for eligible employees)", "N/A", "Submit medical certificate and expected delivery date."],
              ["Paternity Leave", "10 working days", "No", "Within 6 months of childbirth/adoption."],
              ["Bereavement Leave", "5 working days", "No", "For immediate family; manager may grant additional LWP."],
              ["Compensatory Off", "As earned", "Must be used within 60 days", "For approved weekend/holiday work; requires manager approval."],
              ["Leave Without Pay (LWP)", "Case-by-case", "N/A", "Requires manager and HR approval; impacts payroll and some benefits."],
          ])

    heading(story, ss, "4.1 Leave Alternatives When Casual Leave Is Exhausted")
    para(story, ss, "If an employee has exhausted Casual Leave but needs additional time off due to a personal emergency, the following alternatives are available under company policy:")
    bullets(story, ss, [
        "<b>Privilege Leave (PL):</b> Employee may apply for PL if balance is available. PL is the preferred option for planned or multi-day absence.",
        "<b>Leave Without Pay (LWP):</b> Employee may request LWP when no paid leave balance is available. LWP requires line manager approval and HR Operations approval. Salary deduction is calculated on a per-day basis (gross monthly salary / 30).",
        "<b>Compensatory Off (Comp-off):</b> If the employee has earned comp-off for approved work on a weekend or public holiday, it may be used subject to manager approval and the 60-day usage window.",
        "<b>Advance Privilege Leave:</b> For genuine personal emergencies, an employee may request advance PL of up to 3 days, subject to HR Head approval. Advance PL is adjusted against future PL accrual.",
        "<b>Emergency Leave Provision:</b> Up to 3 days may be taken for a personal emergency with post-facto approval. The employee must inform the manager as soon as practicable and regularize the leave in HRMS within 2 working days of returning.",
        "If the emergency is medical in nature, Sick Leave rules and medical-certificate requirements apply."
    ])
    note(story, ss, "Example: An employee who has exhausted CL and needs 3 more days off due to a personal emergency may use available PL, request LWP, use comp-off, or seek approval for up to 3 days advance PL / emergency leave regularization as described above.")

    heading(story, ss, "4.2 Leave During Probation")
    para(story, ss, "Probationary employees accrue 1 Casual Leave per month during probation (no carry-forward). Sick Leave is available as per statutory minimum and company practice. Privilege Leave accrual begins after confirmation; pre-confirmation PL is not normally granted except in exceptional circumstances approved by HR Head.")
    filler(story, ss, "Leave administration rule", 28, "leave management")

    heading(story, ss, "5. Employee Benefits")
    heading(story, ss, "5.1 Probation-Period Benefits vs Permanent Employee Benefits", level=2)
    para(story, ss, "The table below summarizes the key differences between benefits available during probation and after confirmation as a permanent employee.")
    table(story, ss,
          ["Benefit area", "During probation (typically 6 months)", "After confirmation (permanent employee)"],
          [
              ["Leave", "1 CL per month (no carry-forward). SL as per statutory minimum/company practice. No PL accrual until confirmation.", "7 CL/year, 10 SL/year, 18 PL/year. PL carry-forward up to 45 days. Maternity/paternity/bereavement as per policy."],
              ["Health insurance", "Group medical insurance from day 1 for employee (base plan). No dependent top-up until confirmation.", "Group medical insurance for employee; optional dependent top-up (spouse, children, dependent parents) during enrollment window."],
              ["Statutory benefits", "PF/ESI as applicable by law.", "PF/ESI as applicable by law; gratuity eligibility as per Payment of Gratuity Act (after qualifying service)."],
              ["Performance bonus", "Not eligible for annual performance bonus.", "Eligible for annual performance bonus based on company/individual performance."],
              ["Learning & training", "Mandatory onboarding and compliance training; limited role-based training.", "Annual training budget of INR 20,000 per employee (manager approval required)."],
              ["Relocation assistance", "Not eligible unless explicitly stated in offer letter.", "Eligible for company-approved transfers as per relocation policy."],
              ["Work from home", "Limited: maximum 2 WFH days per week only in exceptional cases; medical emergency WFH may be approved with documents.", "Eligible under WFH policy (up to 10 days/month under regular policy, subject to role and manager approval)."],
              ["Notice period", "30 days.", "60 days."],
              ["Stock options / LTI", "Not eligible.", "Eligible per role/grade and plan rules."],
          ], col_widths=[120, 190, 190])
    filler(story, ss, "Benefits administration rule", 24, "employee benefits")

    heading(story, ss, "6. Domestic and International Travel Policy")
    para(story, ss, "Business travel must be approved before booking. Employees must raise a Travel Approval Form (TAF) in HRMS and obtain line-manager approval. For international travel, Department Head approval and Finance cost-center confirmation are required.")
    heading(story, ss, "6.1 Domestic Travel Reimbursement Rules", level=2)
    bullets(story, ss, [
        "Travel mode: economy airfare, AC train, or AC bus as approved. Personal vehicle use requires prior approval and is reimbursed at INR 10/km with route log.",
        "Hotel accommodation: up to INR 4,500 per night in Tier-1 cities (including Bangalore, Mumbai, Delhi, Hyderabad, Chennai, Bengaluru, Pune) and up to INR 3,000 per night in Tier-2 cities. Booking through approved travel desk is preferred.",
        "Meals/per diem: INR 1,200 per day for domestic travel (covers meals and incidental local expenses). If meals are provided by company/client, per diem is reduced proportionately.",
        "Local conveyance: actuals for cab/auto/metro with receipts; ride-hailing invoices preferred.",
        "Airport transfers: actuals with receipts.",
        "Internet/roaming (domestic): reimbursable only if pre-approved for business need.",
        "Alcohol: not reimbursable.",
        "Expense claim submission: within 10 working days of return using Expense Claim Form ECF-HR-07 in HRMS.",
        "Supporting documents: original/legible tax invoices, boarding passes/tickets, hotel GST invoice, approved TAF reference, itemized meal receipts where applicable, and manager approval."
    ])
    heading(story, ss, "6.2 International Travel Reimbursement Rules", level=2)
    bullets(story, ss, [
        "Travel mode: economy airfare for flights under 8 hours. Premium economy may be approved for flights over 8 hours by VP approval. Business class requires CXO approval.",
        "Hotel accommodation: up to USD 120 per night (or local equivalent) unless a city-specific cap is published in the Finance Travel Annexure.",
        "Meals/per diem: USD 60 per day (or local equivalent per Finance circular) for international travel.",
        "Visa fees: reimbursable with receipt and approved travel.",
        "Travel insurance: mandatory for all international business travel and reimbursable.",
        "Forex card/cash advance: allowed with Finance approval; settlement required within 10 working days of return.",
        "Local transport: actuals with receipts.",
        "Roaming/international SIM: pre-approved, up to USD 30 per trip.",
        "Client entertainment/alcohol: alcohol is not reimbursable except pre-approved client entertainment with Director approval and itemized bill.",
        "Expense claim submission: within 15 working days of return using ECF-HR-07 with currency conversion proof/bank statement.",
        "Supporting documents: tickets/boarding passes, hotel invoice, visa fee receipt, insurance proof, approved TAF, receipts, and currency conversion evidence."
    ])
    heading(story, ss, "6.3 Comparison: Domestic vs International Travel Reimbursement", level=2)
    table(story, ss,
          ["Expense category", "Domestic policy", "International policy"],
          [
              ["Per diem / meals", "INR 1,200 per day.", "USD 60 per day (or local equivalent per Finance circular)."],
              ["Hotel cap", "Tier-1: INR 4,500/night; Tier-2: INR 3,000/night.", "Up to USD 120/night (or city-cap annexure)."],
              ["Flight class", "Economy airfare/AC train/AC bus.", "Economy under 8 hours; premium economy may be approved over 8 hours by VP; business class needs CXO approval."],
              ["Visa fees", "Not applicable.", "Reimbursable with receipt and approved travel."],
              ["Travel insurance", "Not normally required.", "Mandatory and reimbursable."],
              ["Forex/cash advance", "Not applicable.", "Allowed with Finance approval; settlement within 10 working days."],
              ["Roaming/international SIM", "Domestic internet/roaming only if pre-approved.", "Pre-approved up to USD 30 per trip."],
              ["Alcohol", "Not reimbursable.", "Not reimbursable except pre-approved client entertainment with Director approval."],
              ["Claim submission deadline", "Within 10 working days of return.", "Within 15 working days of return."],
              ["Currency conversion proof", "Not applicable.", "Required (bank statement/forex card statement/conversion proof)."]
          ], col_widths=[120, 180, 200])

    heading(story, ss, "6.4 Travel Reimbursement Approval Process and Escalation")
    para(story, ss, "The official travel reimbursement process is:")
    bullets(story, ss, [
        "Employee submits Expense Claim Form <b>ECF-HR-07</b> in HRMS within 10 working days of return (domestic) or 15 working days (international), attaching all supporting documents and the approved TAF reference.",
        "Line manager reviews the claim for business validity and policy compliance within 3 working days.",
        "Finance - Accounts Payable verifies invoices, limits, receipts, and tax documentation within 5 working days of manager approval.",
        "After Finance verification and approval, reimbursement is credited in the next payroll cycle, normally within 15 working days of final approval.",
        "If documents are incomplete, Finance returns the claim in HRMS with a reason; the employee must resubmit within 5 working days."
    ], ordered=True)
    para(story, ss, "<b>If a claim is not approved after two weeks:</b> The employee should first check the claim status and comments in the HRMS portal (Travel &amp; Expenses &gt; My Claims). If the claim is pending with the line manager, the employee should follow up with the manager. If the claim is pending Finance verification or has no clear status update, the employee should contact <b>Finance - Accounts Payable</b> at <b>accounts.payable@asterixglobal.example</b> or extension <b>2240</b>. For policy clarification or escalation when the issue remains unresolved beyond 15 working days, contact <b>HR Operations</b> at <b>hr.operations@asterixglobal.example</b> or extension <b>2101</b>. The department responsible for processing and crediting reimbursement is Finance - Accounts Payable.")
    note(story, ss, "Service standard: manager review 3 working days; Finance verification 5 working days; payment in next payroll cycle within 15 working days of final approval.")

    heading(story, ss, "6.5 Business Trip Example (Domestic - Bangalore)")
    para(story, ss, "For a 5-day business trip to Bangalore (Tier-1 city), a typical claim may include: economy airfare/train, hotel up to INR 4,500/night for up to 5 nights, meals/per diem up to INR 1,200/day, local conveyance and airport transfers with receipts. The employee must submit approved TAF, tickets/boarding passes, hotel GST invoice, local transport receipts, and ECF-HR-07 within 10 working days after returning.")

    heading(story, ss, "7. Relocation and Transfer Policy")
    para(story, ss, "This policy applies to company-initiated, company-approved transfers where the new work location is more than 100 km from the current location. A transfer letter from HR is required before relocation benefits are committed.")
    heading(story, ss, "7.1 Relocation Assistance (Company-Approved Transfer)", level=2)
    para(story, ss, "For a company-approved transfer (for example, Pune to Mumbai), AGS provides relocation assistance as follows:")
    bullets(story, ss, [
        "<b>Packers and movers:</b> One household shipment through an AGS-approved vendor, up to 5,000 kg or one 14-ft truck equivalent. Pre-approval from Admin/HR Operations is required.",
        "<b>Travel for employee and immediate family:</b> Travel for employee, spouse, dependent children, and dependent parents by AC 2-tier train or economy flight, as per travel policy and approval.",
        "<b>Temporary accommodation:</b> Up to 14 days in company-tied hotel/guest house, capped at INR 4,000 per night. Extension requires HR Head approval.",
        "<b>Brokerage/one-month deposit assistance:</b> Up to INR 60,000 for rental brokerage or one-month deposit assistance. This amount is recoverable if the employee leaves the company within 12 months of transfer.",
        "<b>Relocation allowance:</b> One-time lump-sum relocation allowance of INR 25,000 for incidental expenses (paid with payroll after joining at new location).",
        "<b>Transfer leave:</b> Up to 2 days of special leave for relocation/settling, subject to manager approval."
    ])
    para(story, ss, "<b>Expenses not covered:</b> vehicle transport beyond one two-wheeler, pet relocation, school admission fees, loss on sale of furniture/household items, penalties for breaking rental agreements, and personal travel not related to the transfer.")
    para(story, ss, "Relocation claims must be submitted within 30 days of the transfer date with the transfer letter, invoices, receipts, and bank details. Pre-approval is mandatory for packers/movers and temporary accommodation.")
    filler(story, ss, "Transfer administration rule", 20, "mobility and relocation")

    heading(story, ss, "8. Work From Home (WFH) Policy")
    para(story, ss, "AGS supports hybrid work where role requirements allow. WFH is a privilege, not an entitlement, and may be modified based on business needs.")
    heading(story, ss, "8.1 Approval Procedure", level=2)
    bullets(story, ss, [
        "Submit WFH request in HRMS at least 2 working days in advance (planned WFH).",
        "For a medical situation or medical emergency, same-day request is allowed but the employee must inform the manager as soon as practicable and upload a medical certificate/recommendation.",
        "Line manager approval is required for all WFH requests.",
        "HR Operations confirmation is required for requests exceeding 5 consecutive working days.",
        "IT must confirm VPN/access readiness for remote access to internal systems.",
        "For a two-week WFH request due to a medical situation, attach medical certificate/recommendation, obtain line-manager approval, and obtain HR Operations confirmation because the duration exceeds 5 consecutive working days."
    ], ordered=True)
    heading(story, ss, "8.2 WFH Restrictions and Conditions", level=2)
    bullets(story, ss, [
        "Employees on probation may take at most 2 WFH days per week, except medical emergencies approved with supporting documents.",
        "Employee must be reachable during core hours 10:00 AM to 4:00 PM IST and attend scheduled calls/meetings.",
        "Mandatory in-office meetings must be attended if requested with at least 24 hours notice (unless medically exempt).",
        "Company data security, VPN, and acceptable-use policies apply at all times. Confidential documents must not be printed at home unless approved.",
        "WFH cannot be used while traveling outside the base city without prior HR approval.",
        "Regular WFH limit is up to 10 WFH days per month under standard policy; medical WFH may be extended up to 30 calendar days with line-manager and HR Head approval.",
        "Poor connectivity, repeated unavailability, or security non-compliance may result in withdrawal of WFH privilege."
    ])
    filler(story, ss, "WFH compliance rule", 24, "remote work")

    heading(story, ss, "9. Separation, Notice Period, and Final Settlement")
    para(story, ss, "Employees who resign must submit resignation through HRMS and notify their manager. The standard notice period is 60 days for confirmed/permanent employees and 30 days for employees on probation.")
    heading(story, ss, "9.1 Resignation Without Completing Notice Period", level=2)
    para(story, ss, "If an employee resigns without completing the required notice period, company policy provides:")
    bullets(story, ss, [
        "<b>Notice pay recovery (shortfall recovery):</b> The company may recover notice pay in lieu of the unserved notice period. Recovery amount = (gross monthly salary / 30) x number of shortfall days.",
        "<b>Adjustment against final settlement:</b> Notice shortfall recovery is adjusted from final settlement components such as unpaid salary, leave encashment, or any other payable amount, as permitted by law and policy.",
        "<b>Waiver/reduction:</b> Notice-period waiver or reduction is possible only with written approval of the Department Head and HR Head. Business handover completion is mandatory before any waiver is considered.",
        "<b>Final settlement timeline:</b> Final settlement is processed within 30 calendar days from the last working day (or within the applicable statutory timeline), after completion of exit clearances.",
        "<b>Clearances required:</b> asset return (laptop/access card), knowledge transfer, project handover, finance clearance, admin clearance, and IT/access deactivation.",
        "<b>Dues payable:</b> unpaid salary up to last working day, encashment of unused Privilege Leave (maximum 45 days) as per policy, and statutory dues as applicable.",
        "<b>Deductions:</b> notice shortfall recovery, outstanding loans/advances, recovery for loss/damage to company property (if applicable), and other authorized deductions."
    ])
    filler(story, ss, "Exit control", 24, "separation and settlement")

    heading(story, ss, "10. Code of Conduct and Workplace Behavior")
    filler(story, ss, "Conduct standard", 26, "workplace ethics and behavior")
    heading(story, ss, "11. Performance Management")
    filler(story, ss, "Performance control", 24, "goal setting and appraisal")
    heading(story, ss, "12. Learning and Development")
    filler(story, ss, "Training control", 20, "learning and development")
    heading(story, ss, "13. IT Acceptable Use and Data Security")
    filler(story, ss, "IT control", 24, "information security and acceptable use")
    heading(story, ss, "14. Grievance and Escalation")
    filler(story, ss, "Grievance control", 22, "employee relations")
    heading(story, ss, "15. Forms and Reference")
    table(story, ss,
          ["Form / reference", "Purpose", "Owner"],
          [
              ["TAF (Travel Approval Form)", "Pre-approval for domestic/international business travel", "HR Operations / Manager"],
              ["ECF-HR-07", "Travel/expense reimbursement claim", "Finance - Accounts Payable"],
              ["WFH Request (HRMS)", "Remote work approval", "Manager / HR Operations"],
              ["Transfer Letter", "Company-approved transfer confirmation", "HR Operations"],
              ["Exit Clearance Form", "Separation clearance and asset return", "HR Operations"],
          ])
    heading(story, ss, "Appendix A - Detailed Control Register")
    filler(story, ss, "Appendix control", 175, "detailed operational control and audit evidence")
    para(story, ss, "End of document.")
    doc = doc_template(path)
    doc.build(story)
    return path



def generate_hospital():
    ss = styles()
    path = OUT_DIR / "02_hospital_clinical_admin_sop.pdf"
    story = []
    cover(story, ss,
          "Silverline Multispeciality Hospital - Clinical &amp; Administrative SOP Manual",
          "Operation Theatre, Infection Control, Equipment, and Patient Safety Procedures (Fictional Sample)",
          [
              "<b>Document ID:</b> SMH-SOP-OT-2026-02 | <b>Version:</b> 2.4 | <b>Effective date:</b> 01-Feb-2026",
              "<b>Prepared by:</b> Quality &amp; Patient Safety Department | <b>Approved by:</b> Medical Superintendent",
              "<b>Applies to:</b> Operation Theatre, Orthopaedics, Nursing, CSSD, Biomedical Engineering, and Administration",
          ])

    heading(story, ss, "1. Purpose and Scope")
    para(story, ss, "This manual defines standard operating procedures for operation theatre (OT) preparation, infection control, surgical instrument handling, implant management, equipment maintenance, adverse event reporting, and peri-operative documentation at Silverline Multispeciality Hospital (SMH). It applies to surgeons, anesthetists, OT nurses, technicians, CSSD staff, Biomedical Engineering (BME), stores, and authorized administrative staff.")
    para(story, ss, "For OT scheduling contact OT Coordinator at <b>ot.coordinator@silverline-hospital.example</b> (ext. 3102). For equipment breakdowns contact Biomedical Engineering at <b>bme@silverline-hospital.example</b> (ext. 3350). For adverse events contact Quality &amp; Patient Safety at <b>quality.safety@silverline-hospital.example</b> (ext. 3400).")

    heading(story, ss, "2. Roles and Responsibilities")
    table(story, ss,
          ["Role", "Primary responsibilities"],
          [
              ["Surgeon", "Surgical plan, patient consent confirmation, surgical site marking, operative notes, post-op orders, adverse-event clinical response."],
              ["Anesthetist", "Pre-anesthesia assessment, anesthesia plan/record, intra-op monitoring, PACU handover clinical details."],
              ["OT In-charge Nurse", "OT readiness, staffing, counts coordination, documentation completeness, escalation."],
              ["Scrub Nurse", "Sterile field, instrument/sponge/needle counts, aseptic technique, implant handling in sterile field."],
              ["Circulating Nurse", "Non-sterile support, documentation, specimen handling, count verification, transfer coordination."],
              ["CSSD", "Decontamination, sterilization, instrument tray integrity, recall of defective sets."],
              ["Biomedical Engineering (BME)", "Preventive/corrective maintenance, calibration, equipment safety records."],
              ["Quality & Patient Safety", "Incident/adverse-event reporting, RCA/CAPA, audits, policy compliance."],
              ["Stores/Implant Store", "Receipt, verification, storage, traceability, and issue of implants/consumables."]
          ], col_widths=[130, 370])

    heading(story, ss, "3. Pre-Operative OT Preparation (Elective Orthopaedic Surgery)")
    para(story, ss, "The following procedure must be completed before an elective orthopaedic surgery. The OT In-charge Nurse is responsible for confirming readiness; the surgeon and anesthetist confirm clinical readiness.")
    bullets(story, ss, [
        "Confirm OT allocation and surgery schedule on the previous day; verify surgeon preference card, implant requirement, and special equipment (tourniquet, C-arm, arthroscopy set) availability.",
        "Ensure OT has undergone scheduled cleaning. For first case: confirm terminal cleaning completed as per infection-control schedule. Verify OT Cleaning Log (IC-OT-CL-02).",
        "Check environmental conditions: temperature 20-24 C, relative humidity 40-60%, positive pressure ventilation functioning, and OT doors kept closed during preparation.",
        "Verify anesthesia workstation, ventilator, suction apparatus, oxygen supply, multi-parameter monitor, defibrillator, cautery machine, OT lights, and tourniquet are functional. Document daily user checks in OT Equipment Daily Check Form (BME-OT-DC-01).",
        "Check sterile instrument sets required for orthopaedic procedure (orthopaedic major set, reduction set, implant/instrumentation set) for package integrity, sterilization indicator status, expiry date, and correct set label.",
        "Confirm implants and consumables are available per surgeon preference card: correct size range, lot/batch numbers, sterility, and traceability labels. Keep implant record sheet ready.",
        "Ensure patient file is complete before transfer to OT: informed consent (surgery/anesthesia/blood transfusion as applicable), patient identity, surgical site marking, latest imaging (X-ray/MRI/CT as applicable), lab reports, blood grouping/cross-match and blood availability if required, pre-anesthesia check (PAC).",
        "Confirm antibiotic prophylaxis plan and timing as per surgeon/anesthetist order (typically within 60 minutes before incision unless otherwise specified).",
        "Prepare sterile field using aseptic technique. Scrub nurse performs surgical scrub and dons sterile gown/gloves; instrument trolley arranged per procedure.",
        "Complete WHO Surgical Safety Checklist: Sign In before induction, Time Out before skin incision, Sign Out before patient leaves OT. All team members must participate in Time Out.",
        "Ensure required PPE is available (sterile gowns, gloves, masks, caps, eye protection, lead apron for C-arm cases) and biomedical waste bins are ready."
    ], ordered=True)
    note(story, ss, "Elective orthopaedic surgery must not start if consent, site marking, critical implants/instruments, or key imaging/lab reports are missing. Escalate to OT In-charge and surgeon immediately.")

    heading(story, ss, "4. Infection Control and OT Cleaning")
    heading(story, ss, "4.1 Cleaning and Disinfection Between Two Surgical Procedures", level=2)
    para(story, ss, "Between two surgical procedures (turnover cleaning), OT staff must complete the following cleaning and disinfection steps in accordance with the hospital infection-control SOP:")
    bullets(story, ss, [
        "Don appropriate PPE (gloves, mask, apron/gown as needed). Perform hand hygiene before and after cleaning.",
        "Remove used linen, disposable drapes, and waste in color-coded biomedical waste bags/containers as per BMW rules; replace liners.",
        "Remove visible blood/body fluid spills first using detergent/cleaning step, then apply hospital-approved disinfectant.",
        "Clean and disinfect all high-touch surfaces: OT table and attachments, OT light handles, monitor screens (as per manufacturer IFU), anesthesia workstation surfaces, cautery machine, suction canister exterior, IV stands, tables, switches, and door handles.",
        "Use hospital-approved disinfectant (e.g., 0.5% sodium hypochlorite for compatible surfaces or quaternary ammonium compound as per manufacturer IFU). Follow label dilution and required contact time (minimum 10 minutes unless product IFU specifies otherwise).",
        "Mop floor from clean area to dirty area using fresh mop solution; do not dry-sweep.",
        "Change/clean suction liners, canisters, and breathing circuits/filters as per anesthesia and infection-control policy. Replace disposable components.",
        "Allow disinfectant contact time and let surfaces air-dry before setting up next case.",
        "Perform UV-C disinfection if scheduled or indicated by infection-control protocol (only in unoccupied OT per safety procedure).",
        "Record cleaning in OT Cleaning Log (IC-OT-CL-02) with date, OT number, time, procedure completed, staff name, and signature. OT In-charge verifies before next case."
    ], ordered=True)
    heading(story, ss, "4.2 Terminal Cleaning", level=2)
    filler(story, ss, "Terminal cleaning step", 24, "OT infection control")
    heading(story, ss, "4.3 Hand Hygiene and PPE", level=2)
    filler(story, ss, "Hand hygiene audit point", 20, "infection prevention")

    heading(story, ss, "5. Orthopaedic Implant Receipt, Recording, and Storage")
    para(story, ss, "When the orthopaedic department receives a new implant shipment, the following documented procedure must be followed:")
    bullets(story, ss, [
        "Receive shipment at Central Stores/Orthopaedic Implant Store with delivery challan, invoice, and purchase order (PO) reference.",
        "Verify PO number, supplier name, item description, implant type/size, catalog number, lot/batch number, serial number (if applicable), quantity received, expiry/sterility date, and unit price.",
        "Inspect packaging integrity: check for tears, moisture/wet packs, broken seals, damaged sterile barrier, or missing labels. Reject damaged, expired, or compromised packs and record rejection reason.",
        "Record receipt in Implant Receipt Register (ORT-IMP-RR-01) and enter details in ERP/inventory system on the same day. Capture batch/lot and expiry for traceability.",
        "Label accepted implants with received date and storage location code; quarantine non-conforming items separately with 'HOLD/REJECTED' tag.",
        "Store implants in the designated orthopaedic implant store: controlled access, clean and dry area, temperature 18-25 C, off floor on shelves/racks, away from direct sunlight and chemicals.",
        "Follow FIFO/FEFO (first-expiry-first-out). High-value implants must be kept in a locked cabinet. Sterile implants must remain in original packaging until point of use.",
        "Update stock card/bin card and notify the orthopaedic surgeon/OT coordinator of receipt for planned cases. Issue implants only against authorized requisition with patient/case details."
    ], ordered=True)
    table(story, ss,
          ["Record", "Required fields", "Retention"],
          [
              ["Implant Receipt Register (ORT-IMP-RR-01)", "Date, PO, supplier, item, size, lot/batch, expiry, qty, condition, receiver signature", "Minimum 5 years / per statutory requirement"],
              ["Implant Issue/Traceability Log (ORT-IMP-TL-02)", "Patient ID, surgery date, surgeon, implant lot/batch/serial, qty used, sticker attached", "Minimum 5 years / per statutory requirement"],
              ["Rejected Implant Log", "Item, lot, reason, supplier notified, disposition", "Minimum 5 years"],
          ], col_widths=[150, 260, 90])
    filler(story, ss, "Implant inventory control", 24, "orthopaedic stores")

    heading(story, ss, "6. Surgical Instrument Count and Handling")
    heading(story, ss, "6.1 Standard Instrument/Sponge/Needle Count", level=2)
    para(story, ss, "Counts are performed before incision (initial), before cavity closure (first closing), before skin closure (final), and at staff relief/changeover. Scrub nurse and circulating nurse perform counts concurrently and verbally.")
    heading(story, ss, "6.2 Procedure When a Surgical Instrument Is Damaged or Missing During Count", level=2)
    para(story, ss, "If a surgical instrument is found damaged or missing during the instrument count, nursing staff must follow this procedure:")
    bullets(story, ss, [
        "Immediately inform the surgeon and pause closure if the count is unresolved. Do not proceed to final closure until the discrepancy is addressed.",
        "Recount the instrument/sponge/needle with the scrub nurse and circulating nurse. Verify against the count sheet and instrument set list.",
        "Search the immediate surgical field, drapes, mayo trolley, back table, floor, kick bucket, waste bags, and linen. Ask team members to check their areas.",
        "If still missing, notify the OT In-charge and the surgeon. Obtain an intraoperative X-ray or C-arm image as per surgeon's clinical decision before closure when a retained item cannot be ruled out.",
        "Document the discrepancy, search steps, X-ray result (if taken), and final outcome in the Instrument Count Sheet, patient medical record, and Incident Report Form (OT-IR-04).",
        "If an instrument is damaged, remove it from use, quarantine it, attach a 'Do Not Use' tag, and send it to CSSD/Biomedical Engineering for assessment. Record damage details and lot/set information.",
        "Replace missing/damaged instrument for subsequent cases and notify CSSD. Conduct a root-cause review through OT Committee/Quality team for serious or repeated incidents."
    ], ordered=True)
    filler(story, ss, "Instrument management rule", 24, "surgical instruments and CSSD")

    heading(story, ss, "7. Adverse Event Reporting and Documentation")
    para(story, ss, "An adverse event is any unintended incident that causes or could cause harm to a patient. All adverse events during surgical procedures must be reported and documented.")
    bullets(story, ss, [
        "Ensure immediate patient stabilization and clinical management. The surgeon/anesthetist leads clinical response; OT In-charge coordinates support.",
        "Notify the surgeon, anesthetist, OT In-charge, and Medical Superintendent on-call as required by severity. For sentinel events, immediate verbal notification to Quality &amp; Patient Safety Department is mandatory.",
        "Inform patient/family according to the hospital disclosure policy, with documentation of communication.",
        "Record factual details in the patient medical record: date/time, event description, persons involved, clinical findings, immediate actions taken, patient condition, and orders.",
        "Complete the Adverse Event Report Form (QA-AE-01) within 24 hours of the event (or immediately for sentinel events). Submit to Quality &amp; Patient Safety Department.",
        "Preserve relevant devices, implants, medication vials, packaging, and equipment settings as evidence where applicable; do not discard before review.",
        "Quality &amp; Patient Safety Department conducts root cause analysis (RCA) within 5 working days for serious events and tracks corrective and preventive actions (CAPA).",
        "Do not assign blame in the initial report; focus on facts and patient safety. Follow-up actions and closure are recorded in the CAPA register."
    ], ordered=True)
    note(story, ss, "Adverse Event Report Form QA-AE-01 is mandatory for surgical adverse events. The Quality & Patient Safety Department maintains the adverse-event register and CAPA tracker.")
    filler(story, ss, "Patient safety control", 24, "incident management")

    heading(story, ss, "8. OT Equipment Maintenance")
    para(story, ss, "The <b>Biomedical Engineering Department (BME)</b> is responsible for preventive and corrective maintenance of operation-theatre equipment. OT staff perform daily user checks and report defects immediately.")
    table(story, ss,
          ["Equipment", "Responsible department", "Maintenance schedule"],
          [
              ["OT table, OT lights", "Biomedical Engineering (BME)", "Daily user check by OT staff; monthly preventive maintenance; annual electrical safety test."],
              ["Anesthesia workstation and ventilator", "Biomedical Engineering (BME)", "Daily user check; weekly functional check by BME technician; monthly preventive maintenance; quarterly calibration; annual comprehensive PM."],
              ["Patient monitors", "Biomedical Engineering (BME)", "Daily user check; monthly preventive maintenance; quarterly calibration."],
              ["Electrosurgical cautery unit", "Biomedical Engineering (BME)", "Daily user check; monthly preventive maintenance; annual safety/performance test."],
              ["Suction apparatus", "Biomedical Engineering (BME)", "Daily user check; monthly preventive maintenance; annual PM."],
              ["Defibrillator", "Biomedical Engineering (BME)", "Daily user check; monthly preventive maintenance; quarterly performance test."],
              ["C-arm / imaging equipment", "Biomedical Engineering (BME) with vendor", "Daily user check; quarterly PM/calibration; annual vendor certification."],
              ["Autoclave/CSSD sterilizers", "CSSD with BME support", "Daily cycle check; weekly biological indicator test; quarterly PM; annual validation."]
          ], col_widths=[130, 120, 250])
    para(story, ss, "Breakdowns must be reported through the BME ticket system or extension 3350. Equipment taken out of service must be tagged 'Under Maintenance - Do Not Use'. Downtime and corrective action are recorded in the equipment log.")
    filler(story, ss, "Equipment management rule", 20, "biomedical maintenance")

    heading(story, ss, "9. Peri-Operative Documentation")
    heading(story, ss, "9.1 Documentation Required Before Transferring Patient from OT to Recovery Room", level=2)
    para(story, ss, "Before transferring a patient from the operation theatre to the recovery room (PACU), the following documentation must be completed and verified:")
    bullets(story, ss, [
        "Operative notes completed/signed by surgeon (procedure, findings, implants used, complications, blood loss).",
        "Anesthesia record completed by anesthetist (drugs, fluids, vitals, airway, events).",
        "WHO Surgical Safety Checklist completed: Sign In, Time Out, and Sign Out sections signed.",
        "Post-operative orders written (medications, fluids, oxygen, monitoring, diet, position).",
        "Medication and blood transfusion record (including units transfused and any reaction).",
        "Implant stickers/implant log completed if implants were used (lot/batch/serial traceability).",
        "Instrument, sponge, and needle count record completed and signed (all counts correct or discrepancy documented).",
        "Specimen dispatch form and labels completed if specimen sent to pathology/lab.",
        "Nursing transfer note with vitals at transfer, drains/catheters/lines, wound/dressing status, urine output, and special precautions.",
        "Recovery handover using SBAR (Situation, Background, Assessment, Recommendation) documented and verbally handed over to PACU nurse; patient identity confirmed with two identifiers."
    ])
    heading(story, ss, "9.2 Comparison: Pre-Operative vs Post-Operative Documentation Requirements", level=2)
    table(story, ss,
          ["Documentation area", "Pre-operative (before surgery/transfer to OT)", "Post-operative (before/at transfer from OT to recovery room)"],
          [
              ["Consent and identity", "Informed consent (surgery/anesthesia/blood as applicable), patient identity verification, surgical site marking.", "Patient identity reconfirmed at handover; post-procedure communication documented as applicable."],
              ["Clinical assessment", "Pre-anesthesia check (PAC), history/physical exam, diagnosis, surgical plan.", "Operative notes, anesthesia record, intra-op findings, complications, blood loss."],
              ["Investigations", "Lab reports, blood group/cross-match, imaging (X-ray/MRI/CT), ECG as indicated.", "Specimen dispatch form/labels if samples sent; post-op imaging orders if needed."],
              ["Safety checklist", "WHO checklist Sign In and Time Out readiness/completion.", "WHO checklist Sign Out completed and signed."],
              ["Medication/blood", "Antibiotic prophylaxis plan, medication orders, blood availability.", "Medication/blood transfusion record, post-op orders, analgesia/antibiotic plan."],
              ["Counts/implants", "Instrument set/implant availability verified; count sheet prepared.", "Final instrument/sponge/needle count record signed; implant stickers/log completed."],
              ["Nursing/transfer", "Pre-op nursing checklist, valuables/fasting status, OT readiness.", "Nursing transfer note, vitals at transfer, drains/lines/catheters, SBAR handover to PACU."]
          ], col_widths=[120, 190, 190])
    filler(story, ss, "Documentation control", 24, "medical records")

    heading(story, ss, "10. CSSD and Sterilization")
    filler(story, ss, "CSSD process control", 24, "sterilization and instrument processing")
    heading(story, ss, "11. Medication Management in OT")
    filler(story, ss, "Medication safety rule", 20, "OT medication handling")
    heading(story, ss, "12. Biomedical Waste Management")
    filler(story, ss, "BMW segregation rule", 20, "biomedical waste")
    heading(story, ss, "13. Emergency Codes and Fire Safety")
    filler(story, ss, "Emergency response rule", 20, "hospital emergency preparedness")
    heading(story, ss, "14. Training and Audit")
    filler(story, ss, "Training/audit rule", 20, "quality assurance")
    heading(story, ss, "Appendix A - Detailed Control Register")
    filler(story, ss, "Appendix control", 175, "detailed operational control and audit evidence")
    para(story, ss, "End of document.")

    doc = doc_template(path)
    doc.build(story)
    return path



def generate_education():
    ss = styles()
    path = OUT_DIR / "03_educational_academic_regulations.pdf"
    story = []
    cover(story, ss,
          "Northbridge Institute of Technology - Academic Regulations &amp; Student Handbook",
          "Academic Rules, Examination Procedures, Placement, and Student Services (Fictional Sample)",
          [
              "<b>Document ID:</b> NIT-ACAD-REG-2026-01 | <b>Version:</b> 4.0 | <b>Effective date:</b> 01-Jul-2025 (Academic Year 2025-26)",
              "<b>Issued by:</b> Office of the Dean Academics | <b>Approved by:</b> Academic Council",
              "<b>Applies to:</b> All undergraduate B.Tech programs (all departments), students, faculty, HoDs, and administrative staff",
          ])

    heading(story, ss, "1. Institute Overview")
    para(story, ss, "Northbridge Institute of Technology (NIT-Northbridge), Pune, is a fictional autonomous institute used in this sample document. The institute offers B.Tech programs in Computer Engineering, Information Technology, Electronics &amp; Telecommunication, Mechanical Engineering, and Civil Engineering. The academic year has two semesters: Odd Semester (July-November) and Even Semester (January-May).")
    para(story, ss, "Key contacts: Examination Cell <b>examcell@northbridge.example</b> (ext. 1201), Dean Academics <b>dean.academics@northbridge.example</b> (ext. 1105), Training &amp; Placement Office <b>tpo@northbridge.example</b> (ext. 1400), Student Section <b>student.section@northbridge.example</b> (ext. 1210).")

    heading(story, ss, "2. Academic Calendar and Registration")
    para(story, ss, "Students must register for courses at the beginning of each semester by the published deadline. Registration requires fee payment, clearance of dues, and fulfillment of academic eligibility conditions.")
    bullets(story, ss, [
        "Semester registration window: first 5 working days of semester.",
        "Late registration with fee: up to 5 additional working days (late fee INR 1,000).",
        "Course add/drop: within 10 working days from semester start.",
        "Minimum credits per semester: 16. Maximum: 28 (including backlog courses where permitted)."
    ])
    filler(story, ss, "Registration rule", 24, "academic registration")

    heading(story, ss, "3. Attendance Requirements")
    para(story, ss, "A minimum of 75% attendance in each theory and lab course is required to be eligible for the End-Semester Examination (ESE). Attendance is calculated from the date of commencement of classes.")
    bullets(story, ss, [
        "Attendance below 75% and at or above 65%: may be condoned by HoD for genuine reasons (medical/representing institute) with supporting documents.",
        "Attendance below 65%: student is detained in that course and must repeat it; marked 'Detained (DE)' in result.",
        "Medical leave must be supported by medical certificate submitted within 7 days of resuming.",
        "Attendance for backlog students appearing only for exam is governed by backlog exam rules (see Section 8)."
    ])
    filler(story, ss, "Attendance rule", 22, "attendance administration")

    heading(story, ss, "4. Backlogs, Academic Progression, and Registration Eligibility")
    heading(story, ss, "4.1 Backlog Definition", level=2)
    para(story, ss, "A backlog is a course in which a student has failed to obtain the minimum passing criteria or was detained/absent. Backlog students must register for the backlog examination in the next available examination session.")
    heading(story, ss, "4.2 Eligibility to Register for Next Semester with Backlog", level=2)
    para(story, ss, "A student who has a backlog in one subject from the previous semester is eligible to register for the next semester, subject to the following conditions:")
    bullets(story, ss, [
        "The student may carry and register provisionally for the next semester if they have backlogs in not more than 2 subjects (credit backlog limit for progression).",
        "The student must register for the backlog examination in the next available examination session and pay the backlog exam fee.",
        "All tuition/semester fees must be paid and there must be no outstanding dues.",
        "The student must meet attendance requirements for current-semester courses; backlog does not exempt attendance.",
        "If CGPA falls below 5.0, the student is placed on Academic Probation and must meet the department mentor for an academic improvement plan.",
        "A backlog cannot be carried beyond the maximum duration of the program (6 years for 4-year B.Tech). Students exceeding maximum duration require Academic Council approval.",
        "Students with more than 2 backlog subjects may be permitted to register only with HoD recommendation and Dean Academics approval, and may be required to drop some current-semester credits."
    ])
    note(story, ss, "Example: A student with one backlog subject from the previous semester can register for the next semester, but must also register for that backlog exam in the next available session and satisfy fee/attendance/CGPA conditions.")
    filler(story, ss, "Progression rule", 24, "academic progression")

    heading(story, ss, "5. Examination Rules and Procedures")
    heading(story, ss, "5.1 Examination Form Submission", level=2)
    para(story, ss, "Students must submit the examination form through the exam portal before the published deadline. The Exam Cell publishes deadlines at least 21 days before exam commencement.")
    bullets(story, ss, [
        "Regular exam form: submit by deadline published in academic calendar; no late fee.",
        "Backlog exam form: submit in the same window; backlog exam fee INR 500 per subject.",
        "Hall ticket is issued only after form submission, fee payment, and eligibility confirmation."
    ])
    heading(story, ss, "5.2 Missed Examination Form Deadline (Medical Emergency / Late Submission)", level=2)
    para(story, ss, "If a student misses the examination form submission deadline because of a medical emergency, the following provision applies:")
    bullets(story, ss, [
        "Late submission within 7 calendar days after the deadline: allowed with late fee of INR 500, subject to submission of application and supporting documents.",
        "Late submission beyond 7 days and up to 14 days after the deadline: allowed only with late fee of INR 1,500 and written approval from the Controller of Examinations (CoE).",
        "For medical emergency: student must submit a medical certificate from a registered medical practitioner, a written application through the Department Head (HoD), HoD recommendation, and then obtain approval from the Controller of Examinations (CoE).",
        "After 14 days from the original deadline: no exam form is accepted except in an extraordinary case approved by the Academic Council.",
        "The student must also ensure attendance/eligibility requirements are met; late form submission does not waive eligibility rules."
    ], ordered=True)
    note(story, ss, "Medical emergency cases require: medical certificate + application through HoD + HoD recommendation + CoE approval. Late fees apply as per the window.")
    heading(story, ss, "5.3 Examination Malpractice", level=2)
    filler(story, ss, "Malpractice rule", 22, "examination discipline")

    heading(story, ss, "6. Evaluation and Grading")
    heading(story, ss, "6.1 Internal Assessment and End-Semester Examination", level=2)
    para(story, ss, "For theory courses, the final result is calculated by combining Internal Assessment (IA) and End-Semester Examination (ESE) marks as follows:")
    table(story, ss,
          ["Component", "Marks", "Details"],
          [
              ["Internal Assessment (IA)", "40", "Mid-semester test: 20 marks; assignments/quizzes: 10 marks; attendance/class participation: 10 marks."],
              ["End-Semester Examination (ESE)", "60", "University/institute end-semester written examination conducted by Exam Cell."],
              ["Total", "100", "IA (40) + ESE (60) = 100 marks."],
              ["Passing criteria (theory)", "Minimum 40% in ESE and 40% aggregate", "Student must score at least 24/60 in ESE and at least 40/100 overall (IA+ESE combined)."],
              ["Lab/practical courses", "100", "Internal: 60 marks (continuous evaluation, viva, journal); External: 40 marks (practical exam). Pass: 40% overall."],
              ["Project/Seminar", "As per rubric", "Phase-wise evaluation by guide, project coordinator, and panel; minimum 40% to pass."]
          ], col_widths=[130, 90, 280])
    para(story, ss, "Grades are awarded based on total marks: O (90-100), A+ (80-89), A (70-79), B+ (60-69), B (50-59), C (40-49), F (below 40/fail), DE (detained), AB (absent). SGPA and CGPA are computed on a 10-point scale.")
    filler(story, ss, "Grading rule", 22, "assessment and grading")

    heading(story, ss, "6.2 Revaluation of University Examination Paper", level=2)
    para(story, ss, "A student may apply for revaluation of an End-Semester Examination answer paper using the following procedure:")
    bullets(story, ss, [
        "Apply through the exam portal within <b>7 calendar days</b> of declaration of results.",
        "Revaluation fee: <b>INR 800 per subject</b>. Photocopy of answer sheet may be requested for <b>INR 300 per subject</b> (photocopy request must be made within 3 days of result).",
        "Submit the online revaluation form, upload/attach a copy of the marksheet/result, and pay the applicable fee through the portal.",
        "The Examination Cell (CoE office) verifies the application and forwards the answer script for revaluation by a different examiner.",
        "Revised marks are communicated within 30 days of the revaluation application deadline.",
        "Marks policy: if marks increase, the higher marks are awarded. If marks decrease by more than 10%, the script is referred to a third examiner and the average/closest decision is applied as per institute rule; frivolous challenges are discouraged.",
        "Revaluation is not available for practical/lab exams, internal assessment, or project evaluations unless specifically notified."
    ], ordered=True)
    filler(story, ss, "Result processing rule", 20, "examination cell")

    heading(story, ss, "7. Internship Policy")
    para(story, ss, "Students may complete internships during semester breaks or as per curriculum. To recognize an internship as an academic internship, the following documents and approvals are required:")
    bullets(story, ss, [
        "<b>Prior approval (before internship starts):</b> Submit Internship Approval Form (NIT-INT-01) signed by Faculty Mentor, Head of Department (HoD), and Training &amp; Placement (T&amp;P) Coordinator. The internship must be relevant to the program and minimum 4 weeks duration (or as specified in curriculum).",
        "<b>Company confirmation:</b> Offer/confirmation letter or email from company showing role, duration, start/end dates, and supervisor contact.",
        "<b>After completion - documents required:</b> internship completion certificate on company letterhead with dates and duration; internship report in format NIT-INT-02; student diary/logbook signed by industry supervisor; supervisor evaluation form (NIT-INT-03) signed by industry supervisor; faculty mentor evaluation.",
        "<b>Submission timeline:</b> Submit all documents within 15 days of semester start (or within 7 days of internship completion, whichever is later).",
        "<b>Evaluation:</b> Department internship committee reviews documents and may conduct a presentation/viva. T&amp;P Office verifies company authenticity where needed.",
        "Internship without prior approval may not be recognized for academic credit."
    ], ordered=True)
    filler(story, ss, "Internship administration rule", 20, "industry internship")

    heading(story, ss, "8. Eligibility Rules: Regular Students vs Backlog Students for Examinations")
    para(story, ss, "The following table compares examination eligibility rules for regular students and students appearing for backlog examinations.")
    table(story, ss,
          ["Rule area", "Regular students", "Students appearing for backlog examinations"],
          [
              ["Exam form", "Submit regular exam form by published deadline; no backlog fee.", "Submit backlog exam form in same/declared window; backlog exam fee INR 500 per subject."],
              ["Attendance requirement", "Minimum 75% attendance in each course required for ESE eligibility; condonation rules apply.", "If previously detained for low attendance, student must repeat course and meet attendance requirement. If eligible earlier but failed, attendance condition is considered satisfied for that attempt."],
              ["Internal assessment", "Must complete IA components (mid-sem test, assignments/quizzes, attendance/participation). IA marks carried as per rules.", "IA marks from the original attempt are carried forward where applicable. Student need not re-attend classes unless repeating due to detention."],
              ["Fee/dues", "Semester fee and exam fee as applicable.", "Backlog exam fee INR 500 per subject plus any outstanding dues must be cleared."],
              ["Hall ticket", "Issued after regular form, fee, and attendance/eligibility verification.", "Issued after backlog form, backlog fee payment, and eligibility verification."],
              ["Maximum attempts / duration", "Normal semester progression.", "Backlog must be cleared within maximum program duration (6 years for 4-year B.Tech)."],
              ["Result/grade", "Grade based on IA + ESE for the current attempt.", "Grade based on carried IA + backlog ESE (or as per applicable scheme); pass mark rules remain same."]
          ], col_widths=[120, 190, 190])
    filler(story, ss, "Examination eligibility rule", 24, "exam administration")

    heading(story, ss, "9. Placement Policy")
    heading(story, ss, "9.1 Eligibility for Campus Placement Activities", level=2)
    para(story, ss, "Students in final year who wish to participate in campus placement activities must meet the following eligibility requirements:")
    bullets(story, ss, [
        "Minimum CGPA of 6.0 at the time of placement registration (some recruiters may set a higher CGPA/branch criterion).",
        "No active disciplinary case or pending disciplinary action.",
        "Maximum 2 live backlogs allowed for placement registration. Any live backlog must be cleared before joining the company, as per recruiter conditions.",
        "Students with more than 2 live backlogs or CGPA below 6.0 are not eligible for campus placement drives but may register for placement assistance after clearing backlogs.",
        "Complete placement registration on the T&amp;P portal by the announced deadline and submit resume in approved format.",
        "Attend mandatory pre-placement training sessions; minimum 75% attendance in placement training sessions is required.",
        "Final-year students with an academic backlog must disclose backlog status honestly; offer may be conditional on clearing backlog before joining."
    ])
    heading(story, ss, "9.2 Placement Code of Conduct", level=2)
    filler(story, ss, "Placement rule", 24, "campus placement")

    heading(story, ss, "10. Project Guidelines")
    heading(story, ss, "10.1 Project Group Formation and Reviews", level=2)
    para(story, ss, "Final-year projects are conducted in groups of 3-4 students unless approved otherwise. Project reviews (Review-1, Review-2, Final) are scheduled by the department.")
    heading(story, ss, "10.2 Changing Project Group After Project Review", level=2)
    para(story, ss, "A student requesting to change project group after a project review must follow this official procedure:")
    bullets(story, ss, [
        "Submit Project Group Change Request Form (NIT-PRJ-05) to the Project Coordinator.",
        "Include reason for change, written consent of all members of the current group, and written acceptance by the receiving group and its project guide.",
        "Obtain approvals in order: Project Guide (current guide), Project Coordinator, and Head of Department (HoD).",
        "Change is allowed only within 10 calendar days of Review-1. Changes after Review-2 are not normally permitted except in exceptional cases approved by Dean Academics.",
        "The Project Coordinator documents work division, topic scope, and evaluation impact. The student remains responsible for completed deliverables and plagiarism compliance."
    ], ordered=True)
    filler(story, ss, "Project rule", 24, "final year project")

    heading(story, ss, "11. Student Discipline and Grievance")
    filler(story, ss, "Discipline rule", 22, "student conduct")
    heading(story, ss, "12. Library and Academic Facilities")
    filler(story, ss, "Library rule", 20, "academic facilities")
    heading(story, ss, "13. Fee Policy and Scholarships")
    filler(story, ss, "Fee rule", 20, "fees and scholarships")
    heading(story, ss, "Appendix A - Detailed Control Register")
    filler(story, ss, "Appendix control", 175, "detailed operational control and audit evidence")
    para(story, ss, "End of document.")

    doc = doc_template(path)
    doc.build(story)
    return path



def generate_it():
    ss = styles()
    path = OUT_DIR / "04_it_engineering_knowledge_base.pdf"
    story = []
    cover(story, ss,
          "Heliosoft Technologies Pvt. Ltd. - Engineering Knowledge Base",
          "Architecture, Operations, API, Security, and Developer Onboarding (Fictional Sample)",
          [
              "<b>Document ID:</b> HST-ENG-KB-2026-01 | <b>Version:</b> 2.4 | <b>Effective date:</b> 01-Mar-2026",
              "<b>Prepared by:</b> Platform Engineering | <b>Approved by:</b> Head of Engineering",
              "<b>Applies to:</b> Engineering, DevOps, QA, SRE, and Technical Support teams",
          ])

    heading(story, ss, "1. Platform Overview")
    para(story, ss, "Heliosoft Commerce Platform is a fictional microservices-based system used in this sample. Core services include API Gateway, Auth/IAM Service, Customer Service, Order Service, Payment Service (PayCore), Fraud/Risk Service, Notification Service, Ledger/Accounting Service, and Audit Log Service. Services communicate over REST/gRPC internally and publish domain events to Kafka.")
    para(story, ss, "Environments: dev, staging, production. Primary region: ap-south-1 (fictional). Source control: Git. CI/CD: Heliosoft Pipeline. Observability: logs, metrics, traces with correlation IDs.")

    heading(story, ss, "2. Payment Module (PayCore) Architecture")
    para(story, ss, "The Payment Service (PayCore) handles payment initiation, authorization, capture, refund, webhook processing, reconciliation, and payment status reporting. It is deployed as a stateless Kubernetes service with horizontal autoscaling.")
    heading(story, ss, "2.1 Components", level=2)
    table(story, ss,
          ["Component", "Responsibility"],
          [
              ["Payment API", "Receives create/capture/refund/status requests from API Gateway; validates request schema and idempotency key."],
              ["Payment Orchestrator", "Coordinates payment workflow: risk check, bank/PSP call, ledger posting, status update, event publish."],
              ["Risk/Fraud Adapter", "Calls Fraud/Risk Service for risk score before authorization/capture."],
              ["Bank Gateway Adapter", "Integrates with external PSP/bank APIs; handles timeouts/retries/circuit breaker."],
              ["Ledger Writer", "Sends posting instructions to Ledger/Accounting Service for successful/failed/refunded transactions."],
              ["Webhook Handler", "Receives PSP callbacks, verifies signature, updates transaction state idempotently."],
              ["Reconciliation Worker", "Consumes Kafka events and reconciles PSP settlement files with internal ledger records."],
              ["Payment PostgreSQL DB", "Stores transactions, idempotency keys, webhook events, reconciliation state."]
          ], col_widths=[140, 360])
    heading(story, ss, "2.2 Internal Services PayCore Communicates With", level=2)
    para(story, ss, "PayCore communicates with the following internal services:")
    table(story, ss,
          ["Internal service", "Purpose", "Interface"],
          [
              ["API Gateway", "Entry point for external/client requests; routes to Payment API.", "HTTPS/REST"],
              ["Auth/IAM Service", "JWKS/public keys for token validation; service identity token issuance.", "HTTPS/OIDC/JWKS"],
              ["Order Service", "Fetch order amount/currency/status; update order payment status.", "REST + Kafka events"],
              ["Customer Service", "Fetch customer profile, saved payment method metadata, billing contact.", "REST (internal)"],
              ["Fraud/Risk Service", "Obtain risk score/decision before payment authorization.", "REST (internal)"],
              ["Notification Service", "Send payment success/failure/refund notifications.", "Kafka event"],
              ["Ledger/Accounting Service", "Post financial entries for capture/refund/chargeback.", "REST + Kafka event"],
              ["Audit Log Service", "Store immutable audit records for sensitive payment actions.", "Kafka event"],
              ["Config Service", "Runtime feature flags and non-secret configuration.", "REST/config cache"]
          ], col_widths=[120, 250, 130])
    para(story, ss, "Asynchronous flow: PayCore publishes events (`payment.initiated`, `payment.authorized`, `payment.captured`, `payment.failed`, `payment.refunded`) to Kafka. Consumers include Order Service, Notification Service, Ledger Service, and Analytics.")
    filler(story, ss, "PayCore implementation note", 26, "payment service")

    heading(story, ss, "3. Authentication and Authorization")
    heading(story, ss, "3.1 Authentication Flow", level=2)
    bullets(story, ss, [
        "User authenticates with Heliosoft IAM (Auth/IAM Service) using username/password + MFA (if enabled).",
        "IAM issues an OAuth2/OIDC access token (JWT, short-lived 15 minutes) and refresh token (rotating, 7 days).",
        "Client sends request to API Gateway with `Authorization: Bearer <access_token>`.",
        "API Gateway validates JWT signature using IAM JWKS, checks issuer, audience, expiry (`exp`), not-before (`nbf`), and required scopes/roles.",
        "For internal service-to-service calls, services use mTLS and obtain a service access token via OAuth2 client credentials from IAM. The token includes service identity and scopes.",
        "Payment Service also performs defense-in-depth token validation using shared IAM JWKS middleware for direct internal calls and verifies scopes/roles required by the endpoint.",
        "Refresh tokens are exchanged at IAM token endpoint; revoked tokens are denied by IAM introspection/revocation list."
    ], ordered=True)
    para(story, ss, "<b>Where access tokens are validated:</b> Access tokens are validated at the <b>API Gateway</b> (primary enforcement point for north-south/external traffic) and additionally by <b>service middleware</b> (defense in depth) for internal/service-to-service requests. The Auth/IAM Service is the issuer and provides JWKS/introspection.")
    table(story, ss,
          ["Token type", "Typical TTL", "Validated where", "Notes"],
          [
              ["User access token (JWT)", "15 minutes", "API Gateway; service middleware for sensitive/internal endpoints", "Contains user id, tenant, roles, scopes."],
              ["Refresh token", "7 days (rotating)", "Auth/IAM Service token endpoint", "Stored hashed; rotated on use."],
              ["Service token (client credentials)", "30 minutes", "API Gateway/service middleware", "Used for service-to-service calls; scoped permissions."]
          ], col_widths=[130, 90, 170, 110])
    filler(story, ss, "Auth control", 24, "identity and access management")

    heading(story, ss, "4. API Documentation (Selected)")
    heading(story, ss, "4.1 Customer Service Endpoints", level=2)
    para(story, ss, "The Customer Service owns customer records. The following endpoints are responsible for creating and updating customer records:")
    table(story, ss,
          ["Method", "Endpoint", "Purpose", "Authentication/authorization"],
          [
              ["POST", "/api/v1/customers", "Create a new customer record.", "Bearer JWT required. Scope: `customers:write`. Service-to-service: `svc.customers.write`. Role `admin` or `support-agent` for internal console."],
              ["PUT", "/api/v1/customers/{customerId}", "Full update of an existing customer record (replaces mutable fields).", "Bearer JWT required. Scope: `customers:write`. Service-to-service: `svc.customers.write`. Role `admin` or `support-agent`."],
              ["PATCH", "/api/v1/customers/{customerId}", "Partial update of selected customer fields.", "Bearer JWT required. Scope: `customers:write`. Service-to-service: `svc.customers.write`. Role `admin` or `support-agent`."],
              ["GET", "/api/v1/customers/{customerId}", "Read customer record.", "Bearer JWT required. Scope: `customers:read`."]
          ], col_widths=[55, 160, 150, 135])
    para(story, ss, "All requests must include `X-Correlation-ID`. Write requests require idempotency key for create operations (`Idempotency-Key` header). Validation errors return HTTP 400; unauthorized 401; forbidden 403; not found 404.")
    filler(story, ss, "API rule", 24, "API standards")

    heading(story, ss, "5. Developer Environment Setup")
    para(story, ss, "Follow these steps to configure a new development machine for the PayCore project:")
    bullets(story, ss, [
        "Install prerequisites: Git 2.40+, Docker Desktop 4.x, Python 3.11+, Make, and access to Heliosoft Git/VPN.",
        "Clone repository: `git clone git@github.example.com:heliosoft/paycore-service.git` and `cd paycore-service`.",
        "Copy environment template: `cp .env.example .env` (Windows PowerShell: `Copy-Item .env.example .env`). Never commit `.env`.",
        "Start local dependencies: `docker compose up -d` (starts PostgreSQL, Kafka, Redis, mock IAM).",
        "Create virtual environment: `python -m venv .venv` and activate it.",
        "Install dependencies: `pip install -r requirements.txt` and `pip install -r requirements-dev.txt`.",
        "Run database migrations: `python scripts/migrate.py upgrade`.",
        "Seed local data (optional): `python scripts/seed_dev.py`.",
        "Run tests: `python -m pytest`.",
        "Start service: `python -m app.main` or `uvicorn app.main:app --reload --port 8082`."
    ], ordered=True)
    heading(story, ss, "5.1 Required Configuration Variables", level=2)
    table(story, ss,
          ["Variable", "Purpose", "Example (non-secret)"],
          [
              ["APP_ENV", "Environment name", "dev / staging / prod"],
              ["SERVICE_PORT", "HTTP port", "8082"],
              ["DATABASE_URL", "PostgreSQL connection string", "postgresql://paycore:***@localhost:5432/paycore"],
              ["KAFKA_BROKERS", "Kafka bootstrap servers", "localhost:9092"],
              ["REDIS_URL", "Redis cache", "redis://localhost:6379/0"],
              ["AUTH_JWKS_URL", "IAM JWKS endpoint for JWT validation", "http://localhost:8080/.well-known/jwks.json"],
              ["AUTH_ISSUER", "Expected token issuer", "https://iam.heliosoft.example"],
              ["AUTH_AUDIENCE", "Expected token audience", "paycore-api"],
              ["ORDER_SERVICE_URL", "Order Service base URL", "http://localhost:8081"],
              ["CUSTOMER_SERVICE_URL", "Customer Service base URL", "http://localhost:8083"],
              ["FRAUD_SERVICE_URL", "Fraud/Risk Service base URL", "http://localhost:8084"],
              ["NOTIFICATION_SERVICE_URL", "Notification Service base URL", "http://localhost:8085"],
              ["LEDGER_SERVICE_URL", "Ledger Service base URL", "http://localhost:8086"],
              ["LOG_LEVEL", "Logging level", "INFO"],
              ["PAYMENT_WEBHOOK_SECRET", "Webhook signature verification secret", "stored in secret manager in prod"]
          ], col_widths=[150, 170, 180])
    note(story, ss, "Never commit real secrets. Local `.env` is for development only. Production secrets come from the secret manager.")

    heading(story, ss, "6. Troubleshooting and Incident Response")
    heading(story, ss, "6.1 HTTP 500 Errors After Deployment - Checks Before Escalation", level=2)
    para(story, ss, "If the application returns HTTP 500 errors after the latest deployment, perform the following checks before escalating the issue:")
    bullets(story, ss, [
        "Confirm scope and impact: which endpoint(s), environment, start time, error rate, and affected users. Capture a sample request ID/correlation ID.",
        "Check deployment status: verify the deployed build version/image tag, rollout status, pod health, and whether canary/partial rollout is failing.",
        "Check health endpoints: `/health/live` and `/health/ready`. If readiness fails, inspect dependency checks (DB, Kafka, Redis, IAM).",
        "Review application logs and stack traces for the failing request ID/correlation ID. Look for unhandled exceptions, null references, schema errors, or timeout errors.",
        "Check recent configuration/environment variable changes: missing/incorrect env vars, secret mount failures, wrong service URLs, feature flag changes.",
        "Verify database connectivity and migrations: DB reachable, connection pool saturation, migration applied/compatible with running code, locked transactions.",
        "Check dependent internal service availability: Order Service, Customer Service, Auth/IAM, Fraud/Risk, Notification, Ledger. Confirm DNS/service discovery and network policies.",
        "Check Kafka/Redis connectivity and consumer lag if workflow depends on async events.",
        "Check infrastructure/resource limits: CPU/memory throttling, OOMKilled pods, disk pressure, certificate expiry.",
        "If issue is caused by new release and impact is high, initiate rollback/canary halt per deployment policy. Escalate only after collecting timestamp, correlation ID, endpoint, build version, logs, metrics, and reproduction steps."
    ], ordered=True)
    filler(story, ss, "Troubleshooting note", 24, "operations")

    heading(story, ss, "7. Deployment and Rollback")
    heading(story, ss, "7.1 Production Rollback Procedure", level=2)
    para(story, ss, "If a production deployment introduces a critical bug, use the following rollback procedure:")
    bullets(story, ss, [
        "Declare incident and assign incident commander. Pause/stop canary rollout immediately.",
        "Identify last known good release (previous stable image tag/build) and confirm rollback scope.",
        "Trigger rollback pipeline to redeploy the previous stable image tag to production. Do not deploy untested hotfixes directly.",
        "Run post-rollback smoke tests: health endpoints, critical payment create/capture/refund flows, auth validation, and key dashboards.",
        "Verify metrics and logs: error rate, latency, success rate, and customer impact. Confirm incident stabilization.",
        "Database migration handling: roll back schema migration only if a backward-compatible down migration was planned and approved. If migration is not safely reversible, keep schema compatible and apply a forward hotfix.",
        "Notify stakeholders (engineering, support, product, on-call manager) with incident timeline, impact, rollback status, and next steps.",
        "Create incident record/postmortem ticket with root cause, contributing factors, and corrective actions."
    ], ordered=True)
    filler(story, ss, "Deployment rule", 24, "release management")

    heading(story, ss, "8. User-Management Module Schema Changes")
    para(story, ss, "The user-management module schema was updated in version 2.4. The table below summarizes documented changes between previous and current versions.")
    table(story, ss,
          ["Area", "Previous version (v2.3)", "Current version (v2.4)"],
          [
              ["users.full_name", "Column named `fullname` (varchar 100).", "Renamed to `full_name` (varchar 120)."],
              ["users.phone_number", "Not present.", "Added `phone_number` (varchar 20, nullable)."],
              ["users.mfa_enabled", "Not present.", "Added `mfa_enabled` (boolean, default false)."],
              ["users.last_login_at", "Not present.", "Added `last_login_at` (timestamptz, nullable)."],
              ["users.email index", "Non-unique index on email.", "Unique index/constraint on `users.email`."],
              ["Role storage", "Single `users.role` column (varchar).", "Replaced by `user_roles` table (user_id, role_id, assigned_at) for many-to-many roles."],
              ["Password reset", "Reset tokens stored in application cache.", "Added `password_reset_tokens` table (token_hash, user_id, expires_at, used_at) for auditable reset flow."],
              ["Audit fields", "Only `created_at`.", "Added `updated_at` and `updated_by` on users table."]
          ], col_widths=[110, 195, 195])
    para(story, ss, "Migration note: v2.4 migration backfills `user_roles` from legacy `users.role` before dropping the old column. Services must deploy with backward-compatible reads during rollout window.")
    filler(story, ss, "Schema governance rule", 24, "database change management")

    heading(story, ss, "9. Security Guidelines")
    heading(story, ss, "9.1 API Keys and Database Credentials", level=2)
    para(story, ss, "Security guidelines for storing and managing API keys and database credentials across development and production environments:")
    bullets(story, ss, [
        "Never hard-code secrets in source code, tests, Dockerfiles, or CI logs.",
        "Development: store secrets in local `.env` file (excluded by `.gitignore`) or local secret store; use non-production credentials only.",
        "Production/staging: store secrets in an approved secret manager/vault (e.g., HashiCorp Vault/KMS-backed secret manager). Applications fetch secrets at startup/runtime via secure mechanism.",
        "Use separate credentials per environment (dev/staging/prod) and per service (least privilege). No shared production DB credentials across unrelated services.",
        "Database credentials: use managed DB users with minimum required permissions; prefer IAM-based/short-lived credentials where supported; rotate regularly.",
        "API keys: issue per integration, restrict scope/IP where possible, rotate on schedule and immediately on suspected exposure; revoke unused keys.",
        "Do not print secrets in logs, error messages, or tickets. Mask sensitive values in observability tools.",
        "Access to production secrets requires approved access, MFA, and audit logging. Secret access is reviewed quarterly.",
        "CI/CD pipelines receive secrets through protected pipeline secret stores; pull requests from forks must not access production secrets."
    ])
    filler(story, ss, "Security control", 28, "application security")
    heading(story, ss, "10. Observability and SRE")
    filler(story, ss, "Observability rule", 24, "logging and monitoring")
    heading(story, ss, "11. Change Management")
    filler(story, ss, "Change management rule", 22, "engineering governance")
    heading(story, ss, "Appendix A - Detailed Control Register")
    filler(story, ss, "Appendix control", 175, "detailed operational control and audit evidence")
    para(story, ss, "End of document.")

    doc = doc_template(path)
    doc.build(story)
    return path



def generate_legal_finance_research():
    ss = styles()
    path = OUT_DIR / "05_legal_finance_research_compendium.pdf"
    story = []
    cover(story, ss,
          "Meridian Advisory Group - Contracts, Finance Policies &amp; Research Compendium",
          "Legal Agreements, Financial Controls, Project Reports, and RAG Research Notes (Fictional Sample)",
          [
              "<b>Document ID:</b> MAG-COMP-2026-01 | <b>Version:</b> 1.3 | <b>Effective date:</b> 01-Apr-2026",
              "<b>Prepared by:</b> Legal, Finance &amp; Research Operations | <b>Approved by:</b> Chief Compliance Officer",
              "<b>Classification:</b> Internal - Demo Sample (fictional content)",
          ])

    heading(story, ss, "1. Document Map")
    para(story, ss, "This compendium contains fictional sample materials used for RAG demonstration: vendor/client contracts, a finance approval policy, project reports, and research summaries. Section references are labeled clearly so questions can be traced to source sections.")
    bullets(story, ss, [
        "Section 2: Vendor Service Agreement VSA-2025-011 (current)",
        "Section 3: Vendor Service Agreement VSA-2024-011 (previous version)",
        "Section 4: Maintenance Services Agreement MSA-2025-032",
        "Section 5: Supply Contract Agreement SCA-2026-003",
        "Section 6: Software License Agreement SLA-2024-077",
        "Section 7: Office Lease Agreement OLA-2023-009",
        "Section 8: Consulting Agreement CA-2026-004",
        "Section 9: Financial Policy FP-FIN-07 - Expenditure Approval and Delegation of Authority",
        "Section 10: Project Reports (PRJ-2026-014, PRJ-2025-009)",
        "Section 11: Research Paper Summaries (RAG retrieval accuracy)"
    ])

    # 2. VSA-2025-011 current
    heading(story, ss, "2. Vendor Service Agreement (Current) - VSA-2025-011")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Client) and Orion Digital Services Pvt. Ltd. (Vendor). <b>Effective date:</b> 01-Jun-2025. <b>Term:</b> 12 months, ending 31-May-2026.")
    heading(story, ss, "2.1 Scope and Delivery", level=2)
    para(story, ss, "Vendor shall provide application support, enhancement, and managed services as per Statement of Work SOW-11. Milestone delivery dates are specified in Annexure A.")
    heading(story, ss, "2.2 Vendor Obligations If Delivery Deadline Is Missed", level=2)
    para(story, ss, "If the Vendor misses an agreed project delivery deadline specified in Annexure A or an approved change order, the Vendor has the following obligations:")
    bullets(story, ss, [
        "Notify the Client in writing within 24 hours of becoming aware of the delay, stating cause, impact, and expected revised delivery date.",
        "Submit a written recovery plan within 2 business days, including corrective actions, additional resources, and revised milestones.",
        "Provide daily progress updates to the Client Project Manager until the delayed milestone is delivered.",
        "Allocate additional qualified resources at no extra cost to recover the schedule where delay is attributable to Vendor.",
        "Pay service credits/penalty of 0.5% of the delayed milestone value per week of delay, up to a maximum of 10% of the delayed milestone value.",
        "Continue support and handover obligations without interruption; delay does not waive acceptance or quality requirements.",
        "If delay exceeds 30 calendar days beyond the agreed deadline and is not caused by Client delay or force majeure, the Client may terminate the affected SOW or agreement for cause under Section 2.5."
    ], ordered=True)
    heading(story, ss, "2.3 Payment Terms (VSA-2025-011)", level=2)
    bullets(story, ss, [
        "Invoices submitted monthly in arrears with timesheets/milestone acceptance.",
        "Payment due within 30 days of receipt of valid undisputed invoice (Net 30).",
        "Disputed invoice portion may be withheld; undisputed portion paid on time.",
        "Late payment interest: 1.0% per month on undisputed overdue amounts after 15-day grace notice.",
        "Expenses reimbursable only with prior written approval."
    ])
    heading(story, ss, "2.4 Penalty / Service Credits (VSA-2025-011)", level=2)
    bullets(story, ss, [
        "Delivery delay penalty: 0.5% of delayed milestone value per week, cap 10% of delayed milestone value.",
        "SLA uptime below 99.5% monthly: service credit 2% of monthly fee; below 99.0%: 5%.",
        "Critical security incident caused by Vendor negligence: remediation at Vendor cost plus actual substantiated damages subject to liability cap."
    ])
    heading(story, ss, "2.5 Term and Termination (VSA-2025-011)", level=2)
    bullets(story, ss, [
        "<b>Automatic renewal:</b> This agreement automatically renews for successive 1-year terms unless either party gives written notice of non-renewal at least 60 days before the renewal date.",
        "Termination for convenience: either party may terminate for convenience with 30 days written notice.",
        "Termination for cause/material breach: either party may terminate if the other materially breaches and fails to cure within 15 days of written notice (10 days for payment breach).",
        "Immediate termination: for insolvency, bankruptcy, fraud, illegal activity, or material data-protection breach.",
        "Upon termination: Vendor shall return Client data, complete handover, and cease use of confidential information."
    ])
    heading(story, ss, "2.6 Liability and Confidentiality (VSA-2025-011)", level=2)
    para(story, ss, "Liability cap: Vendor's aggregate liability is capped at 12 months of fees paid/payable under the applicable SOW in the 12 months preceding the claim, except for fraud, willful misconduct, IP infringement indemnity, confidentiality breach, or data-protection breach where cap is 24 months of fees. Confidentiality survives 3 years after termination.")
    filler(story, ss, "VSA-2025-011 clause", 24, "vendor service agreement terms")

    # 3. previous VSA
    heading(story, ss, "3. Vendor Service Agreement (Previous Version) - VSA-2024-011")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Client) and Orion Digital Services Pvt. Ltd. (Vendor). <b>Effective date:</b> 01-Jun-2024. <b>Term:</b> 12 months, ended 31-May-2025. This is the previous version superseded by VSA-2025-011.")
    heading(story, ss, "3.1 Key Terms (VSA-2024-011)", level=2)
    bullets(story, ss, [
        "Payment terms: invoices monthly in arrears; payment due within 45 days of receipt of valid invoice (Net 45). Late payment interest 0.75% per month after 30-day grace.",
        "Penalty: delivery delay penalty 0.25% of delayed milestone value per week, cap 5%. SLA credits similar but reporting monthly.",
        "Automatic renewal: renews for successive 1-year terms unless either party gives 45 days written notice before renewal date.",
        "Termination for convenience: either party may terminate with 60 days written notice.",
        "Termination for cause/material breach: cure period 30 days after written notice (15 days for payment breach).",
        "Immediate termination: insolvency, fraud, illegal activity.",
        "Liability cap: aggregate liability capped at 6 months of fees paid/payable in the preceding 12 months; confidentiality/data-protection carve-out capped at 12 months fees.",
        "Confidentiality survives 2 years after termination."
    ])
    filler(story, ss, "VSA-2024-011 clause", 22, "previous vendor agreement terms")

    heading(story, ss, "3.2 Key Differences: VSA-2025-011 (Current) vs VSA-2024-011 (Previous)", level=2)
    table(story, ss,
          ["Area", "VSA-2024-011 (Previous)", "VSA-2025-011 (Current)"],
          [
              ["Payment deadline", "Net 45 days from receipt of valid invoice.", "Net 30 days from receipt of valid undisputed invoice."],
              ["Late payment interest", "0.75% per month after 30-day grace.", "1.0% per month on undisputed overdue amounts after 15-day grace notice."],
              ["Delivery delay penalty", "0.25% of delayed milestone value per week, cap 5%.", "0.5% of delayed milestone value per week, cap 10%."],
              ["Liability cap", "6 months of fees (12-month lookback); confidentiality/data-protection carve-out 12 months fees.", "12 months of fees (12-month lookback); fraud/willful misconduct/IP/confidentiality/data-protection carve-out 24 months fees."],
              ["Termination for convenience", "60 days written notice by either party.", "30 days written notice by either party."],
              ["Termination for cause cure period", "30 days (15 days for payment breach).", "15 days (10 days for payment breach)."],
              ["Automatic renewal notice", "45 days before renewal date.", "60 days before renewal date."],
              ["Confidentiality survival", "2 years after termination.", "3 years after termination."]
          ], col_widths=[115, 190, 195])

    # 4. MSA
    heading(story, ss, "4. Maintenance Services Agreement - MSA-2025-032")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Client) and Northshore Facilities Management Ltd. (Vendor). <b>Effective date:</b> 01-Aug-2025. <b>Term:</b> 24 months.")
    heading(story, ss, "4.1 Payment Terms (MSA-2025-032)", level=2)
    bullets(story, ss, [
        "Fixed quarterly fee invoiced at start of quarter; payment due within 15 days of invoice (Net 15).",
        "Ad-hoc repairs above included scope require pre-approved work order; payment within 30 days of completion sign-off.",
        "Late payment interest: 0.5% per month after 10-day grace."
    ])
    heading(story, ss, "4.2 Penalty Clauses (MSA-2025-032)", level=2)
    bullets(story, ss, [
        "Missed preventive maintenance visit: penalty INR 5,000 per missed visit.",
        "Critical equipment downtime beyond 4-hour response SLA: penalty INR 2,000 per hour up to monthly fee cap.",
        "Failure to submit monthly maintenance report: INR 1,000 per delayed report."
    ])
    heading(story, ss, "4.3 Termination (MSA-2025-032)", level=2)
    bullets(story, ss, [
        "No automatic renewal; agreement expires at end of term unless renewed by written amendment.",
        "Termination for convenience: Client may terminate with 45 days notice; Vendor with 60 days notice.",
        "Termination for cause: material breach with 15-day cure period; repeated SLA failures (3 consecutive months) constitute material breach.",
        "Immediate termination for safety violation, fraud, or abandonment of service."
    ])
    filler(story, ss, "MSA-2025-032 clause", 20, "maintenance agreement")

    # 5. SCA
    heading(story, ss, "5. Supply Contract Agreement - SCA-2026-003")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Buyer) and Vertex Office Supplies Pvt. Ltd. (Vendor). <b>Effective date:</b> 15-Jan-2026. <b>Term:</b> 12 months.")
    heading(story, ss, "5.1 Payment Terms (SCA-2026-003)", level=2)
    bullets(story, ss, [
        "Payment due within 45 days of delivery and acceptance of goods with valid invoice (Net 45).",
        "Advance payment not permitted except for custom orders with Finance approval.",
        "Late payment interest: RBI base rate + 2% per annum on overdue undisputed amount."
    ])
    heading(story, ss, "5.2 Penalty Clauses (SCA-2026-003)", level=2)
    bullets(story, ss, [
        "Late delivery: 1% of purchase order value per week of delay, maximum 10% of PO value.",
        "Defective/non-conforming goods: Vendor must replace within 7 days at no cost; repeated defects may trigger termination.",
        "Wrong quantity/short shipment: Vendor bears return/reshipment cost."
    ])
    heading(story, ss, "5.3 Termination (SCA-2026-003)", level=2)
    bullets(story, ss, [
        "No automatic renewal; expires at term end.",
        "Termination for convenience: 30 days written notice by Buyer.",
        "Termination for cause: material breach with 10-day cure period.",
        "Immediate termination for counterfeit goods, fraud, or regulatory violation."
    ])
    filler(story, ss, "SCA-2026-003 clause", 20, "supply contract")

    heading(story, ss, "5.4 Comparison: Payment Terms and Penalty Clauses (Three Vendor Agreements)", level=2)
    table(story, ss,
          ["Area", "VSA-2025-011 (Orion Digital Services - IT services)", "MSA-2025-032 (Northshore Facilities - maintenance)", "SCA-2026-003 (Vertex Office Supplies - supply)"],
          [
              ["Payment due", "Net 30 days from receipt of valid undisputed invoice.", "Fixed quarterly fee Net 15 days; ad-hoc repairs Net 30 days after completion sign-off.", "Net 45 days after delivery and acceptance with valid invoice."],
              ["Invoice basis", "Monthly in arrears with timesheets/milestone acceptance.", "Quarterly in advance/start of quarter; ad-hoc work order based.", "On delivery and acceptance of goods."],
              ["Late payment interest", "1.0% per month on undisputed overdue amounts after 15-day grace notice.", "0.5% per month after 10-day grace.", "RBI base rate + 2% per annum on overdue undisputed amount."],
              ["Delay/penalty", "Delivery delay: 0.5% of delayed milestone value per week, cap 10%. SLA credits 2%-5% monthly fee.", "Missed PM visit INR 5,000/visit; downtime beyond 4-hour SLA INR 2,000/hour up to monthly fee cap; late report INR 1,000.", "Late delivery: 1% of PO value per week, max 10%. Defective goods replacement at no cost."],
              ["Expense/advance", "Expenses reimbursable only with prior written approval.", "Ad-hoc repairs require pre-approved work order.", "Advance payment not permitted except custom orders with Finance approval."]
          ], col_widths=[90, 140, 135, 135])

    # 6. SLA software license
    heading(story, ss, "6. Software License Agreement - SLA-2024-077")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Customer) and CloudNova Software Ltd. (Licensor). <b>Effective date:</b> 01-Sep-2024. <b>Term:</b> 12 months.")
    bullets(story, ss, [
        "<b>Automatic renewal:</b> Automatically renews annually unless either party gives written notice of non-renewal at least 30 days before the renewal date.",
        "Termination for convenience: Customer may terminate for convenience with 30 days written notice; fees already paid for current term are non-refundable unless otherwise stated.",
        "Termination for cause/material breach: either party may terminate if the other materially breaches and fails to cure within 30 days of written notice.",
        "Termination for non-payment: Licensor may terminate/suspend for undisputed payment overdue by more than 10 days after notice.",
        "Immediate termination for IP misuse, unlawful use, or insolvency.",
        "On termination: Customer must stop use and return/delete confidential materials; Licensor provides data export for 30 days."
    ])
    filler(story, ss, "SLA-2024-077 clause", 20, "software license agreement")

    # 7. OLA
    heading(story, ss, "7. Office Lease Agreement - OLA-2023-009")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Tenant) and Silvercrest Properties LLP (Landlord). <b>Effective date:</b> 01-Apr-2023. <b>Term:</b> 3 years.")
    bullets(story, ss, [
        "<b>Automatic renewal:</b> Automatically renews for 1 additional year unless either party gives written notice of non-renewal at least 90 days before expiry/renewal date.",
        "Termination for cause/material breach: either party may terminate if other materially breaches and fails to cure within 30 days of written notice; rent non-payment cure period 15 days.",
        "Termination for destruction/unfit premises: either party may terminate if premises are substantially damaged and not restored within 90 days.",
        "No early termination for convenience except by mutual written agreement or as specified in special exit clause (6 months notice plus exit fee equal to 2 months rent).",
        "On termination: Tenant vacates, returns keys, restores premises to agreed condition (fair wear and tear excepted)."
    ])
    filler(story, ss, "OLA-2023-009 clause", 20, "office lease agreement")

    # 8. CA no auto renewal
    heading(story, ss, "8. Consulting Agreement - CA-2026-004")
    para(story, ss, "<b>Parties:</b> Meridian Advisory Group (Client) and Aanya Mehta Consulting (Consultant). <b>Effective date:</b> 01-Feb-2026. <b>Term:</b> Fixed term 6 months ending 31-Jul-2026.")
    bullets(story, ss, [
        "<b>No automatic renewal:</b> This fixed-term agreement does not automatically renew. Any extension requires a written amendment signed by both parties.",
        "Termination for convenience: either party may terminate with 15 days written notice.",
        "Termination for cause: material breach with 7-day cure period.",
        "Payment: monthly on deliverable acceptance, Net 15."
    ])
    filler(story, ss, "CA-2026-004 clause", 18, "consulting agreement")

    # 9. Finance policy
    heading(story, ss, "9. Financial Policy FP-FIN-07: Expenditure Approval and Delegation of Authority")
    para(story, ss, "This financial policy document describes approval limits for different expenditure categories and identifies who is authorized to approve each category. It applies to all departments and projects.")
    table(story, ss,
          ["Expenditure category", "Approval limit (per transaction)", "Authorized approver", "Additional condition"],
          [
              ["Office supplies / consumables", "Up to INR 25,000", "Department Manager", "Budget availability confirmed."],
              ["Office supplies / consumables", "INR 25,001 - INR 100,000", "Function Head + Finance Manager", "Two quotes for amounts above INR 50,000."],
              ["IT equipment and software", "Up to INR 100,000", "IT Manager + Finance Manager", "Asset register entry required."],
              ["IT equipment and software", "INR 100,001 - INR 500,000", "Head of IT + Finance Controller", "Vendor security review for software."],
              ["Professional services / consulting", "Up to INR 200,000", "Function Head + Finance Manager", "SOW and contract required."],
              ["Professional services / consulting", "INR 200,001 - INR 1,000,000", "Director + Finance Controller", "Legal review required."],
              ["Capital expenditure", "Up to INR 500,000", "Finance Controller + COO", "Capex budget and ROI note required."],
              ["Capital expenditure", "Above INR 1,000,000", "CFO + CEO (Board notification above INR 5,000,000)", "Board/committee approval as per threshold."],
              ["Travel and employee reimbursement", "Within policy limits", "Line Manager + Finance Accounts Payable verification", "As per travel policy."],
              ["Emergency expenditure", "Up to INR 200,000", "COO (post-facto Finance Controller ratification within 2 business days)", "Emergency justification memo required."]
          ], col_widths=[120, 100, 150, 130])
    para(story, ss, "All approvals must be recorded in the ERP workflow. Split transactions to bypass approval limits are prohibited. Finance conducts quarterly compliance sampling.")
    filler(story, ss, "Finance control", 26, "expenditure governance")

    # 10. Project reports
    heading(story, ss, "10. Project Reports")
    heading(story, ss, "10.1 Project Status Report - PRJ-2026-014 (Client Portal Modernization)", level=2)
    para(story, ss, "<b>Project code:</b> PRJ-2026-014. <b>Project name:</b> Client Portal Modernization. <b>Reporting period:</b> Q1 2026 (Jan-Mar 2026). <b>Status:</b> Amber.")
    bullets(story, ss, [
        "PRJ-2026-014 kicked off on 10-Jan-2026 with vendor onboarding completed on 20-Jan-2026.",
        "Milestone 1 (requirements and UX sign-off) was delayed by 8 days due to late stakeholder feedback; revised completion 18-Feb-2026.",
        "Milestone 2 (API integration) is in progress; 70% complete as of 31-Mar-2026.",
        "An unresolved security vulnerability was identified in the file upload module (outdated dependency CVE-2025-44120, medium severity). Mitigation measures documented: temporary WAF rule blocking malicious file patterns, external upload feature disabled in staging, dependency patch scheduled by 15-Apr-2026, security retest required before production release.",
        "Budget consumed: 42% of approved budget. No change request approved.",
        "Next update: Steering Committee review on 10-Apr-2026; PRJ-2026-014 remains Amber until vulnerability is remediated and Milestone 2 is closed."
    ])
    heading(story, ss, "10.2 Risk &amp; Compliance Report - PRJ-2026-014 Extract", level=2)
    para(story, ss, "Project PRJ-2026-014 (Client Portal Modernization) risk register extract:")
    table(story, ss,
          ["Risk ID", "Project", "Description", "Status", "Mitigation"],
          [
              ["R-14-03", "PRJ-2026-014", "Delay in stakeholder sign-off affecting downstream milestones.", "Open", "Weekly sign-off checkpoint; escalation to sponsor after 3 business days."],
              ["R-14-07", "PRJ-2026-014", "Unresolved security vulnerability in file upload module (CVE-2025-44120).", "Open", "WAF rule applied; external upload disabled; dependency patch by 15-Apr-2026; security retest before release."],
              ["R-14-08", "PRJ-2026-014", "Key developer attrition risk.", "Mitigated", "Knowledge transfer completed; backup developer assigned."]
          ], col_widths=[60, 70, 170, 60, 140])

    heading(story, ss, "10.3 Project Status Report - PRJ-2025-009 (HR Analytics Dashboard)", level=2)
    para(story, ss, "<b>Project code:</b> PRJ-2025-009. <b>Project name:</b> HR Analytics Dashboard. <b>Reporting period:</b> Q4 2025. <b>Status:</b> Amber.")
    bullets(story, ss, [
        "PRJ-2025-009 delivered Milestone 3 but user acceptance testing identified performance issues.",
        "An unresolved security vulnerability was reported: broken access control in report export endpoint (missing role check). Mitigation measures documented: temporary RBAC restriction limiting export to admin role only, manual access review of exported reports, patch planned in release 1.4.2 by 20-Jan-2026, penetration retest after fix.",
        "Project moved to maintenance after patch release."
    ])
    heading(story, ss, "10.4 Security Assessment Report - PRJ-2025-009", level=2)
    para(story, ss, "Security assessment found one unresolved access-control issue at report close: broken access control on /reports/export endpoint. Mitigation: temporary admin-only restriction, manual audit of export logs, hotfix release 1.4.2, and post-fix retest. Issue closed after verification in Feb 2026 (documented in closure note).")
    filler(story, ss, "Project reporting rule", 22, "PMO governance")

    # 11. Research summaries
    heading(story, ss, "11. Research Paper Summaries: Improving Retrieval Accuracy in RAG Systems")
    para(story, ss, "The following summaries are fictionalized abstracts/notes for demo purposes, representing common RAG research themes.")

    heading(story, ss, "11.1 Paper A: Hybrid Dense-Sparse Retrieval for Enterprise RAG (Sharma &amp; Iyer, 2025)", level=2)
    para(story, ss, "<b>Approach proposed:</b> Combine dense vector retrieval (semantic embeddings) with sparse BM25 keyword retrieval using reciprocal rank fusion (RRF). Add metadata filters (document type, date, department) before reranking.")
    para(story, ss, "<b>Findings:</b> Hybrid retrieval improved Recall@10 by 14% over dense-only retrieval on enterprise policy documents.")
    para(story, ss, "<b>Limitations identified:</b> Higher latency due to dual retrieval; requires tuning fusion weights per domain; metadata quality affects filter usefulness; does not fully eliminate hallucinations in generation.")

    heading(story, ss, "11.2 Paper B: Cross-Encoder Reranking and Query Rewriting in RAG (Li et al., 2025)", level=2)
    para(story, ss, "<b>Approach proposed:</b> Use LLM-based query rewriting/decomposition for complex questions and a cross-encoder reranker to reorder top-k retrieved chunks before prompt construction.")
    para(story, ss, "<b>Findings:</b> Reranking improved answer relevance and citation precision; query decomposition helped multi-hop questions.")
    para(story, ss, "<b>Limitations identified:</b> Additional compute cost and latency from reranker and rewrite step; query rewriting can drift from user intent; reranker performance depends on training domain; small-context models may still miss evidence.")

    heading(story, ss, "11.3 Paper C: Chunking, Citation Grounding, and Evaluation for Trustworthy RAG (Deshpande &amp; Rao, 2026)", level=2)
    para(story, ss, "<b>Approach proposed:</b> Adaptive chunking based on document structure, citation-aware prompting requiring source markers, and retrieval evaluation using faithfulness/groundedness metrics.")
    para(story, ss, "<b>Findings:</b> Structure-aware chunking improved retrieval precision for policy/procedure documents; citation-aware prompts reduced unsupported claims in human evaluation.")
    para(story, ss, "<b>Limitations identified:</b> Evaluation remains difficult and dataset-dependent; citation markers can be misused by models; chunking strategy is domain-specific; no approach guarantees zero hallucinations.")

    filler(story, ss, "Research note", 24, "RAG evaluation and governance")
    heading(story, ss, "Appendix A - Detailed Control Register")
    filler(story, ss, "Appendix control", 175, "detailed operational control and audit evidence")
    para(story, ss, "End of document.")

    doc = doc_template(path)
    doc.build(story)
    return path



def generate_questions_pdf():
    ss = styles()
    path = OUT_DIR / "00_demo_questions.pdf"
    story = []
    cover(story, ss,
          "Private AI Knowledge Assistant - Demo Questions",
          "Sample questions for 5 domain documents (use after uploading the corresponding PDFs)",
          [
              "<b>Document ID:</b> DEMO-Q-2026-01 | <b>Version:</b> 1.0",
              "<b>Purpose:</b> Presentation/demo question set for the RAG project",
          ])
    para(story, ss, "Upload the matching domain PDF(s) in the app, then ask these questions. Questions marked as comparisons/multi-document are best asked with the relevant document(s) selected.")

    sections = [
        ("1. Corporate Companies - HR & Employee Knowledge Assistant (01_corporate_hr_policies.pdf)", [
            "I am planning a 5-day business trip to Bangalore. What expenses can I claim, and what supporting documents do I need to submit after returning?",
            "I have exhausted my casual leaves but need three more days off due to a personal emergency. According to company policy, what alternatives are available?",
            "I submitted my travel reimbursement claim two weeks ago, but it has not been approved. What is the official reimbursement approval process, and which department should I contact?",
            "I am relocating from Pune to Mumbai for a company-approved transfer. Does the company provide relocation assistance, and what expenses are covered?",
            "I want to work from home for two weeks due to a medical situation. What is the approval procedure, and does the policy mention any restrictions?",
            "What is the difference between the probation-period benefits and the benefits available to permanent employees?",
            "If an employee resigns without completing the notice period, what does the company policy say about notice-period recovery and final settlement?",
            "Compare the company's domestic and international travel reimbursement policies. Which expense categories have different limits?",
        ]),
        ("2. Hospitals - Medical & Administrative Documentation Assistant (02_hospital_clinical_admin_sop.pdf)", [
            "What is the documented procedure for preparing an operation theatre before an elective orthopaedic surgery?",
            "According to the hospital's infection-control SOP, what cleaning and disinfection steps must be completed between two surgical procedures?",
            "Our orthopaedic department has received a new implant shipment. What is the documented procedure for checking, recording, and storing the implants?",
            "What steps should the nursing staff follow when a surgical instrument is found damaged or missing during the instrument count?",
            "What is the hospital's procedure for reporting and documenting an adverse event that occurs during a surgical procedure?",
            "Which department is responsible for maintaining operation-theatre equipment, and what does the maintenance schedule specify?",
            "What documentation is required before transferring a patient from the operation theatre to the recovery room?",
            "Compare the hospital's pre-operative and post-operative documentation requirements. Which records must be completed by the responsible staff?",
        ]),
        ("3. Educational Institutions - College Knowledge Assistant (03_educational_academic_regulations.pdf)", [
            "I have a backlog in one subject from the previous semester. According to the academic regulations, am I eligible to register for the next semester, and are there any conditions?",
            "I missed the examination form submission deadline because of a medical emergency. Is there a provision for late submission, and what approval process must I follow?",
            "I am currently in my final year and have an academic backlog. What are the eligibility requirements for appearing in campus placement activities?",
            "I completed an internship during the semester break. What documents and approvals are required for the college to recognize it as an academic internship?",
            "I want to apply for a revaluation of my university examination paper. What is the application procedure, deadline, and applicable fee?",
            "According to the current academic regulations, how are internal assessment marks and end-semester examination marks combined to calculate the final result?",
            "I am changing my project group after the project review. What is the official procedure for changing group members, and whose approval is required?",
            "Compare the examination eligibility rules for regular students and students appearing for backlog examinations.",
        ]),
        ("4. IT Companies - Technical Knowledge Assistant (04_it_engineering_knowledge_base.pdf)", [
            "I have joined the payment-service team. Can you explain the architecture of the payment module and identify which internal services it communicates with?",
            "Our application is returning HTTP 500 errors after the latest deployment. According to our troubleshooting documentation, what checks should we perform before escalating the issue?",
            "What is the authentication flow used by our application, and where are access tokens validated?",
            "A developer needs to configure the project on a new machine. What are the documented environment setup steps, required dependencies, and configuration variables?",
            "Which API endpoints are responsible for creating and updating customer records, and what authentication requirements are specified in the API documentation?",
            "What is the rollback procedure if a production deployment introduces a critical bug?",
            "Has the database schema for the user-management module changed between the previous and current versions? Summarize the documented changes.",
            "According to our security guidelines, how should API keys and database credentials be stored and managed across development and production environments?",
        ]),
        ("5. Legal, Finance & Research Organizations (05_legal_finance_research_compendium.pdf)", [
            "Identify all the contracts that mention an automatic renewal clause and summarize the conditions under which the contract can be terminated.",
            "In this agreement, what obligations does the vendor have if the agreed project delivery deadline is missed?",
            "Compare the payment terms and penalty clauses mentioned in these three vendor agreements.",
            "Which financial policy document describes the approval limits for different expenditure categories, and who is authorized to approve each category?",
            "Find all references to project code PRJ-2026-014 across the available project reports and summarize the related updates.",
            "Across these research papers, what approaches have been proposed for improving retrieval accuracy in RAG systems, and what limitations do the authors identify?",
            "Which project reports mention unresolved security vulnerabilities, and what mitigation measures were documented?",
            "Summarize the key differences between the current vendor agreement and the previous version, particularly regarding payment deadlines, liability, and termination conditions.",
        ]),
    ]

    for title, qs in sections:
        heading(story, ss, title)
        bullets(story, ss, qs, ordered=True)
        story.append(Spacer(1, 0.05 * inch))

    doc = doc_template(path)
    doc.build(story)
    return path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    generators = [
        generate_questions_pdf,
        generate_corporate,
        generate_hospital,
        generate_education,
        generate_it,
        generate_legal_finance_research,
    ]
    for gen in generators:
        p = gen()
        print(f"created {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
