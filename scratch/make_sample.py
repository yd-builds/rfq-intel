from reportlab.lib.pagesizes import A4  # Bring in A4, the standard paper size, so the PDF page is the right shape
from reportlab.pdfgen import canvas  # Bring in "canvas", the tool that draws text onto a PDF page like a pen on paper

lines = [  # A list of text lines. Each one will be written on its own row of the page
    "REQUEST FOR QUOTATION",  # The title line at the top of the document
    "RFQ-7741",  # The RFQ number, the first field our schema looks for
    "Issued: 3 June 2026 by Brightline Pumps",  # Who sent it and when (buyer and issue date)
    "Please quote for:",  # Introduces the list of products
    "50 x impeller housing, 316L stainless, tolerance +/-0.05 mm",  # Line item 1 (I used +/- so the PDF font doesn't struggle with the plus-minus symbol)
    "200 x gasket plate, 6061-T6 aluminium",  # Line item 2
    "Delivery: DAP Manchester, required by 15 July 2026",  # Delivery terms, location and required date
    "Quotes in GBP, due by 20 June 2026",  # Currency and response-due date
    "ISO 9001 and material certificates required",  # Certifications the buyer needs
]

pdf = canvas.Canvas("sample_rfq.pdf", pagesize=A4)  # Create a new blank PDF file called sample_rfq.pdf, using A4 paper
y = 800  # Start 800 points up from the bottom of the page, which is near the top (the page is about 842 high)

for line in lines:  # Go through the list one line at a time, calling the current line "line"
    pdf.drawString(50, y, line)  # Write this line of text 50 points from the left edge, at height y
    y -= 25  # Move 25 points down, so the next line doesn't land on top of this one

pdf.save()  # Finish and write the PDF file to disk
print("Created sample_rfq.pdf")  # Tell you it worked