from llm import MODEL, client

with client.responses.stream(
    model=MODEL,
    input="Explain in four sentences why a purchase order and an invoice are different documents.",
    max_output_tokens=2000,
) as stream:
    for event in stream:
        if event.type == "response.output_text.delta":
            print(event.delta, end="", flush=True)
print()