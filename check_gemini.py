"""Optional one-call check with a synthetic example. No farm details or database access."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from backend import advisory, explain

load_dotenv(Path(__file__).parent/'backend'/'.env')
if not all(os.getenv(k,'').strip() for k in ('GEMINI_API_KEY','GEMINI_MODEL')):
    sys.exit('Template mode. Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env.')
data = {'analytical_result':{'status':'NO_PROFITABLE_SELLING_OPTIONS'}}
facts = advisory.evidence(data)
try:
    reply = explain.generate(advisory.brief(data,facts))
    if not isinstance(reply,dict):
        raise ValueError()
    message = advisory.compose(facts,reply)
except Exception as exc:
    code = getattr(exc,'code',None)
    print('Gemini check failed.',type(exc).__name__,code if isinstance(code,int) else '')
    sys.exit('Check the key, model access, quota and network. Invalid output also triggers local guidance.')
if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(errors='replace')
print('Gemini response accepted.')
for lang in ('en','kn'):
    print(lang, message[lang]['lines'][0])
