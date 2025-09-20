import os, httpx, time
class SupabaseClient:
    def __init__(self, url: str, key: str):
        self.url = url.rstrip('/')
        self.key = key
        self.headers = {'apikey': key, 'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
    def insert_attempt(self, payload: dict):
        endpoint = f"{self.url}/rest/v1/attempts"
        r = httpx.post(endpoint, headers=self.headers, json=payload, timeout=20.0)
        if r.status_code not in (200,201,204):
            raise Exception(f"Supabase insert_attempt failed: {r.status_code} {r.text}")
        return r.json()
    def insert_heuristic(self, payload: dict):
        endpoint = f"{self.url}/rest/v1/heuristics"
        r = httpx.post(endpoint, headers=self.headers, json=payload, timeout=20.0)
        if r.status_code not in (200,201,204):
            raise Exception(f"Supabase insert_heuristic failed: {r.status_code} {r.text}")
        return r.json()
