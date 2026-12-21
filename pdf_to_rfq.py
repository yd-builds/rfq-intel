from pypdf import PdfReader
from llm import extract
from schemas import RFQ

reader = PdfReader("sample_rfq.pdf")

text = ""
for page in reader.pages:
    text += page.extract_text() + "\n"

result = extract(text, RFQ, system="Extract RFQ data. Use null for anything not stated.")
print(result.parsed.model_dump_json(indent=2))
print("Cost:", result.cost_usd)


