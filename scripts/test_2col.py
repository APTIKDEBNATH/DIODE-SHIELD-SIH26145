import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.enum.section import WD_SECTION

doc = docx.Document()
doc.add_paragraph("Title and Abstract in Single Column")

s2 = doc.add_section(WD_SECTION.CONTINUOUS)
sectPr = s2._sectPr
cols = parse_xml(f'<w:cols {nsdecls("w")} w:num="2" w:space="360"/>')
sectPr.append(cols)

for i in range(30):
    doc.add_paragraph(f"Body paragraph {i} in the IEEE double lane column.")

doc.save("test_2col.docx")
print("Saved test_2col.docx successfully!")
