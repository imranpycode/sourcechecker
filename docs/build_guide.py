from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT

ROOT = Path(__file__).resolve().parent
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
for name in ['Normal', 'Title', 'Heading 1', 'Heading 2', 'List Number', 'List Bullet', 'Header', 'Footer']:
    st = doc.styles[name]
    st.font.name = 'Times New Roman'
    st.font.size = Pt(12)
    st.font.color.rgb = RGBColor(0,0,0)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.line_spacing = 1.1
    rf = st.element.get_or_add_rPr().get_or_add_rFonts()
    for a in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
        rf.attrib.pop(qn('w:'+a), None)
doc.styles['Title'].font.size = Pt(19)
for name, size in [('Heading 1',15),('Heading 2',13)]:
    doc.styles[name].font.size = Pt(size)
    doc.styles[name].paragraph_format.space_before = Pt(12)
    doc.styles[name].paragraph_format.keep_with_next = True
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'),'nil')

def add_text(p, text):
    # Make the official documentation URLs clickable in Word.
    parts = re.split(r'(https://\S+)', text)
    for part in parts:
        if part.startswith('https://'):
            rel = p.part.relate_to(part, 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink', is_external=True)
            link = OxmlElement('w:hyperlink'); link.set(qn('r:id'),rel)
            run = OxmlElement('w:r'); prop = OxmlElement('w:rPr')
            col = OxmlElement('w:color'); col.set(qn('w:val'),'205781'); prop.append(col)
            run.append(prop); t = OxmlElement('w:t'); t.text=part; run.append(t); link.append(run); p._p.append(link)
        else: p.add_run(part)

lines = (ROOT/'answer-checker-guide.md').read_text(encoding='utf-8').splitlines()
i=0
while i<len(lines):
    line=lines[i]
    if not line.strip(): i+=1; continue
    if line.startswith('```'):
        i+=1; code=[]
        while i<len(lines) and not lines[i].startswith('```'):
            code.append(lines[i]); i+=1
        p=doc.add_paragraph()
        p.paragraph_format.line_spacing=1
        p.paragraph_format.space_after=Pt(8)
        r=p.add_run('\n'.join(code)); r.font.size=Pt(10)
        i+=1; continue
    if line.startswith('|'):
        rows=[]
        while i<len(lines) and lines[i].startswith('|'):
            cells=[v.strip() for v in lines[i].strip('|').split('|')]
            if not all(re.fullmatch(r'[-: ]+',v) for v in cells): rows.append(cells)
            i+=1
        n=len(rows[0]); table=doc.add_table(rows=0, cols=n)
        table.alignment=WD_TABLE_ALIGNMENT.CENTER; table.autofit=False
        widths={2:[1.65,4.85],3:[1.7,2.0,2.8],4:[1.35,1.65,2.15,1.35]}[n]
        for col,w in zip(table.columns,widths): col.width=Inches(w)
        pr=table._tbl.tblPr
        borders=OxmlElement('w:tblBorders')
        for edge in ['top','left','bottom','right','insideH','insideV']:
            el=OxmlElement('w:'+edge); el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
        pr.append(borders)
        for ri,row in enumerate(rows):
            cells=table.add_row().cells
            for ci,txt in enumerate(row):
                c=cells[ci];c.width=Inches(widths[ci]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
                p=c.paragraphs[0];p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
                r=p.add_run(txt);r.font.size=Pt(10.5)
                if ri==0: r.bold=True
                if ri==0:
                    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'E6E9ED');c._tc.get_or_add_tcPr().append(sh)
            if ri==0:
                hdr=OxmlElement('w:tblHeader');table.rows[0]._tr.get_or_add_trPr().append(hdr)
                for c in cells: c.paragraphs[0].paragraph_format.keep_with_next=True
        doc.add_paragraph().paragraph_format.space_after=Pt(0)
        continue
    if line.startswith('# '): doc.add_paragraph(line[2:],'Title')
    elif line.startswith('## '): doc.add_heading(line[3:],1)
    elif line.startswith('### '): doc.add_heading(line[4:],2)
    elif re.match(r'^\d+\. ',line): add_text(doc.add_paragraph(style='List Number'),re.sub(r'^\d+\. ','',line))
    else: add_text(doc.add_paragraph(),line)
    i+=1
footer=sec.footer.paragraphs[0]
footer.add_run('Answer Checker — Beginner’s Guide').font.size=Pt(9)
tab=OxmlElement('w:ptab')
for k,v in [('alignment','right'),('relativeTo','margin'),('leader','none')]:tab.set(qn('w:'+k),v)
footer.add_run()._r.append(tab)
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
doc.core_properties.title='Answer Checker: A Beginner’s Guide'
doc.core_properties.subject='Project explanation, database relationships, and proposed APIs'
doc.core_properties.author=''
doc.save(ROOT/'Answer_Checker_Beginners_Guide.docx')
print('Created Word guide with',len(doc.tables),'tables.')
