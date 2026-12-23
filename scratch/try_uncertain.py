from llm import extract
from prompts import system_prompt
from schemas import Invoice

text = "Invoice 7001 dated 04/05/26 from Apex Machining Ltd to Brightline Pumps. 6 x spacer, brass, £10.00 each. Amount £60.00."

result = extract(text, Invoice, system=system_prompt("invoice"))
print(result.parsed.issue_date)
print([(u.field, u.reason) for u in result.parsed.uncertain_fields])