from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os, sys

if sys.version_info[:2] != (3, 15): raise RuntimeError("Run with Python 3.15")
app = FastAPI()
ROOT = Path(os.getenv('MARKDOWN_DIR', Path(__file__).parent / 'markdown')).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
class Body(BaseModel): jsonrpc: str = '2.0'; id: int | str | None = None; method: str; params: dict = {}
def safe(name):
    if not name.endswith('.md') or Path(name).name != name: raise ValueError('Use a plain .md filename')
    path = (ROOT / name).resolve()
    if path.parent != ROOT: raise ValueError('File must stay inside the Markdown folder')
    return path
def result(req, value): return {'jsonrpc':'2.0','id':req.id,'result':value}
def error(req, message): return {'jsonrpc':'2.0','id':req.id,'error':{'code':-32000,'message':message}}
@app.post('/mcp')
async def mcp(req: Body):
    try:
        if req.method == 'initialize': return result(req, {'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'local-markdown','version':'1.0'}})
        if req.method == 'notifications/initialized': return JSONResponse({}, status_code=202)
        if req.method == 'tools/list': return result(req, {'tools':[{'name':'list_markdown','description':'List .md files','inputSchema':{'type':'object','properties':{}}},{'name':'read_markdown','description':'Read an .md file','inputSchema':{'type':'object','properties':{'name':{'type':'string'}},'required':['name']}},{'name':'create_markdown','description':'Create an .md file','inputSchema':{'type':'object','properties':{'name':{'type':'string'},'content':{'type':'string'}},'required':['name','content']}}]})
        if req.method != 'tools/call': return error(req, 'Unknown method')
        name = req.params.get('name'); args = req.params.get('arguments', {})
        if name == 'list_markdown': text = '\n'.join(sorted(p.name for p in ROOT.glob('*.md')))
        elif name == 'read_markdown': text = safe(args['name']).read_text(encoding='utf-8')
        elif name == 'create_markdown':
            path = safe(args['name'])
            if path.exists(): raise ValueError('File already exists')
            path.write_text(args['content'], encoding='utf-8'); text = f'Created {path.name}'
        else: raise ValueError('Unknown tool')
        return result(req, {'content':[{'type':'text','text':text}]})
    except Exception as exc: return error(req, str(exc))



