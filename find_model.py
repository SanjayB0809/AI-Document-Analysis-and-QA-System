from groq import Groq
from settings import sett

client = Groq(api_key=sett.groq_api_key)

print("Testing models...\n")
for m in client.models.list().data:
    name = m.id
    # skip speech/audio/guard models; test chat models only
    if any(x in name for x in ("whisper", "tts", "guard", "playai")):
        continue
    try:
        client.chat.completions.create(
            model=name,
            messages=[{"role": "user", "content": "Say hi"}],
            max_tokens=5,
        )
        print(f"OK     {name}")
    except Exception as e:
        print(f"FAIL   {name}  ->  {str(e)[:70]}")