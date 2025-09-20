import os, httpx, asyncio, json

class BaseLLM:
    async def complete(self, system: str | None, prompt: str) -> str:
        raise NotImplementedError()

class DummyLLM(BaseLLM):
    async def complete(self, system: str | None, prompt: str) -> str:
        return "[DUMMY LLM]\n" + (prompt[:1600])

class OpenAIAdapter(BaseLLM):
    def __init__(self, api_key: str, model: str = 'gpt-4o-mini'):
        self.api_key = api_key; self.model = model
        self.base = 'https://api.openai.com/v1'
    async def complete(self, system: str | None, prompt: str) -> str:
        headers = {'Authorization': f'Bearer {self.api_key}','Content-Type': 'application/json'}
        payload = {'model': self.model, 'messages': [{'role':'system','content': system or ''},{'role':'user','content': prompt}], 'max_tokens': 1200, 'temperature': 0.1}
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(f'{self.base}/chat/completions', headers=headers, json=payload)
            r.raise_for_status()
            out = r.json()
            return out['choices'][0]['message']['content']

class LocalHTTPAdapter(BaseLLM):
    def __init__(self, endpoint: str = 'http://127.0.0.1:7860'):
        self.endpoint = endpoint
    async def complete(self, system: str | None, prompt: str) -> str:
        # expects an endpoint that accepts POST /generate with JSON {"prompt": "..."}
        async with httpx.AsyncClient(timeout=120.0) as client:
            r = await client.post(f'{self.endpoint}/generate', json={'prompt': prompt})
            r.raise_for_status()
            return r.json().get('text', '')
