from pypdf import PdfReader

from checks import check_issue_date
from db import save_extraction
from llm import extract
from schemas import RFQ

reader = PdfReader("sample_rfq.pdf")
text = ""
for page in reader.pages:
    text += page.extract_text() + "/n"

result = extract(text, RFQ, system="Extract RFQ data. Use null for anything not stated.")

flag = check_issue_date("RFQ-7741", result.parsed.issue_date)
flags = [] if flag is None else [flag]

document_id = save_extraction("sample_rfq.pdf", "rfq", text, result, flags)
print("Saved as document", document_id)

