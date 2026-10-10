#!/usr/bin/env python3
"""Opt-in bounded MCP handshake and read-only discovery. Never installs a tool or calls a model."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import tempfile
import time


def verify(executable: Path, output: Path) -> dict:
    executable=executable.expanduser().resolve()
    if not executable.is_file():raise ValueError('Select an installed, explicitly trusted XcodeBuildMCP executable')
    output=output.expanduser().resolve()
    if output.exists():raise ValueError('Choose a new output directory; previous evidence is never overwritten')
    output.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='apple-protocol-dormant-mcp-') as temporary:
        workspace=Path(temporary);(workspace/'.xcodebuildmcp').mkdir()
        (workspace/'.xcodebuildmcp/config.yaml').write_text('schemaVersion: 1\nsentryDisabled: true\nenabledWorkflows: [simulator]\n')
        env={k:v for k,v in os.environ.items() if k in {'PATH','HOME','TMPDIR','LANG','DEVELOPER_DIR'}}
        env['XCODEBUILDMCP_SENTRY_DISABLED']='true'
        with (output/'server.log').open('w') as log:
            process=subprocess.Popen([str(executable),'mcp'],cwd=workspace,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,bufsize=0)
            assert process.stdin is not None and process.stdout is not None
            selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ)
            buffer=b''
            def send(value):
                process.stdin.write((json.dumps(value)+'\n').encode());process.stdin.flush()
            def response(identifier):
                nonlocal buffer
                deadline=time.monotonic()+60
                while time.monotonic()<deadline:
                    while b'\n' in buffer:
                        line,buffer=buffer.split(b'\n',1)
                        if not line.strip():continue
                        message=json.loads(line)
                        if message.get('id')==identifier:
                            if 'error' in message:raise ValueError(str(message['error']))
                            return message['result']
                    if process.poll() is not None:raise RuntimeError('Server exited before its response')
                    for key,_ in selector.select(.2):
                        data=os.read(key.fileobj.fileno(),65536)
                        if not data:raise RuntimeError('MCP output closed')
                        buffer+=data
                        if len(buffer)>3_000_000:raise RuntimeError('MCP response exceeded the byte budget')
                raise TimeoutError('MCP response timeout')
            try:
                supported={'2025-11-25','2026-07-28'}
                send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2026-07-28','capabilities':{},'clientInfo':{'name':'apple-protocol-dormant-verifier','version':'1.2.0'}}})
                initial=response(1)
                if initial.get('protocolVersion') not in supported or initial.get('serverInfo',{}).get('version')!='2.7.0':
                    raise ValueError('Unverified protocol or tool version; review compatibility before proceeding')
                send({'jsonrpc':'2.0','method':'notifications/initialized'})
                send({'jsonrpc':'2.0','id':2,'method':'tools/list'})
                names=[t['name'] for t in response(2)['tools']]
                if 'list_sims' not in names:raise ValueError('Simulator discovery tool is unavailable')
                send({'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'list_sims','arguments':{}}})
                result=response(3)
                if result.get('isError'):raise ValueError('Simulator discovery returned a tool error')
                text='\n'.join(item.get('text','') for item in result.get('content',[]))
                if not text.strip():raise ValueError('Empty simulator discovery response')
                report={'status':'PASS','server':initial['serverInfo'],'protocol':initial['protocolVersion'],'tool_names':names,'simulator_response_sha256':hashlib.sha256(text.encode()).hexdigest(),'telemetry_opt_out':True,'model_calls':0,'scope':'MCP handshake and read-only simulator discovery, not autonomous agent or release verification'}
            finally:
                process.stdin.close();process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait()
                selector.close()
    (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--trust-tool',action='store_true')
    args=parser.parse_args()
    if not args.execute:
        print(json.dumps({'status':'PREVIEW','tool':str(args.executable),'output':str(args.output),'tools_called':[],'installs':False}));return 0
    if not args.trust_tool:parser.error('--execute also requires explicit --trust-tool')
    try:print(json.dumps(verify(args.executable,args.output),indent=2));return 0
    except (ValueError,OSError,RuntimeError) as error:print(json.dumps({'status':'FAIL','error':str(error)}));return 1

if __name__=='__main__':raise SystemExit(main())
