import llm
from schemas import Invoice

class FakeResponse:
    output_parsed = None

    class usage:
        imput_tokens = 100
        output_tokens = 50

llm.client.responses.parse = lambda **kwargs: FakeResponse()

try:
    llm.extract("anything", Invoice, system="test")
except llm.LLMOutputError as e:
    print("Caught:", e)