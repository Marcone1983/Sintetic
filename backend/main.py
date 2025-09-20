import os, uvicorn, sys
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Apply nest_asyncio to allow running uvicorn in Colab's event loop
import nest_asyncio
nest_asyncio.apply()

# Define the backend directory
backend_dir = '/content/si_enterprise/backend'

# Add backend directory to Python path, prioritize it by inserting at the beginning
if backend_dir in sys.path:
    sys.path.remove(backend_dir)
sys.path.insert(0, backend_dir)


from llm_adapters import DummyLLM, OpenAIAdapter, LocalHTTPAdapter
from runner import Runner
from agent import AgentCore
from supabase_client import SupabaseClient

app = FastAPI(title='SI-Agent-Prod')

# Config via env
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
LOCAL_LLM_ENDPOINT = os.getenv('LOCAL_LLM_ENDPOINT')  # e.g. http://127.0.0.1:7860
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

# pick adapter
if OPENAI_API_KEY:
    llm = OpenAIAdapter(api_key=OPENAI_API_KEY)
elif LOCAL_LLM_ENDPOINT:
    llm = LocalHTTPAdapter(endpoint=LOCAL_LLM_ENDPOINT)
else:
    llm = DummyLLM()

runner = Runner() # Instantiate Runner
supabase = SupabaseClient(SUPABASE_URL, SUPABASE_KEY) if (SUPABASE_URL and SUPABASE_KEY) else None
agent = AgentCore(llm=llm, runner=runner, supabase=supabase) # Pass runner instance to AgentCore

class SolveRequest(BaseModel):
    task: str
    language: str = "python"
    tests: str | None = None
    max_iterations: int = 3

@app.post('/api/solve')
async def solve(req: SolveRequest):
    try:
        # Temporarily disable supabase calls in solve to avoid errors if not configured
        original_supabase = agent.supabase
        agent.supabase = None
        code, report = await agent.solve(req.task, req.language, req.tests, req.max_iterations)
        agent.supabase = original_supabase # Restore supabase
        return {"status":"done","code":code,"report":report}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/api/health')
def health():
    return {"status":"ok"}

if __name__=='__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=int(os.getenv('PORT',8000)))
