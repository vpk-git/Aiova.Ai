import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_pdf(output_path):
    # Setup document
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=50,
        bottomMargin=50
    )

    # Styles
    styles = getSampleStyleSheet()
    
    # Custom color palette (matching the UI's premium slate and indigo look)
    indigo_main = colors.HexColor("#4f46e5")
    slate_dark = colors.HexColor("#0f172a")
    slate_light = colors.HexColor("#334155")
    emerald_main = colors.HexColor("#059669")
    gray_background = colors.HexColor("#f8fafc")
    border_gray = colors.HexColor("#cbd5e1")

    # Custom styles
    styles.add(ParagraphStyle(
        name='MainTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=indigo_main,
        spaceAfter=15
    ))

    styles.add(ParagraphStyle(
        name='SubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=slate_light,
        spaceAfter=25
    ))

    styles.add(ParagraphStyle(
        name='SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=20,
        textColor=slate_dark,
        spaceBefore=15,
        spaceAfter=8,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='ItemHeader',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=indigo_main,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    ))

    styles.add(ParagraphStyle(
        name='BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=slate_light,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name='CodeStyle',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f172a"),
        backColor=colors.HexColor("#f1f5f9"),
        borderPadding=6,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name='TableText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=slate_light
    ))

    styles.add(ParagraphStyle(
        name='TableHeaderText',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.white
    ))

    story = []

    # --- Title Page Header ---
    story.append(Paragraph("HCP CRM Rep-Agent", styles['MainTitle']))
    story.append(Paragraph("User and Administrator Operations Guide &bull; Decoupled Architecture", styles['SubTitle']))
    story.append(Spacer(1, 10))

    # --- Section 1: Overview ---
    story.append(Paragraph("1. System Overview", styles['SectionHeader']))
    overview_text = (
        "The <b>HCP CRM rep-agent</b> application is a specialized platform tailored for pharmaceutical field "
        "representatives. It simplifies logging, modifying, and analyzing Healthcare Professional (HCP) interaction history. "
        "Rather than navigating dense spreadsheet cells, representatives interact with a conversational <b>LangGraph agent</b> "
        "capable of fuzzy matching doctor directories, performing diff checks, extracting discussion items, and compiling "
        "historical trend summaries."
    )
    story.append(Paragraph(overview_text, styles['BodyTextCustom']))
    
    # Feature Table
    data = [
        [Paragraph("Feature Component", styles['TableHeaderText']), Paragraph("Rep Workflow Benefit", styles['TableHeaderText'])],
        [
            Paragraph("<b>Conversational Chat Panel</b>", styles['TableText']),
            Paragraph("Type or select visit notes in plain English. The LangGraph agent extracts doctor details, discussion points, samples, and sentiments, committing them directly to database schemas.", styles['TableText'])
        ],
        [
            Paragraph("<b>Structured Log Form</b>", styles['TableText']),
            Paragraph("Input interaction records directly. Displays multi-select products and trial samples, handles form checks, and registers new HCP profiles dynamically.", styles['TableText'])
        ],
        [
            Paragraph("<b>Execution Trace Log</b>", styles['TableText']),
            Paragraph("Displays live steps, safety guard notifications, runtime loop metrics, and raw JSON memory contexts to maintain transparent agent actions.", styles['TableText'])
        ],
        [
            Paragraph("<b>Audit Trail History</b>", styles['TableText']),
            Paragraph("Shows logged interactions with inline text-based edit overlays. Clicking history on any row inspects timestamped before/after audit changes.", styles['TableText'])
        ]
    ]

    t = Table(data, colWidths=[150, 380])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), indigo_main),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, border_gray),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, gray_background])
    ]))
    story.append(t)
    story.append(Spacer(1, 15))

    # --- Section 2: Launching ---
    story.append(Paragraph("2. Launching the Application", styles['SectionHeader']))
    story.append(Paragraph("To access the local full-stack server setup, launch the backend and frontend components using the following command terminals:", styles['BodyTextCustom']))

    story.append(Paragraph("Step A: Launch the Backend Service", styles['ItemHeader']))
    story.append(Paragraph("Open a terminal in the <b>backend/</b> directory, activate the virtual environment, and run uvicorn:", styles['BodyTextCustom']))
    story.append(Paragraph("cd backend<br/>.venv\\Scripts\\activate  # Windows<br/>source .venv/bin/activate  # macOS/Linux<br/>python -m uvicorn backend.app.main:app --port 8000 --reload", styles['CodeStyle']))

    story.append(Paragraph("Step B: Launch the Frontend Development Server", styles['ItemHeader']))
    story.append(Paragraph("Open a separate terminal in the <b>frontend/</b> directory and run the Vite server:", styles['BodyTextCustom']))
    story.append(Paragraph("cd frontend<br/>npm run dev", styles['CodeStyle']))

    story.append(Paragraph("Step C: Access local endpoints in your Web Browser", styles['ItemHeader']))
    story.append(Paragraph("Once launched, navigate to the following endpoints:", styles['BodyTextCustom']))
    
    url_data = [
        [Paragraph("Application Layer", styles['TableHeaderText']), Paragraph("Local URL Access Address", styles['TableHeaderText'])],
        [Paragraph("<b>React Dashboard Client</b>", styles['TableText']), Paragraph("http://localhost:5173/", styles['TableText'])],
        [Paragraph("<b>FastAPI Swagger Docs</b>", styles['TableText']), Paragraph("http://localhost:8000/docs", styles['TableText'])]
    ]
    ut = Table(url_data, colWidths=[180, 350])
    ut.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), slate_dark),
        ('GRID', (0,0), (-1,-1), 0.5, border_gray),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, gray_background]),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8)
    ]))
    story.append(ut)
    story.append(PageBreak())

    # --- Section 3: Using the Chat ---
    story.append(Paragraph("3. Using the AI Agent Assistant (Conversational Chat)", styles['SectionHeader']))
    story.append(Paragraph(
        "The conversational assistant allows field representatives to log visists in natural text. The LangGraph agent "
        "takes the inputs, runs it through the guardrail node, and coordinates tool executions.",
        styles['BodyTextCustom']
    ))
    
    story.append(Paragraph("Example Conversation Guides", styles['ItemHeader']))
    story.append(Paragraph("1. <b>Logging a New Interaction:</b> Type or click a quick starter. The agent will process your text, extract details, and ask for confirmation if HCP names are ambiguous.", styles['BodyTextCustom']))
    story.append(Paragraph("<i>Rep prompt:</i> \"Log an In-Person visit with Dr. Jane Smith. We discussed Nexium, gave 5 trial samples. Sentiment was positive. Next steps are to email pediatric brochures next Monday.\"", styles['BodyTextCustom']))
    story.append(Paragraph("<i>Agent response:</i> \"I have successfully logged this interaction for Dr. Jane Smith! Interaction ID is 1.\"", styles['BodyTextCustom']))

    story.append(Paragraph("2. <b>Requesting Trend Summaries:</b> Instruct the agent to analyze historical records for a specific doctor. It pulls all database visit logs and compiles a trend report.", styles['BodyTextCustom']))
    story.append(Paragraph("<i>Rep prompt:</i> \"Summarize trend history for Dr. Robert Chen.\"", styles['BodyTextCustom']))

    # --- Section 4: Using Structured Form ---
    story.append(Paragraph("4. Using the Structured Log Form", styles['SectionHeader']))
    story.append(Paragraph(
        "If you prefer explicit fields, click the <b>Structured Log Form</b> tab next to the AI Assistant. This pane "
        "provides traditional inputs validating constraints before hitting the database.",
        styles['BodyTextCustom']
    ))
    
    story.append(Paragraph("Direct Form Features:", styles['ItemHeader']))
    form_bullets = (
        "&bull; <b>HCP Dropdown Selector:</b> Select profiles registered in the database.<br/>"
        "&bull; <b>Dynamic Registration (Modal):</b> Click the <b>+</b> button to register a new doctor directly. Inputting name, specialty, institution, email, and phone automatically creates a record and selects them in the dropdown.<br/>"
        "&bull; <b>Topic & Sample Checkboxes:</b> Select products discussed (e.g. Nexium, Crestor) and samples dropped using toggle checkbox badges."
    )
    story.append(Paragraph(form_bullets, styles['BodyTextCustom']))
    story.append(Spacer(1, 10))

    # --- Section 5: Edits and Auditing ---
    story.append(Paragraph("5. Descriptions-based Edits & Audit Trails", styles['SectionHeader']))
    story.append(Paragraph(
        "Maintaining database audit integrity is a hard requirement. The system tracks all alterations:",
        styles['BodyTextCustom']
    ))
    
    story.append(Paragraph("1. Modifying Records via Text Description", styles['ItemHeader']))
    story.append(Paragraph(
        "To modify any logged entry at the bottom, click the <b>Edit Pencil Icon</b> on the right side. An input field will expand under the row. "
        "Describe your changes (e.g. \"Change sentiment to Neutral and add 'deliver clinical sheets' to next steps\") and click Apply. "
        "The agent will process the command, diff the parameters, update modified columns, and write before/after logs to the audit tables.",
        styles['BodyTextCustom']
    ))

    story.append(Paragraph("2. Inspecting the Audit Trail History", styles['ItemHeader']))
    story.append(Paragraph(
        "Click the <b>History (clock icon)</b> button on any interaction row. This expands a list of timestamped audit modifications "
        "detailing exactly which fields changed, showing old values alongside the newly updated values. If a record has never been altered, "
        "it will show a notice indicating it was created as a clean source.",
        styles['BodyTextCustom']
    ))

    # --- Footer Callback function for page numbering ---
    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor("#64748b"))
        page_num = canvas.getPageNumber()
        canvas.drawString(40, 30, "HCP CRM Interaction Rep-Agent - User & System Administrator Guide")
        canvas.drawRightString(doc.pagesize[0] - 40, 30, f"Page {page_num}")
        canvas.setStrokeColor(colors.HexColor("#e2e8f0"))
        canvas.line(40, doc.pagesize[1] - 40, doc.pagesize[0] - 40, doc.pagesize[1] - 40)
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"[PDF Generator] Successfully compiled PDF guide to: {output_path}")

if __name__ == "__main__":
    output_f = "d:\\project naukri\\aivoa\\HCP_CRM_User_Guide.pdf"
    if len(sys.argv) > 1:
        output_f = sys.argv[1]
    generate_pdf(output_f)
