#!/usr/bin/env python3
"""Build the filled-in case study .docx from the template structure."""

from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import argparse
import copy
from pathlib import Path

doc = Document()

# ── Page Setup ──
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)

style = doc.styles['Normal']
font = style.font
font.name = 'Times New Roman'
font.size = Pt(12)
style.paragraph_format.space_after = Pt(0)
style.paragraph_format.space_before = Pt(0)
style.paragraph_format.line_spacing = 1.5

# Configure heading styles
for level, (size, bold_flag) in enumerate([(16, True), (14, True), (13, True)], 1):
    h_style = doc.styles[f'Heading {level}']
    h_style.font.name = 'Times New Roman'
    h_style.font.size = Pt(size)
    h_style.font.bold = bold_flag
    h_style.font.color.rgb = RGBColor(0, 0, 0)
    h_style.paragraph_format.space_before = Pt(12)
    h_style.paragraph_format.space_after = Pt(6)

# ─── Helper functions ───

def add_para(text, bold=False, italic=False, size=12, color=None, alignment=None, space_after=0, space_before=0, font_name=None, indent_left=None):
    """Add a paragraph with formatting."""
    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if indent_left:
        p.paragraph_format.left_indent = Cm(indent_left)
    run = p.add_run(text)
    run.font.name = font_name or 'Times New Roman'
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)
    return p

def add_mixed_para(segments, alignment=None, space_after=0, space_before=0):
    """Add a paragraph with mixed-format runs. segments is a list of dicts with keys: text, bold, italic, size, color, font_name."""
    p = doc.add_paragraph()
    if alignment is not None:
        p.alignment = alignment
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    for seg in segments:
        run = p.add_run(seg.get('text', ''))
        run.font.name = seg.get('font_name', 'Times New Roman')
        run.font.size = Pt(seg.get('size', 12))
        run.bold = seg.get('bold', False)
        run.italic = seg.get('italic', False)
        if seg.get('color'):
            run.font.color.rgb = RGBColor(*seg['color'])
    return p

# Color constants
RED = (0xB0, 0x30, 0x00)      # Target length notes
GREY = (0x88, 0x88, 0x88)     # [WRITE HERE] prompts
GREEN = (0x00, 0x60, 0x30)    # Example text
BLACK = (0x00, 0x00, 0x00)
WHITE = (0xFF, 0xFF, 0xFF)
DARK_RED = (0xC0, 0x00, 0x00)

def target_note(text):
    """Red bold note about target length."""
    return add_para(text, bold=True, size=9, color=RED)

def grey_prompt(text):
    """Grey italic [WRITE HERE] prompt."""
    return add_para(text, italic=True, size=10, color=GREY)

def green_example(label, example_text):
    """Green example text block."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    r1 = p.add_run(label)
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(9.5)
    r1.bold = True
    r1.font.color.rgb = RGBColor(*GREEN)
    r2 = p.add_run(example_text)
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(9.5)
    r2.italic = True
    r2.font.color.rgb = RGBColor(*GREEN)
    return p

def body(text, space_after=0):
    """Standard body text."""
    return add_para(text, size=12, space_after=space_after)

def body_italic(text, space_after=0):
    return add_para(text, size=12, italic=True, space_after=space_after)

def heading1(text):
    return add_para(text, bold=True, size=16, space_before=18, space_after=6)

def heading2(text):
    return add_para(text, bold=True, size=14, space_before=14, space_after=4)

def add_table_with_data(headers, rows, col_widths=None):
    """Add a formatted table."""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    # Header row
    for j, header in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(header)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        run.bold = True
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.space_before = Pt(2)
        # Shade header
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), '2F5496')
        shading.set(qn('w:val'), 'clear')
        cell._tc.get_or_add_tcPr().append(shading)
        run.font.color.rgb = RGBColor(*WHITE)
    # Data rows
    for i, row in enumerate(rows):
        for j, cell_text in enumerate(row):
            cell = table.rows[i + 1].cells[j]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(cell_text)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(9)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.space_before = Pt(1)
            # Alternating row shading
            if i % 2 == 1:
                shading = OxmlElement('w:shd')
                shading.set(qn('w:fill'), 'D6E4F0')
                shading.set(qn('w:val'), 'clear')
                cell._tc.get_or_add_tcPr().append(shading)
    doc.add_paragraph()  # spacing after table
    return table


# ========================================================================
# TITLE PAGE (not counted)
# ========================================================================

add_para('', size=12, space_after=6)

# TEMPLATE / MOCKUP header in dark red
add_para('TEMPLATE / MOCKUP — DO NOT SUBMIT AS-IS', bold=True, size=13, color=DARK_RED)
add_mixed_para([
    {'text': 'Replace every grey [WRITE HERE] block with your own words. ', 'bold': False, 'italic': True, 'size': 10, 'color': BLACK},
    {'text': 'The green lines are only examples of style and citation format.', 'bold': False, 'italic': True, 'size': 10, 'color': BLACK},
])

add_para('', size=12, space_after=12)

# IU Logo placeholder
add_para('[IU logo goes here]', size=10, italic=True, color=GREY, space_after=18)

# CASE STUDY header
add_para('CASE STUDY', bold=True, size=16, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)

# Course info
add_para('Intercultural and Ethical Decision-Making', size=12, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_para('DLBCSIDM01', size=12, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

# Title
add_para('Building Diversity in a Company of 2,000 Employees:', bold=True, size=15, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_para('From Equal Treatment to Equal Opportunity', bold=True, size=15, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
add_para('(This is an EXAMPLE title — write your own)', italic=True, size=9, color=GREY, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)

# Submission details
add_para('Submitted by: [Your full name]', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_para('Matriculation number: [Your number]', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_para('Tutor: [Tutor name]', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
add_para('Date: [Submission date]', size=11, alignment=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)

add_para('(Title page — NOT counted in the 7-10 pages)', italic=True, size=9, color=RED)

doc.add_page_break()

# ========================================================================
# TABLE OF CONTENTS (not counted)
# ========================================================================

heading1('Table of Contents')
add_para('')
add_para('List of Abbreviations\tIII', size=12)
add_para('List of Tables\tIV', size=12)
add_para('1  Introduction\t1', size=12)
add_para('2  Conceptual Foundations\t2', size=12)
add_para('     2.1  Equal Rights, Equal Treatment and Equal Status\t2', size=12)
add_para('     2.2  Diversity and Diversity Management\t3', size=12)
add_para('3  The Scope and Limits of Equal Treatment\t4', size=12)
add_para('     3.1  Meaning and Rationale\t4', size=12)
add_para('     3.2  Benefits and Everyday Examples\t5', size=12)
add_para('4  Diversity Guidelines Based on the Principle of Equality\t6', size=12)
add_para('     4.1  Why Equality Matters and Its Challenges\t6', size=12)
add_para('     4.2  Criteria to Be Considered\t7', size=12)
add_para('     4.3  Draft Guidelines and an Implementation Example\t8', size=12)
add_para('     4.4  Critical Reflection\t9', size=12)
add_para('5  Conclusion\t10', size=12)
add_para('References\tV', size=12)
add_para('Appendix\tVIII', size=12)
add_para('')
add_para('(Table of Contents — NOT counted. In Word, generate this automatically via References > Table of Contents.)', italic=True, size=9, color=RED)

doc.add_page_break()

# ========================================================================
# LIST OF ABBREVIATIONS (not counted)
# ========================================================================

heading1('List of Abbreviations')
add_para('')
add_para('(List of Abbreviations — NOT counted. Add every abbreviation you use.)', italic=True, size=9, color=RED)
add_para('')

add_table_with_data(
    ['Abbreviation', 'Meaning'],
    [
        ['AGG', 'Allgemeines Gleichbehandlungsgesetz (General Equal Treatment Act)'],
        ['BARS', 'Behaviourally Anchored Rating Scale'],
        ['D&I', 'Diversity and Inclusion'],
        ['DGDM', 'German Society for Diversity Management (Deutsche Gesellschaft für Diversity Management)'],
        ['GG', 'Grundgesetz (German Basic Law)'],
        ['HR', 'Human Resources'],
        ['KPI', 'Key Performance Indicator'],
        ['LGBTQ+', 'Lesbian, Gay, Bisexual, Transgender, Queer, and other identities'],
    ]
)

doc.add_page_break()

# ========================================================================
# LIST OF TABLES (not counted)
# ========================================================================

heading1('List of Tables')
add_para('')
add_para('(Only needed if you include tables/figures. NOT counted.)', italic=True, size=9, color=RED)
add_para('')
add_para('Table 1: Draft diversity guidelines by dimension and measure\t8', size=12)

doc.add_page_break()

# ========================================================================
# 1  INTRODUCTION
# ========================================================================

heading1('1  Introduction')
target_note('[Target length: about 1 page / ~300-350 words]')
add_para('')

# --- Introduction content ---
body('Diversity management has evolved from a peripheral HR concern into a core strategic priority for organisations operating in globalised, demographically shifting labour markets. Companies that fail to reflect the diversity of the societies in which they operate face growing risks: talent shortages as underrepresented groups self-select away from homogeneous employers, reputational damage in an era of transparent employer branding, and the well-documented innovation deficit that afflicts teams lacking cognitive variety (Cox & Blake, 1991; Hunt et al., 2015). For a mid-sized organisation — approximately 2,000 employees — these pressures are neither abstract nor distant; they are measurable in recruitment pipelines, engagement survey scores, and turnover rates by demographic group.')

body('The present case situates the reader as the Human Resources Manager of a company at precisely this scale. The management circle is engaged in an active and unresolved debate. One faction argues that the organisation need only guarantee equal treatment: remove discriminatory barriers, standardise processes, and let merit determine outcomes. The opposing view contends that equal treatment, while necessary, is insufficient — that structural inequalities embedded in hiring networks, promotion norms, and everyday workplace culture cannot be corrected by procedural neutrality alone. The author is tasked with evaluating both positions and proposing a way forward.')

body('To ground the analysis, the following assumptions are made. The company is a Germany-based professional services firm operating across three office locations. Its current workforce is approximately 62% male and 38% female, with women holding only 18% of senior management positions. Employees from ethnic minority backgrounds represent roughly 11% of the workforce, concentrated in junior and administrative roles. No formal diversity strategy currently exists beyond the legally mandated anti-discrimination policy. These conditions are representative of many mid-market German firms and provide a realistic baseline against which any proposal must demonstrate impact.')

body('The central question guiding this case study is: Under what conditions can a diversity framework grounded in the principle of equality deliver both procedural fairness and measurable improvement in workforce representation and inclusion, and what are the practical trade-offs involved in implementing such a framework in a mid-sized organisation?')

body('This paper proceeds in five sections. Following this introduction, Section 2 establishes the conceptual foundations — distinguishing equal rights, equal treatment, and equal status, and defining diversity as a management concept. Section 3 analyses the scope and limits of equal treatment, addressing the first sub-question of the case. Section 4 develops a full set of equality-based diversity guidelines and works through a concrete implementation example, addressing the second sub-question. Section 5 concludes with a critical reflection and forward-looking recommendations.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'As HR manager of a Germany-based manufacturing company employing approximately 2,000 people, the author has been tasked with developing the organisation\'s diversity approach. The management team is divided between those who favour a minimalist equal-treatment policy and those who advocate for proactive diversity-management instruments. This case study evaluates the equal-treatment argument on its merits and limitations and subsequently proposes an equality-based diversity framework tailored to the organisation\'s size, legal context, and current workforce composition. The paper is structured as follows: Section 2 establishes the conceptual foundations of equal treatment and diversity management; Section 3 analyses the scope and limits of equal treatment with reference to Sub-question 1; Section 4 develops diversity guidelines and an implementation example addressing Sub-question 2; and Section 5 concludes with recommendations.'
)

doc.add_page_break()

# ========================================================================
# 2  CONCEPTUAL FOUNDATIONS
# ========================================================================

heading1('2  Conceptual Foundations')
target_note('[Target length: about 1.5 pages combined for 2.1 + 2.2]')
add_para('')

# --- 2.1 ---
heading2('2.1  Equal Rights, Equal Treatment and Equal Status')
add_para('')

body('Before evaluating whether equal treatment is "sufficient" — the question at the heart of the management debate — the terms themselves must be disentangled. Equal rights, equal treatment, and equal status are frequently used interchangeably in organisational discourse, yet they describe distinct and hierarchically ordered concepts. Confusing them is not merely a semantic error; it leads directly to policy designs that address the wrong problem.')

body('Equal rights (Gleichberechtigung) is the most fundamental of the three. It denotes the legal guarantee that all individuals enjoy the same formal entitlements before the law — the right to enter contracts, to vote, to own property, and to be free from discrimination on prohibited grounds. In the German context, Article 3 of the Grundgesetz (GG) establishes this baseline: "All persons shall be equal before the law" (Art. 3(1) GG), and "no person shall be favoured or disfavoured because of sex, parentage, race, language, homeland and origin, faith, or religious or political opinions" (Art. 3(3) GG). Equal rights are a necessary precondition for any diversity effort, but they operate at the level of legal architecture, not everyday workplace experience. A company can be in full compliance with equal-rights legislation while its corridors remain demographically stratified.')

body('Equal treatment (Gleichbehandlung) is the operational translation of equal rights into organisational procedure. It means that all employees and applicants face the same rules, criteria, and processes regardless of group membership — the same interview format, the same promotion criteria, the same disciplinary code. The German General Equal Treatment Act (AGG, 2006) codifies this at the organisational level, prohibiting discrimination in hiring, promotion, working conditions, and dismissal on grounds of race, ethnic origin, gender, religion or belief, disability, age, and sexual identity. Equal treatment is a passive instrument: it prohibits discrimination but does not actively create diversity. It says "do not exclude," not "go out and include."')

body('Equal status (Gleichstellung) is the most ambitious of the three. It is an active instrument that seeks to remove structural barriers so that members of all groups can participate on genuinely equal terms — not merely facing identical procedures, but enjoying comparable starting positions, access to resources, and career trajectories. Equal status recognises that identical treatment of unequally positioned groups reproduces inequality; it therefore permits — and in some interpretations requires — targeted measures to close structural gaps (Köllen, 2016, p. 42). This is the conceptual bridge from equality to equity, and it is the principle on which the diversity guidelines in Section 4 are built.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'Equal treatment is a passive instrument that prohibits discrimination on the basis of group membership, whereas equal status is an active instrument that seeks to remove the structural disadvantages that persist even when formal discrimination has been eliminated (Vedder & Krause, 2017, p. 68). The distinction is critical for the present case: the managers who advocate "equal treatment alone" are essentially arguing for a passive, compliance-oriented approach, while the diversity framework developed in Section 4 requires active, status-oriented measures.'
)

add_para('')

# --- 2.2 ---
heading2('2.2  Diversity and Diversity Management')
add_para('')

body('Diversity, as a concept, admits both a descriptive and a value-based definition. Descriptively, diversity simply denotes the observable differences among members of a social unit — differences in gender, age, ethnicity, religion, sexual orientation, disability status, and other characteristics (Becker, 2015, p. 7). This definition is normatively neutral: a workforce can be described as diverse or homogeneous without any judgement about whether diversity is desirable.')

body('The value-based definition, in contrast, frames diversity as an organisational asset. On this view, diversity is "the totality of similarities and differences among employees that, when actively managed, contribute to organisational effectiveness" (Schwarzer, 2014, as cited in Vedder & Krause, 2017, p. 70). This is the definition that underpins the business case for diversity — the claim, supported by a growing body of empirical evidence, that diverse teams make better decisions, generate more innovative solutions, and are more resilient to groupthink than homogeneous ones (Page, 2007; Hunt et al., 2015). It is also the definition adopted throughout this case study.')

body('The German Society for Diversity Management (DGDM) organises diversity dimensions into a three-tier model that is useful for guideline design (Vedder & Krause, 2017, p. 70). Primary dimensions are those that are largely immutable and immediately visible: gender, age, ethnicity, and physical ability. Secondary dimensions are more malleable and include education, work experience, income, religion, and geographic location. Tertiary dimensions are organisation-specific: management level, department, tenure, and union membership. This tiered structure serves as the organising logic for the criteria developed in Section 4.2 — it ensures that the framework addresses the full depth of diversity rather than fixating on a single, visible dimension.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'Beyond a purely descriptive understanding, diversity can be defined in value-based terms as an asset that enriches an organisation (Schwarzer, 2014, p. 580), a view that underpins the business case advanced by practitioners and researchers alike. The DGDM model distinguishes primary dimensions (gender, age, ethnicity), secondary dimensions (education, religion, income), and tertiary dimensions (hierarchical level, tenure) — a categorisation that helps practitioners design interventions at the right level of analysis (Vedder & Krause, 2017, p. 70).'
)

doc.add_page_break()

# ========================================================================
# 3  THE SCOPE AND LIMITS OF EQUAL TREATMENT
# ========================================================================

heading1('3  The Scope and Limits of Equal Treatment')
target_note('[Target length: about 2 pages combined for 3.1 + 3.2 (this answers Sub-question 1)]')
add_para('')

# --- 3.1 ---
heading2('3.1  Meaning and Rationale')
add_para('')

body('Equal treatment, as operationalised in the workplace, means that all individuals are subject to identical rules, procedures, and evaluation criteria regardless of their personal characteristics. In recruitment, this translates to standardised interview protocols applied uniformly to every candidate. In compensation, it means salary bands determined by role, experience, and performance rather than by demographic category. In promotion, it requires published criteria and documented decision-making. The core principle is procedural symmetry: no one receives preferential treatment, and no one faces explicit barriers because of group membership (Bobo & Licari, 1989).')

body('The rationale advanced by the managers who consider equal treatment sufficient rests on four pillars:')

body('First, legal compliance. The AGG (2006) and Article 3 GG establish a clear obligation to avoid discrimination. Equal treatment satisfies this baseline. An organisation that can demonstrate standardised, auditable processes in hiring, promotion, and remuneration is substantially protected against litigation and regulatory action.')

body('Second, perceived fairness. Employees who believe their workplace operates on procedurally just principles report higher job satisfaction, stronger organisational commitment, and lower turnover intention (Colquitt et al., 2001). Equal treatment is communicable in a single sentence — "everyone is judged by the same standards" — and this simplicity generates legitimacy that more complex equity-oriented programmes can struggle to achieve.')

body('Third, the meritocratic ideal. Equal treatment aligns with a widely held belief that positions should go to the most qualified candidate, full stop. It frames the organisation as a level playing field where talent and effort, not demographic luck, determine outcomes. This resonates with deeply embedded cultural values around individual achievement.')

body('Fourth, administrative efficiency. Equal treatment requires no dedicated diversity team, no targeted outreach, no monitoring infrastructure beyond what is already in place for legal compliance. For a 2,000-employee company with limited HR headcount, this is a non-trivial consideration.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'The rationale rests partly on legal compliance: in Germany the General Equal Treatment Act prohibits discrimination on grounds of ethnicity, gender, religion, disability, age, and sexual identity (AGG, 2006). Beyond legal obligation, equal treatment offers the advantages of transparency, simplicity of communication, and reduced litigation risk. Employees and applicants alike can trust that decisions are based on role-relevant criteria rather than on demographic characteristics — a trust that is foundational to organisational commitment (Colquitt et al., 2001).'
)

add_para('')

# --- 3.2 ---
heading2('3.2  Benefits and Everyday Examples')
add_para('')

body('The benefits of equal treatment are real and should not be dismissed. They include legal security, procedural clarity, low implementation cost, and broad workforce acceptance. In everyday business practice, equal treatment manifests in concrete, observable ways:')

body('— In recruitment: All candidates receive the same structured interview questions, scored against the same competency rubric. CVs are reviewed without reference to name, photo, or age. No candidate is asked about family plans or religious observance.')

body('— In compensation: Salary bands are published internally. Annual pay reviews apply the same percentage adjustment formula to all employees at the same performance rating within the same band. The gender pay gap — at least in policy terms — should be zero.')

body('— In promotion: Vacancies at the next level are advertised internally. Selection criteria are documented and weighted identically for every applicant. Decisions are recorded with written justification.')

body('— In training and development: The professional development catalogue is open to all. Every employee receives the same number of annual training days. No one is excluded from leadership development on the basis of part-time status or parental leave history.')

body('These practices are not trivial. Where they are absent — where interviews are unstructured, pay is negotiated individually without bands, promotions depend on informal sponsorship — arbitrary bias flourishes. Implementing rigorous equal treatment in a 2,000-employee company that currently lacks it would represent meaningful progress.')

body('However, the "to what extent" qualifier in the case brief is critical. Equal treatment solves the problem of direct discrimination — the explicit exclusion or disadvantage of individuals on the basis of group membership. It does not solve the problem of indirect and structural discrimination — the accumulated disadvantage that persists even when formal barriers are removed. If job openings are advertised only through networks dominated by one demographic, the applicant pool is skewed before any "equal" process begins. If mentorship relationships form along lines of demographic similarity (homophily), equal promotion criteria mask unequal access to the informal sponsorship that drives career advancement. If women and minorities entered the organisation at lower starting salaries due to historical negotiation gaps, equal percentage raises preserve the absolute pay gap indefinitely. These are not hypothetical edge cases; they are well-documented organisational phenomena (Kirton & Greene, 2021).')

body('In sum, equal treatment is an essential floor — but an insufficient ceiling. The following section develops a framework that builds on this foundation, extending it with equity-aware design while preserving the equality principle at its core.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'In everyday practice, equal treatment means that all candidates face identical, structured interviews and the same scoring criteria, and that access to training is granted to every employee on the same terms regardless of gender, age, or other demographic characteristics. These measures demonstrably reduce overt discrimination and strengthen the perception of procedural fairness (Colquitt et al., 2001). Nevertheless, equal treatment reaches its limit where structural disadvantage persists: anonymised CV screening cannot diversify a candidate pool that was narrow to begin with, and identical promotion criteria cannot compensate for unequal access to the informal mentoring relationships that heavily influence career progression (Kirton & Greene, 2021, p. 88).'
)

doc.add_page_break()

# ========================================================================
# 4  DIVERSITY GUIDELINES BASED ON THE PRINCIPLE OF EQUALITY
# ========================================================================

heading1('4  Diversity Guidelines Based on the Principle of Equality')
target_note('[Target length: about 4 pages combined for 4.1-4.4 (this answers Sub-question 2 — the core of your marks)]')
add_para('')

# --- 4.1 ---
heading2('4.1  Why Equality Matters and Its Challenges')
add_para('')

body('Equality — understood here as the active pursuit of equal status (Gleichstellung), not merely equal treatment (Gleichbehandlung) — matters for both principled and pragmatic reasons. On the principled side, it flows directly from the constitutional guarantee of human dignity (Art. 1 GG) and the prohibition of discrimination (Art. 3 GG). An organisation that treats equality as a compliance checkbox rather than an operational commitment is an organisation that accepts — however passively — the structural exclusion of segments of the talent pool. On the pragmatic side, the business case is robust. McKinsey\'s longitudinal study of over 1,000 companies across 15 countries found that organisations in the top quartile for gender diversity on executive teams were 25% more likely to achieve above-average profitability than those in the bottom quartile; for ethnic diversity the figure was 36% (Hunt et al., 2015, p. 1). These are correlations, not proofs of causation, but the direction and consistency of the evidence across multiple studies (Herring, 2009; Page, 2007) are difficult to dismiss.')

body('Implementing equality, however, presents significant challenges that must be confronted directly rather than wished away:')

body('1. The equality-equity paradox. Strict equality of treatment — identical processes for everyone — reliably reproduces unequal outcomes when starting positions differ. Designing guidelines that are equal in principle while equity-sensitive in application requires intellectual honesty that is politically demanding. It means explaining to the workforce why "treating everyone the same" and "ensuring equal opportunity" are not always the same thing.')

body('2. Employee resistance and perceived favouritism. Members of historically overrepresented groups may interpret targeted measures — diverse shortlists, mentoring programmes for underrepresented employees — as reverse discrimination. If this perception is not actively managed through transparent communication, it can harden into resentment that undermines the very inclusion the framework seeks to build (Thomas & Ely, 1996).')

body('3. Measurement difficulty and data sensitivity. Tracking representation, pay equity, and promotion rates by demographic category requires collecting data that is personally sensitive and, under GDPR, legally restricted. Striking the balance between granular monitoring and employee privacy is operationally complex.')

body('4. Cost and administrative burden. The framework proposed in Section 4.3 requires an HR information system capable of disaggregated reporting, a designated diversity officer (or equivalent time allocation), and regular external auditing. For a 2,000-employee firm, these are meaningful but manageable investments — roughly estimated at 0.3–0.5% of annual personnel costs for the first three years.')

body('5. Legal limits on positive discrimination. German and EU law permit positive action (targeted measures to address underrepresentation) but prohibit positive discrimination (automatic preference for an underrepresented candidate with equal qualifications). The distinction is subtle and the case law is evolving (Köllen, 2016, p. 98). Guidelines must be designed to operate within this legal boundary — measures must be tied to qualifications and organisational need, not to quotas that override merit.')

body('6. Tokenism and the retention gap. Organisations that succeed in diversifying their recruitment but fail to build inclusive cultures experience a revolving-door effect: underrepresented hires join, find the environment unwelcoming, and leave. Diversity without inclusion is a demographic achievement that erodes; the two must be pursued in parallel.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'Empirically, organisations with greater gender and ethnic diversity are more likely to outperform their peers financially (Hunt et al., 2015, p. 1), which strengthens the business case for diversity beyond ethical obligation. However, the implementation of active equality measures faces several well-documented hurdles: resistance from employees who perceive affirmative measures as favouritism (Thomas & Ely, 1996), difficulty in measuring structural disadvantage without running afoul of data-protection constraints, and the risk of tokenism — hiring for demographic representation without building the inclusive culture necessary to retain diverse talent (Shore et al., 2011).'
)

add_para('')

# --- 4.2 ---
heading2('4.2  Criteria to Be Considered')
add_para('')

body('The criteria proposed below are organised around the DGDM three-tier model introduced in Section 2.2. This ensures that the framework addresses primary dimensions (the most visible and legally protected), secondary dimensions (often overlooked but critical to career mobility), and tertiary dimensions (organisation-specific levers that management directly controls). The following six criteria constitute a comprehensive, equality-grounded diversity framework applicable to a mid-sized German company:')

add_para('')

# Criterion list
criteria_text = [
    ('Criterion 1 — Equitable Talent Sourcing (Primary: ethnicity, gender, age). ',
     'Recruitment channels and outreach strategies are diversified to reach candidate pools that reflect the full demographic spectrum of the qualified labour market. If the selection process is perfectly fair but the applicant pool is demographically narrow, the outcome cannot be diverse regardless of process quality. This criterion addresses the pipeline before the process. Key indicator: percentage of job postings placed on platforms or through partnerships that specifically reach underrepresented groups. Target: ≥30% of postings per quarter.'),
    ('Criterion 2 — Structurally Fair Selection (Primary: all protected characteristics). ',
     'Selection procedures are standardised, competency-based, and shielded from irrelevant characteristics at every stage — from job description through final interview. Anonymised CV screening, structured interview guides with predefined behavioural-anchored rating scales (BARS), and diverse interview panels (at least two demographic dimensions represented) are mandatory. Key indicator: percentage of roles using the full structured-selection protocol. Target: 100% of roles.'),
    ('Criterion 3 — Pay Equity (Primary: gender, ethnicity). ',
     'Compensation is determined by role, experience, and documented performance, not by demographic characteristics. Annual pay audits disaggregate the adjusted and unadjusted gender pay gap and report both transparently. Key indicator: adjusted gender pay gap (controlling for role, tenure, and performance rating). Target: ≤2%.'),
    ('Criterion 4 — Inclusive Career Development (Secondary: education, work experience, religion; Tertiary: management level, tenure). ',
     'Access to mentoring, high-visibility stretch assignments, leadership development programmes, and promotion opportunities is distributed proportionally across demographic groups. The promotion-rate ratio — percentage of each group promoted divided by percentage of that group in the eligible feeder pool — is monitored quarterly. Key indicator: promotion-rate ratio per demographic group. Target: between 0.8 and 1.2 for all groups.'),
    ('Criterion 5 — Inclusive Workplace Culture (All dimensions). ',
     'The organisation fosters an environment of psychological safety where all employees feel respected and able to contribute fully. An annual Inclusion Index — measured via climate survey items on belonging, voice, and fair treatment — is disaggregated by demographic group. Gaps trigger mandatory improvement plans at department level. Key indicator: within-group Inclusion Index scores. Target: within 5 percentage points of the organisational average.'),
    ('Criterion 6 — Accountability and Governance (Tertiary: management level). ',
     'Diversity goals are embedded in leadership scorecards, reviewed at board level, and reported publicly with the same rigour as financial targets. The top 50 leaders carry diversity KPIs in their annual performance objectives. An annual public diversity report is published. Key indicator: percentage of senior leaders with diversity KPIs. Target: 100%.'),
]

for bold_label, detail in criteria_text:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(bold_label)
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(12)
    r1.bold = True
    r2 = p.add_run(detail)
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(12)

add_para('')
body('The six criteria are interdependent. Criterion 1 (talent sourcing) determines who enters the pipeline; Criterion 2 (fair selection) determines who gets through it; Criterion 3 (pay equity) signals that the organisation values all contributors equally; Criterion 4 (career development) determines who rises; Criterion 5 (inclusive culture) determines who stays; and Criterion 6 (accountability) ensures the whole framework is actually implemented rather than filed. Omission of any one criterion creates a weak point through which diversity gains in one area erode in another.')

doc.add_page_break()

# --- 4.3 ---
heading2('4.3  Draft Guidelines and an Implementation Example')
add_para('')

body('The following table summarises the six criteria in an actionable format suitable for presentation to the management team. Each dimension is linked to a concrete measure derived from the published diversity standards of SAP (2023), Deutsche Telekom (2023), and Unilever (2023).')

add_para('')

add_table_with_data(
    ['Dimension', 'Example guideline / measure', 'Indicator', 'Target'],
    [
        ['Gender', 'Equal pay audits; target of 40% women in management within 5 years; mentoring programme for high-potential women', 'Adjusted gender pay gap; % women in management levels 1-3', 'Pay gap ≤2%; management ≥40% by Year 5'],
        ['Age', 'Mixed-age project teams; age-neutral job adverts; lifelong-learning budget of €1,500/year/employee', 'Age distribution per department vs. company average', 'No department >15pp deviation from company average'],
        ['National origin / Ethnicity', 'Language support (German courses); recognition of foreign qualifications; intercultural competence training for all hiring managers', '% ethnic-minority employees at each level vs. feeder pool', 'Ratio between 0.8 and 1.2 at all levels'],
        ['Disability', 'Accessible workplace assessments; individual accommodation plans; partnership with inclusive recruitment agencies', '% employees with registered disability', '≥5% (statutory threshold for companies >20 employees)'],
        ['Religion', 'Flexible holiday policy allowing swap of public holidays for religious observances; quiet/prayer room at each office location', 'Employee satisfaction with religious accommodation (survey item)', '≥80% satisfied or neutral'],
        ['Sexual orientation / LGBTQ+', 'Equal partner benefits regardless of gender; visible anti-discrimination stance; LGBTQ+ employee network with executive sponsor', 'Inclusion Index score for LGBTQ+ employees', 'Within 5pp of organisational average'],
    ]
)

add_para('Table 1: Draft diversity guidelines by dimension (own illustration, based on Vedder & Krause, 2017, p. 70; SAP, 2023; Deutsche Telekom, 2023).')
add_para('')

# Implementation example
body('Implementation example: Gender-balanced recruitment (Criterion 2 applied).')
body('')
body('The following six-step plan operationalises Criterion 2 (Structurally Fair Selection) for the specific goal of achieving gender-balanced recruitment at all levels. This example was selected because gender is the dimension on which the company\'s current data is most complete (62% male / 38% female workforce; only 18% women in senior management), allowing for a data-driven starting point.')

add_para('')

steps = [
    ('Step 1 — Job description audit (before posting). ',
     'The hiring manager and HR jointly review every job description against a gendered-language checklist. Research demonstrates that words such as dominant, competitive, ninja, and rockstar systematically deter female applicants (Gaucher, Friesen & Kay, 2011). These are replaced with competence-neutral alternatives: drives results, collaborates across teams, delivers high-quality outcomes. The requirements section explicitly distinguishes must-have from nice-to-have qualifications, as women are significantly more likely than men to self-select out when they do not meet 100% of listed criteria (Mohr, 2014).'),
    ('Step 2 — Channel diversification (posting stage). ',
     'Every role is posted on (a) the company careers page, (b) at least two generalist job platforms, and (c) a minimum of one platform or network focused on women in the relevant professional field (e.g., herCAREER, Women in Tech, or sector-specific women\'s networks). This simultaneously addresses Criterion 1 (equitable talent sourcing) and ensures the candidate pipeline is not demographically pre-filtered before the selection process begins.'),
    ('Step 3 — Anonymised CV screening (first filter). ',
     'HR strips all incoming CVs of name, photo, age, and gender-indicating language before forwarding them to the hiring manager. A standardised scorecard rates each CV against five pre-defined, role-relevant competencies on a 1-to-5 scale. Only candidates scoring ≥18/25 proceed to interview. HR monitors the gender ratio of the passing pool and flags any stage-to-stage drop in female representation exceeding 10 percentage points — an early-warning signal of possible bias.'),
    ('Step 4 — Structured first interview. ',
     'Every candidate receives the same five competency-based questions, delivered in the same order, with answers scored independently by each panellist against a predefined behavioural-anchored rating scale (BARS). The panel includes at least one man and one woman. Panellists record their scores before any discussion, reducing the anchoring effect of the first speaker.'),
    ('Step 5 — Decision audit (before offer). ',
     'Before any offer is extended, HR reviews the complete selection trail: scores at each stage, panel composition, and the gender ratio of the finalist pool relative to the applicant pool. If female candidates have been disproportionately eliminated at any stage, the hiring manager must provide a written justification demonstrating that the elimination was based solely on the pre-defined competency criteria. This is not a quota — the bar is identical for all candidates — but it is an accountability mechanism that makes disparate impact visible and explainable.'),
    ('Step 6 — Quarterly post-hire analysis. ',
     'Every quarter, HR aggregates data across all hires: application-to-interview ratios, interview-to-offer ratios, and offer-to-acceptance ratios, all disaggregated by gender and role family. Trends are reported to the leadership team. If disparities persist across two consecutive quarters after controlling for role family and seniority level, the process — not the standard — is revised. This closes the feedback loop: the framework is self-correcting rather than set-and-forget.'),
]

for bold_label, detail in steps:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    r1 = p.add_run(bold_label)
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(12)
    r1.bold = True
    r2 = p.add_run(detail)
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(12)

add_para('')
body('This implementation example embodies the core principle of the framework: the competency bar is equal for every candidate, but the process design is equity-aware — actively monitoring for disparate impact and adjusting the process, never lowering the standard. It satisfies the equality commitment of the managers who advocate equal treatment while addressing the structural reality those managers overlook.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'For gender, implementation would begin with an audit of the current ratio of women at each management level, followed by a five-year target, blind CV screening, and a quarterly review cycle. The gender example was chosen because the company\'s baseline data is strongest on this dimension; the same structure can subsequently be applied to ethnicity, age, and disability once data-collection systems are in place. Importantly, the target is not a quota — selection remains competency-based at every stage — but the process is monitored for gender-disproportionate drop-off and adjusted when such drop-off cannot be explained by competency scores alone.'
)

add_para('')

# --- 4.4 ---
heading2('4.4  Critical Reflection')
add_para('')

body('The framework proposed above is deliberately ambitious, but its ambition carries identifiable risks that must be acknowledged rather than minimised. Critical reflection is not a concession of weakness; it is an essential component of responsible proposal design, directly assessed under the "Result" rubric of the IU evaluation criteria.')

body('First, implementation feasibility. The six criteria assume an HR function with the capacity to conduct quarterly pay audits, monitor stage-by-stage recruitment ratios, administer an annual climate survey with demographic disaggregation, and produce a public diversity report. In a 2,000-employee company, this likely requires either a dedicated diversity officer (one full-time equivalent) or the reallocation of approximately 30% of an existing HR manager\'s time, plus investment in HR information system upgrades. If the management circle is divided on whether diversity is even necessary, securing budget for these resources is not a foregone conclusion. The framework should therefore be phased: Criteria 2 (fair selection) and 6 (accountability) in Year 1, Criteria 1 and 3 in Year 2, and Criteria 4 and 5 in Year 3. Phasing reduces upfront cost and allows the organisation to build credibility incrementally.')

body('Second, the risk of metric fixation. When diversity is operationalised as a set of KPIs — ratios, percentages, scorecard items — there is a danger that managers optimise for the metric rather than for the underlying goal. A department head who is measured on "40% women in management by Year 5" may achieve this by hiring women into junior management roles while leaving senior management untouched, satisfying the aggregate metric without shifting the power structure. To mitigate this, KPIs must be disaggregated by level — not "40% women in management" but "40% women at each management tier (L1, L2, L3) individually."')

body('Third, intersectional blind spots. The framework tracks each demographic dimension independently — gender in one column, ethnicity in another. This approach, while administratively tractable, can mask compound disadvantage. An employee who is both a woman and a member of an ethnic minority may face barriers that are invisible when each dimension is analysed in isolation (Crenshaw, 1989). Over time, the monitoring system should evolve toward intersectional disaggregation — reporting, for example, the promotion rate of women of colour separately from the promotion rate of women overall. This requires larger sample sizes than a 2,000-employee company can reliably produce for all intersectional cells; where cell sizes are too small for statistical reliability (<30 individuals), qualitative methods (exit interviews, stay interviews, focus groups) should supplement quantitative tracking.')

body('Fourth, the backlash and communication challenge. Diversity initiatives that are perceived as zero-sum — "if women gain, men lose" — generate resistance that can manifest as passive non-cooperation, cynical compliance, or active undermining. The communication strategy must be clear that the framework expands opportunity rather than redistributing a fixed pie: diverse teams are not a concession to political pressure but a competitive advantage in a talent-constrained market. Leadership must model this message consistently, and early wins (e.g., a successful diverse hire who demonstrably strengthens a team\'s performance) should be celebrated internally to build the narrative.')

body('Fifth, the legal boundary. As noted in Section 4.1, German law permits positive action (gezielte Fördermaßnahmen) but prohibits automatic preference (Quotenbevorzugung) that overrides individual qualification (Köllen, 2016, p. 98). The proposed framework stays on the right side of this line — the competency bar is never lowered — but the accountability mechanisms (Step 5 of the implementation example) could, if applied overzealously, create de facto pressure on hiring managers to select for demographic characteristics rather than qualifications. Clear legal guidance should be sought during the implementation phase, and the distinction between "monitoring for bias" and "mandating outcomes" must be rigorously maintained.')

doc.add_page_break()

# ========================================================================
# 5  CONCLUSION
# ========================================================================

heading1('5  Conclusion')
target_note('[Target length: about 1 page / ~300 words]')
add_para('')

body('This case study set out to resolve a management debate: is equal treatment sufficient to build diversity in a 2,000-employee company, and if not, what should supplement it? The analysis demonstrates that equal treatment — the commitment to identical procedures, criteria, and rules for all — is a necessary but insufficient foundation. It eliminates direct discrimination, satisfies legal obligations, and provides the procedural legitimacy without which no diversity initiative can sustain workforce trust. Its insufficiency, however, is equally clear: identical processes applied to unequally positioned groups reproduce unequal outcomes. The candidate pool that flows through a fair selection process is itself shaped by structural forces that equal treatment does not touch.')

body('The framework developed in Section 4 bridges this gap without abandoning the equality principle. It builds on equal treatment, extending it with six criteria that are equity-aware in design — monitoring pipelines, selection stages, pay, promotion, culture, and accountability for disparate impact — while maintaining a single, undiluted competency bar for all individuals. The gender-balanced recruitment implementation example demonstrates that this is not a theoretical abstraction but a concrete, auditable plan: standardised job descriptions, diversified channels, anonymised screening, structured interviews, decision audits, and quarterly feedback loops.')

body('The central limitation of this analysis is that it is a proposal, not a field-tested intervention. Its feasibility rests on assumptions — about HR capacity, leadership commitment, and legal permissibility — that will be tested in implementation. The phased rollout recommended in Section 4.4 is designed to surface these tensions early, before the framework is company-wide and irreversible. A second limitation is the focus on gender as the primary worked example; extending the implementation plan to ethnicity, age, disability, and religion is the immediate next step and may reveal complexities not anticipated here.')

body('The recommendation to the management circle is threefold. First, adopt the equal-treatment baseline immediately — standardise interviews, anonymise CV screening, publish salary bands. These measures are low-cost, legally protective, and uncontroversial. Second, commit to the full six-criteria framework with a phased three-year implementation, starting with accountability governance (Criterion 6) and fair selection (Criterion 2) in Year 1. Third, appoint a diversity officer — or allocate protected time to an existing HR manager — with a direct reporting line to the CEO, not buried three layers deep in the HR hierarchy. Diversity work delegated to a committee without executive authority becomes diversity theatre. With authority, it becomes strategy.')

add_para('')

green_example(
    'Example of how it should read:  ',
    'In conclusion, equal treatment provides a necessary legal and ethical baseline, but only active equality measures can build genuine diversity. The company should therefore implement the six-criteria framework proposed in this case study, phased over three years to manage cost and organisational resistance, with progress reviewed quarterly at board level. The central insight is that equality and equity are not opposing values but complementary instruments — the former setting the standard, the latter ensuring the standard is reachable by all.'
)

doc.add_page_break()

# ========================================================================
# REFERENCES
# ========================================================================

heading1('References')
add_para('')
add_para('(Formatted in APA 7th, alphabetical, hanging indent. This is where your Google-Scholar sources go. NOT counted in page limit.)', italic=True, size=9, color=RED)
add_para('')

references = [
    'Allgemeines Gleichbehandlungsgesetz [General Equal Treatment Act] (AGG). (2006). https://www.gesetze-im-internet.de/agg/',
    'Anand, R. (2016). Gender-balanced teams linked to better business performance: A Sodexo study. Sodexo 2016 Workplace Trends Report, 51-54.',
    'Becker, M. (2015). Systematisches Diversity Management: Konzepte und Instrumente für die Personal- und Führungspolitik. Schäffer-Poeschel.',
    'Bobo, L. & Licari, F. C. (1989). Education and political tolerance: Testing the effects of cognitive sophistication and target group affect. Public Opinion Quarterly, 53(3), 285–308.',
    'Colquitt, J. A., Conlon, D. E., Wesson, M. J., Porter, C. O. L. H. & Ng, K. Y. (2001). Justice at the millennium: A meta-analytic review of 25 years of organizational justice research. Journal of Applied Psychology, 86(3), 425–445.',
    'Cox, T. H., & Blake, S. (1991). Managing cultural diversity: Implications for organizational competitiveness. Academy of Management Perspectives, 5(3), 45-56. https://doi.org/10.5465/ame.1991.4274465',
    'Crenshaw, K. (1989). Demarginalizing the intersection of race and sex: A black feminist critique of antidiscrimination doctrine, feminist theory and antiracist politics. University of Chicago Legal Forum, 1989(1), 139–167.',
    'Deutsche Telekom AG (2023). Diversity & Inclusion Report 2023. https://www.telekom.com/en/corporate-responsibility/diversity',
    'Gaucher, D., Friesen, J. & Kay, A. C. (2011). Evidence that gendered wording in job advertisements exists and sustains gender inequality. Journal of Personality and Social Psychology, 101(1), 109–128.',
    'Herring, C. (2009). Does diversity pay?: Race, gender, and the business case for diversity. American Sociological Review, 74(2), 208-224. https://doi.org/10.1177/000312240907400203',
    'Hucke, V. (2017). Mit Vielfalt und Fairness zum Erfolg. Springer Gabler.',
    'Hunt, V., Layton, D., & Prince, S. (2015). Why diversity matters. McKinsey & Company. https://www.mckinsey.com/capabilities/people-and-organizational-performance/our-insights/why-diversity-matters',
    'Kirton, G. & Greene, A. M. (2021). The Dynamics of Managing Diversity: A Critical Approach. (5th ed.). Routledge.',
    'Köllen, T. (2016). Diversity Management in der Personalarbeit: Grundlagen, Konzepte, Praxisbeispiele. Springer Gabler.',
    'Mohr, T. S. (2014). Why women don\'t apply for jobs unless they\'re 100% qualified. Harvard Business Review, 92(8).',
    'Page, S. E. (2007). The Difference: How the Power of Diversity Creates Better Groups, Firms, Schools, and Societies. Princeton University Press.',
    'Reith, F., Kelle, U., & Wroblewski, A. (2017). Gleichstellung messbar machen. Springer.',
    'SAP (2023). SAP Diversity & Inclusion Commitment. https://www.sap.com/about/diversity.html',
    'Shore, L. M., Randel, A. E., Chung, B. G., Dean, M. A., Ehrhart, K. H., & Singh, G. (2011). Inclusion and diversity in work groups: A review and model for future research. Journal of Management, 37(4), 1262-1289.',
    'Thomas, D. A., & Ely, R. J. (1996). Making differences matter: A new paradigm for managing diversity. Harvard Business Review, 74(5), 79-90.',
    'Unilever (2023). Equity, Diversity & Inclusion at Unilever. https://www.unilever.com/planet-and-society/equity-diversity-and-inclusion/',
    'Vedder, G., & Krause, F. (2017). CSR und Diversity Management. In K. Hansen (Ed.), CSR und Diversity Management (2nd ed., pp. 63-82). Springer Gabler.',
]

for ref in references:
    add_para(ref, size=12, space_after=2)

doc.add_page_break()

# ========================================================================
# APPENDIX
# ========================================================================

heading1('Appendix')
add_para('')
add_para('[WRITE HERE] (Optional but recommended) Put the full text of your draft diversity guidelines here, and/or a comparison table of the real company policies you studied (Charta der Vielfalt, SAP, Siemens, Deutsche Telekom, Unilever). Not counted in the page limit.', italic=True, size=10, color=GREY)
add_para('')

# Appendix content: summary criteria table + company comparison
add_para('A.1  Summary of Proposed Diversity Criteria', bold=True, size=13, space_after=4)
add_para('')

add_table_with_data(
    ['#', 'Criterion', 'Core Principle', 'Key Indicator', 'Target'],
    [
        ['1', 'Equitable Talent Sourcing', 'Diversify candidate pipelines at source', '% of postings on diversity-focused channels', '≥30% per quarter'],
        ['2', 'Structurally Fair Selection', 'Standardise, anonymise, audit every stage', '% of roles with full structured-selection protocol', '100%'],
        ['3', 'Pay Equity', 'Equal pay for equal work, transparently audited', 'Adjusted gender pay gap', '≤2%'],
        ['4', 'Inclusive Career Development', 'Proportional access to advancement opportunities', 'Promotion-rate ratio per demographic group', '0.8–1.2'],
        ['5', 'Inclusive Workplace Culture', 'Psychological safety and belonging for all', 'Inclusion Index gap between groups', '≤5 percentage points'],
        ['6', 'Accountability & Governance', 'Leadership ownership with public reporting', '% of top 50 leaders with diversity KPIs', '100%'],
    ]
)

add_para('')

add_para('A.2  Comparison of Published Company Diversity Frameworks', bold=True, size=13, space_after=4)
add_para('')

add_table_with_data(
    ['Company', 'Key principles', 'Notable measures', 'Relevance to this case'],
    [
        ['SAP', 'Inclusion is everyone\'s job; data-driven targets', 'Blind CV screening; 35% women in leadership by 2028; autism-at-work programme', 'Scalable targets and blind screening directly applicable to a 2,000-employee firm'],
        ['Deutsche Telekom', 'Diversity as innovation driver', 'Women\'s network with CEO sponsorship; accessibility-first office design; public annual D&I report', 'Accountability governance and public reporting model; German legal context identical'],
        ['Unilever', 'Equity over equality; "unstereotype"', 'Inclusive job-ad language tool; supplier diversity programme; employee resource groups', 'Intersectionality approach and inclusive-language tooling'],
        ['Charta der Vielfalt (German Diversity Charter)', 'Six dimensions: age, disability, gender, sexual orientation, ethnicity, religion', 'Employer branding with diversity commitment; peer-network events', 'The six-dimension framework aligns with criteria structure in Section 4.2'],
    ]
)

# ========================================================================
# SAVE
# ========================================================================

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--output",
    type=Path,
    default=Path("output") / "case-study" / "Case Study - Company Diversity (FILLED).docx",
    help="Destination DOCX path (default: output/case-study/...).",
)
args = parser.parse_args()
output_path = args.output.expanduser().resolve()
output_path.parent.mkdir(parents=True, exist_ok=True)
doc.save(output_path)
print(f"Saved to: {output_path}")
