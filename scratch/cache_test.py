from llm import extract
from prompts import system_prompt
from schemas import Invoice

text = "Invoice 4001 from Apex Machining Ltd to Brightline Pumps, 2 June 2026. 3 x bracket, 304 stainless, £9.00 each. Total £27.00."

for i in range(2):
    result = extract(text, Invoice, system=system_prompt("invoice"))
    print(i + 1, result.input_tokens, result.output_tokens, result.cost_usd)