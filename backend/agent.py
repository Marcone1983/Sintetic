import asyncio, time
from typing import Tuple
# Removed: from runner import Runner # Avoid circular import
SYSTEM_PROMPT = "Sei un agente di INTELLIGENZA SINTETICA: genera codice robusto, testabile, commentato. Sintetizza regole da ogni fallimento."

class AgentCore:
    # Modified __init__ to accept a Runner instance
    def __init__(self, llm, runner, supabase=None):
        self.llm = llm
        self.runner = runner # Runner instance is passed here
        self.supabase = supabase

    async def solve(self, task: str, language: str = 'python', tests: str | None = None, max_iterations: int = 4) -> Tuple[str, str]:
        mem = ''
        if self.supabase:
            try:
                # Placeholder: query_recent_attempts needs implementation
                recent = [] # self.supabase.query_recent_attempts(limit=10)
                mem = '\n'.join([r.get('takeaway','')[:300] for r in recent if r.get('takeaway')])
            except Exception:
                mem = ''
        prompt = f"TASK: {task}\nLANG: {language}\nMEM: {mem}\nProduce working code and tests if needed."
        code = await self.llm.complete(SYSTEM_PROMPT, prompt)
        last_report = ''
        for i in range(max_iterations):
            if language.lower().startswith('py'):
                res = self.runner.run_python(code, tests=tests, timeout=15)
            else:
                res = type('R',(object,),{'passed':False,'logs':'Unsupported language','exit_code':1})()
            attempt_payload = {'task':task,'language':language,'code_snippet':code[:4000],'passed':res.passed,'logs':res.logs[:3000],'created_at':time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            if self.supabase:
                try:
                    # Re-enabled Supabase insert for attempt
                    self.supabase.insert_attempt(attempt_payload)
                    print("[AGENT] Attempt saved to Supabase.")
                except Exception as e:
                    print(f"[AGENT] Failed to save attempt to Supabase: {e}")

            if res.passed:
                heur = await self._synthesize_heuristics([attempt_payload])
                return code, f"passed iteration {i+1}\nheuristics:\n{heur}"
            else:
                ref_prompt = f"The code failed with logs:\n{res.logs}\nPlease produce a corrected version. Previous code:\n{code[:4000]}"
                code = await self.llm.complete(SYSTEM_PROMPT, ref_prompt)
                last_report = f"iteration {i+1} failed. logs:\n{res.logs[:800]}"
        heur = await self._synthesize_heuristics([attempt_payload])
        return code, f"exhausted after {max_iterations} attempts. last_report:\n{last_report}\nheuristics:\n{heur}"

    async def _synthesize_heuristics(self, recent_attempts):
        if not self.llm:
            return ''
        summary = '\n'.join([a.get('logs','')[:1200] for a in recent_attempts]) or 'no recent attempts'
        prompt = f"Synthesize 3 concise heuristics/rules that would avoid the failures in these logs:\n{summary}\nOutput as bullet points."
        try:
            heur = await self.llm.complete(SYSTEM_PROMPT, prompt)
            if self.supabase and heur:
                try:
                    # Re-enabled Supabase insert for heuristic
                    self.supabase.insert_heuristic({'rule': heur[:1000], 'created_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
                    print("[AGENT] Heuristic saved to Supabase.")
                except Exception as e:
                     print(f"[AGENT] Failed to save heuristic to Supabase: {e}")
            return heur
        except Exception as e:
            return f'heuristics synthesis failed: {e}'
