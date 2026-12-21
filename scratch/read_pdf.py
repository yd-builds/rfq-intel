from pypdf import PdfReader

reader = PdfReader("sample_rfq.pdf")

print("Pages:", len(reader.pages))

text = ""

for page in reader.pages:
    text += page.extract_text() + "\n"

print(text)