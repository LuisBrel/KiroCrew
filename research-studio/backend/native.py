"""Additive native session linking. Ownership is assigned by KiroCrew, never forged.

Folders created through a dashboard-user request may be user-owned. This adapter
manages only its dedicated workspace paths and stored IDs, not existing folders.
"""
from __future__ import annotations
import asyncio
import json
import os
from pathlib import Path
from .common import StudioError,require,text

TEAM='Research Studio'
DECLARATION=Path(__file__).resolve().parents[1]/'setup'/'session-folders.json'

# The rs-mentor chat runs with the linked project folder as its working directory
# (project_dir below). Its agent profile already declares no tools ("tools": [],
# "allowedTools": [], deny-all rules), and kiro-cli and KAS honour that. The Claude
# ACP backend does not: it reads its own <work_dir>/.claude/settings.local.json and
# its built-in file and shell tools ignore the profile (observed: a bare greeting
# copied the controller SQLite into scratch). So the app writes the same "no tools"
# decision in Claude's own deny format into that file before a chat can start there.
# Claude evaluates permissions.deny ahead of every allow rule and permission mode.
# The names are Claude Code's permission-rule tool names plus the adapter's own
# "acp" MCP server; a name that does not exist denies nothing extra. That the deny
# holds on a live host is NOT established here: HOST_SMOKE_TEST's negative test does.
CHAT_SETTINGS=Path('.claude')/'settings.local.json'
CHAT_TOOL_DENY=('Bash','BashOutput','KillShell','Read','Write','Edit','MultiEdit','NotebookEdit','NotebookRead','Glob','Grep','LS','WebFetch','WebSearch','Task','Agent','SlashCommand','mcp__acp')


def ensure_chat_tool_deny(workspace) -> list[str]:
    """Make <workspace>/.claude/settings.local.json deny every CHAT_TOOL_DENY name.

    Other keys and deny entries in an existing file are kept. A symlink, a non-object
    file or a non-list deny is refused, never overwritten. Returns the deny list read
    back from disk after an atomic replace."""
    root=Path(workspace)
    require(root.is_dir() and not root.is_symlink(),'native_workspace','The project workspace folder is missing; the native link was not changed.',409)
    folder,target=root/CHAT_SETTINGS.parent,root/CHAT_SETTINGS
    require(not folder.is_symlink() and not target.is_symlink(),'native_settings_conflict','The project folder holds a linked .claude settings path; it was not followed or changed.',409)
    current={}
    if target.exists():
        try:current=json.loads(target.read_text(encoding='utf-8'))
        except (OSError,ValueError) as error:
            raise StudioError('native_settings_conflict','The project folder holds an unreadable .claude/settings.local.json; it was not overwritten.',409) from error
    require(isinstance(current,dict),'native_settings_conflict','The project folder .claude/settings.local.json is not a JSON object; it was not overwritten.',409)
    permissions=current.get('permissions',{})
    require(isinstance(permissions,dict),'native_settings_conflict','The project folder .claude/settings.local.json has an unexpected permissions value; it was not overwritten.',409)
    deny=permissions.get('deny',[])
    require(isinstance(deny,list) and all(isinstance(rule,str) for rule in deny),'native_settings_conflict','The project folder .claude/settings.local.json has an unexpected deny list; it was not overwritten.',409)
    wanted=deny+[rule for rule in CHAT_TOOL_DENY if rule not in deny]
    if wanted!=deny or not target.exists():
        folder.mkdir(mode=0o700,exist_ok=True)
        staged=folder/'.settings.local.json.rs-tmp'
        staged.write_text(json.dumps({**current,'permissions':{**permissions,'deny':wanted}},indent=2)+'\n',encoding='utf-8')
        os.replace(staged,target)
    try:written=json.loads(target.read_text(encoding='utf-8'))['permissions']['deny']
    except (OSError,ValueError,KeyError,TypeError):written=None
    require(isinstance(written,list) and all(rule in written for rule in CHAT_TOOL_DENY),'native_readback','The chat tool deny could not be read back; the native link was not saved.',502)
    return written


def declared_subpaths(path=DECLARATION):
    """Folder paths below the team folder that setup/session-folders.json declares.

    Returns None when the declaration cannot be read, so no root is adopted."""
    try:
        paths={entry['path'] for entry in json.loads(path.read_text(encoding='utf-8'))['folders']}
    except (OSError,ValueError,KeyError,TypeError):
        return None  # unverifiable subtree: the caller keeps refusing
    return {p for p in paths if p.startswith(TEAM+'/')}


def adoptable_root(folders,declared):
    """The one top-level team folder the session-folders setup created, else None.

    Adopt only when exactly one top-level folder is named exactly TEAM, it has no
    project_dir, and every folder below it is a path the app declares."""
    tops=[f for f in folders if f.get('name')==TEAM and not f.get('parent_id')]
    if declared is None or len(tops)!=1 or tops[0].get('project_dir') or not tops[0].get('id'):return None
    root=tops[0];children={}
    for f in folders:
        if f.get('parent_id'):children.setdefault(f['parent_id'],[]).append(f)
    stack=[(root['id'],TEAM)];seen={root['id']}
    while stack:
        parent,path=stack.pop()
        for child in children.get(parent,[]):
            child_path=path+'/'+str(child.get('name'))
            if child.get('id') in seen or child_path not in declared:return None
            seen.add(child.get('id'));stack.append((child.get('id'),child_path))
    return root

class NativeBinder:
    def __init__(self,store):self.store=store;self.lock=asyncio.Lock()
    async def bind(self,pid,transport):
        require(transport is not None,'native_unavailable','Native sessions require an authenticated KiroCrew connection.',503)
        async with self.lock:
            p=self.store.snapshot(pid)['project'];binding=p.get('binding',{})
            pending=bool(binding.get('root_create_pending'))
            def save_root(root_id=None,*,pending=False):
                def op(tx):
                    current=tx.project();partial=dict(current.get('binding') or {})
                    if pending:partial['root_create_pending']=True
                    else:
                        partial['root_folder_id']=root_id
                        partial.pop('root_create_pending',None)
                    current['binding']=partial;tx.set_project(current);return partial
                return self.store.mutate(pid,'native.root.reserve' if pending else 'native.root.confirm',{'root_folder_id':root_id,'pending':pending},op,actor='operator')['result']
            inventory=await transport.request('GET','/api/agents/installed')
            # Guard both levels, like providers.py does: an unexpected gateway shape
            # used to raise AttributeError and surface as HTTP 500 instead of this
            # adapter's own labelled refusal.
            rows=inventory if isinstance(inventory,list) else inventory.get('agents',[]) if isinstance(inventory,dict) else []
            selected=[a for a in rows if isinstance(a,dict) and a.get('name')=='rs-mentor']
            require(len(selected)==1 and selected[0].get('filename','').startswith('research-studio--') and not selected[0].get('mcp_servers'),'agent_preflight_failed','App-owned mentor is not available; default-agent fallback refused.',409)
            # Before any folder or session can start a chat in the project folder.
            await asyncio.to_thread(ensure_chat_tool_deny,p['workspace'])
            folders=await transport.request('GET','/api/chat/folders')
            require(isinstance(folders,list),'native_shape','Unexpected folder response.',502)
            def locate(path):
                matches=[f for f in folders if f.get('project_dir')==path]
                require(len(matches)<=1,'native_ambiguous','Several native folders point to this studio path; resolve the ambiguity in KiroCrew.',409)
                return matches[0] if matches else None
            root_path=str(self.store.workspace(pid).parent)
            saved_root_ids={item.get('binding',{}).get('root_folder_id') for item in self.store.projects()}
            saved_root_ids.discard(None)
            saved_root_ids.discard('')
            require(len(saved_root_ids)<=1,'native_ambiguous','Research Studio projects refer to different native roots; resolve this in KiroCrew.',409)
            saved_root_id=binding.get('root_folder_id') or next(iter(saved_root_ids),None)
            root=next((f for f in folders if f.get('id')==saved_root_id),None) if saved_root_id else None
            require(not saved_root_id or root is not None,'native_moved','The saved Research Studio root no longer exists; no replacement was created.',409)
            legacy_root=locate(root_path)
            require(not (root and legacy_root and root['id']!=legacy_root['id']),'native_ambiguous','A second Research Studio root still uses the shared workspace path.',409)
            root=root or legacy_root
            require(not (root and not saved_root_id and root.get('name')!='Research Studio'),'native_ambiguous','The shared workspace folder is not the identified Research Studio root.',409)
            created_root=root is None
            if created_root:
                # The session-folders setup may already have made the team root: adopt it
                # only in the clean case (see adoptable_root); any other top-level
                # Research Studio folder keeps the refusal.
                adopted=adoptable_root(folders,declared_subpaths())
                if adopted is not None:
                    root=adopted;created_root=False
                else:
                    # A lost root POST is never repeated; only a clean root (above) resolves it.
                    require(not pending,'native_root_uncertain','A prior root-folder creation has no confirmed ID. Inspect the native folder list before another create; no duplicate was attempted.',409)
                    candidates=[f for f in folders if f.get('name')==TEAM and not f.get('parent_id')]
                    require(not candidates,'native_root_uncertain','A top-level Research Studio folder already exists but is not a clean, unbound team folder. Inspect it before another create.',409)
                    # A blank root has no unique project_dir to find after a lost POST.
                    # Persist uncertainty first; a later bind must never repeat that POST.
                    save_root(pending=True)
                    root=await transport.request('POST','/api/chat/folders',{'name':'Research Studio','project_dir':'','default_agent':''})
            require(isinstance(root,dict) and root.get('id'),'native_shape','Folder creation did not return an ID.',502)
            require(root.get('project_dir','') in ('',root_path),'native_moved','The saved Research Studio root now points somewhere else; no existing folder was changed.',409)
            require(root.get('default_agent','') in ('','rs-mentor'),'native_default_conflict','The Research Studio root has an owner-selected default agent; it was not changed.',409)
            if binding.get('root_folder_id')!=root['id']:save_root(root['id'])
            root_changes={}
            if root.get('project_dir'):root_changes['project_dir']=''
            if root.get('default_agent')=='rs-mentor':root_changes['default_agent']=''
            if root_changes:
                await transport.request('PATCH','/api/chat/folders/'+root['id'],root_changes)
            if root_changes or created_root:
                current=await transport.request('GET','/api/chat/folders')
                root=next((f for f in current if f.get('id')==root['id']),None) if isinstance(current,list) else None
            require(root is not None and not root.get('project_dir') and not root.get('default_agent'),'native_readback','Research Studio root is still an automatic or shared mentor workspace; native link was not saved.',502)
            project=locate(p['workspace'])
            if project is None:
                project=await transport.request('POST','/api/chat/folders',{'name':p['title'][:100],'parent_id':root['id'],'project_dir':p['workspace'],'default_agent':'rs-mentor'})
            require(isinstance(project,dict) and project.get('id'),'native_shape','Project folder creation did not return an ID.',502)
            require(project.get('parent_id')==root['id'],'native_moved','The project folder was moved outside the studio. No existing tree was changed; resolve its placement manually.',409)
            slots=await transport.request('GET','/api/chat/slots');require(isinstance(slots,list),'native_shape','Unexpected session response.',502)
            name='rs-'+pid
            matches=[s for s in slots if s.get('key')==name]
            require(len(matches)<=1,'native_ambiguous','Ambiguous native session identity.',409)
            if matches:
                slot=matches[0]
                require(slot.get('agent')=='rs-mentor','native_agent_mismatch','Existing session uses another agent; it was not changed.',409)
            else:slot=await transport.request('POST','/api/chat/slots',{'name':name,'agent':'rs-mentor','folder_id':project['id']})
            require(isinstance(slot,dict) and slot.get('key')==name,'native_shape','Host returned an unexpected session ID; no guessed binding was saved.',502)
            require(bool(matches) or slot.get('folder_id')==project['id'],'native_readback','The new session was not born in the exact project folder.',502)
            await transport.request('PATCH','/api/chat/slots/'+name+'/folder',{'folder_id':project['id']})
            await transport.request('PATCH','/api/chat/slots/'+name+'/title',{'title':p['title']+' · Research mentor'})
            current_slots=await transport.request('GET','/api/chat/slots')
            linked=next((s for s in current_slots if s.get('key')==name),None) if isinstance(current_slots,list) else None
            require(linked is not None and linked.get('folder_id')==project['id'],'native_readback','The host did not confirm the exact project-folder session link.',502)
            bound={'root_folder_id':root['id'],'project_folder_id':project['id'],'slot_key':name,'agent':'rs-mentor'}
            def op(tx):
                current=tx.project();current['binding']=bound;tx.set_project(current);return bound
            return self.store.mutate(pid,'native.link',bound,op,actor='operator')['result']
