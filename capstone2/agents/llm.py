from openai import OpenAI
from capstone2.settings import OPENAI_API_KEY, CHAT_MODEL
def complete(system: str, user: str) -> str:
    if not OPENAI_API_KEY: raise RuntimeError("OPENAI_API_KEY is missing. Add it to .env.")
    client=OpenAI(api_key=OPENAI_API_KEY)
    out=client.chat.completions.create(model=CHAT_MODEL,temperature=0.1,messages=[{"role":"system","content":system},{"role":"user","content":user}])
    return out.choices[0].message.content or "No response generated."
