from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import asyncio, json, os, sys

if sys.version_info[:2] != (3, 15): raise RuntimeError("Run with Python 3.15")
app = FastAPI()
ROOT = Path(__file__).parent
MCP_URL = os.getenv('MCP_URL', 'http://127.0.0.1:8001/mcp')
API_URL = os.getenv('LLM_API_URL', 'https://anymodel.org/v1/chat/completions')
MODEL = os.getenv('LLM_MODEL', 'ds/deepseek-v4.1-flash-uncensored')

def post(url, payload, headers=None):
    req = Request(url, json.dumps(payload).encode(), {'User-Agent':'local-markdown-chat/1.0','Content-Type':'application/json', **(headers or {})})
    try:
        with urlopen(req, timeout=60) as response: return json.loads(response.read())
    except HTTPError as exc:
        detail = exc.read().decode('utf-8', 'replace')[:800]
        raise RuntimeError(f'HTTP {exc.code}: {detail}') from None

async def mcp_call(name, args):
    result = await asyncio.to_thread(post, MCP_URL, {'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':name,'arguments':args}})
    if 'error' in result: raise RuntimeError(result['error'].get('message','MCP error'))
    return '\n'.join(item.get('text','') for item in result['result'].get('content', []))

async def ask(messages):
    key = os.getenv('ANYMODEL_API_KEY') or os.getenv('LLM_API_KEY')
    if not key: raise RuntimeError('Set ANYMODEL_API_KEY before starting the chat server.')
    payload = {'model':MODEL,'messages':messages,'tools':await mcp_tools(),'tool_choice':'auto','stream':False}
    return await asyncio.to_thread(post, API_URL, payload, {'Authorization':f'Bearer {key}'})

@app.get('/')
async def home(): return FileResponse(ROOT / 'index.html')

@app.websocket('/ws')
async def chat(ws: WebSocket):
    await ws.accept(); history = []
    try:
        while True:
            text = await ws.receive_text(); history.append({'role':'user','content':text})
            try:
                for _ in range(4):
                    data = await ask([{'role':'system','content':'You are a helpful assistant. Use local Markdown tools when needed. Ask before creating a file.'}, *history])
                    msg = data['choices'][0]['message']; history.append(msg)
                    calls = msg.get('tool_calls', [])
                    if not calls: break
                    for call in calls:
                        name = call['function']['name']; args = json.loads(call['function'].get('arguments') or '{}')
                        result = await mcp_call(name, args)
                        history.append({'role':'tool','tool_call_id':call['id'],'content':result})
                await ws.send_text(msg.get('content') or '(No text response)')
            except Exception as exc: await ws.send_text(f'Ошибка: {exc}')
    except WebSocketDisconnect: pass
async def mcp_tools():
    data = await asyncio.to_thread(post, MCP_URL, {'jsonrpc':'2.0','id':1,'method':'tools/list'})
    return [{'type':'function','function':{'name':tool['name'],'description':tool['description'],'parameters':tool['inputSchema']}} for tool in data['result']['tools']]




