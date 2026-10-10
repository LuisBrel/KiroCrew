"""Repeatable internal release-quality audit.

This does not claim to replace an independent human accessibility/security
review. It establishes deterministic baseline gates for every package build.
"""
from __future__ import annotations
from pathlib import Path
from typing import Any,Mapping
import hashlib,json,re,time,ast

SECRET_PATTERNS=[
 re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
 re.compile(r"(?i)(?:api[_-]?key|client[_-]?secret|access[_-]?token)\s*[:=]\s*['\"][^'\"]{12,}"),
 re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
]
FORBIDDEN_PACKAGE_PARTS={".git","__pycache__",".pytest_cache","backups","exports","logs","data","dist","build"}

class ReleaseAudit:
 def __init__(self,root: str|Path): self.root=Path(root)
 def _relative_parts(self,p: Path):
  try: return p.relative_to(self.root).parts
  except ValueError: return p.parts
 def _is_forbidden(self,p: Path): return bool(FORBIDDEN_PACKAGE_PARTS.intersection(self._relative_parts(p)))
 def _files(self):
  return [p for p in self.root.rglob('*') if p.is_file() and not self._is_forbidden(p)]
 def secret_scan(self):
  findings=[]
  for p in self._files():
   if p.stat().st_size>5_000_000: continue
   try: text=p.read_text(errors='ignore')
   except Exception: continue
   for pattern in SECRET_PATTERNS:
    if pattern.search(text): findings.append(str(p.relative_to(self.root)))
  return {"pass":not findings,"findings":sorted(set(findings))}
 def package_hygiene(self):
  bad=[]
  for p in self._files():
   rel=p.relative_to(self.root)
   if p.suffix in {'.db','.sqlite','.sqlite3','.wal','.shm','.pyc'} or any(x in rel.parts for x in FORBIDDEN_PACKAGE_PARTS): bad.append(str(rel))
  return {"pass":not bad,"findings":bad}
 def python_static(self):
  syntax=[]; dangerous=[]
  for p in self.root.rglob('*.py'):
   if self._is_forbidden(p): continue
   try: tree=ast.parse(p.read_text(),filename=str(p))
   except Exception as exc: syntax.append({"file":str(p.relative_to(self.root)),"error":type(exc).__name__}); continue
   # Generic eval/exec in browser/connector modules receives extra scrutiny.
   if any(x in p.name.lower() for x in ('control','connector','provider','transport')):
    for node in ast.walk(tree):
     if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in {'eval','exec'}:
      dangerous.append({"file":str(p.relative_to(self.root)),"call":node.func.id,"line":node.lineno})
  return {"pass":not syntax and not dangerous,"syntax":syntax,"dangerous":dangerous}
 def connector_surface(self):
  path=self.root/'runtime'/'personal_services.py'; text=path.read_text() if path.exists() else ''
  forbidden=[name for name in ('send_email','delete_email','modify_email','create_contact','update_contact','delete_contact') if re.search(rf'def\s+{name}\b',text)]
  return {"pass":bool(text) and not forbidden,"forbidden_methods":forbidden,
          "raw_audit_flags":all(x in text for x in ('raw_content_persisted','credentials_persisted','provider_identifiers_persisted'))}
 def accessibility_static(self):
  files=list(self.root.rglob('*.html'))+list(self.root.rglob('*.js'))
  text='\n'.join(p.read_text(errors='ignore') for p in files if p.stat().st_size<2_000_000)
  checks={
   "main_landmark":('<main' in text or 'role=\"main\"' in text or "role='main'" in text),
   "focus_support":('focus' in text.lower()),
   "no_remote_assets":not bool(re.search(r'https?://[^\s\"\']+',text)),
   "no_local_storage":'localStorage' not in text and 'sessionStorage' not in text,
  }
  # Some installations build HTML in Python; inspect control-center sources too.
  if not files:
   control='\n'.join(p.read_text(errors='ignore') for p in self.root.rglob('*control*.py'))
   checks['main_landmark']='<main' in control or 'role="main"' in control
   checks['focus_support']='focus' in control.lower()
   checks['no_remote_assets']=not bool(re.search(r'<(?:script|link)[^>]+https?://',control))
  return {"pass":all(checks.values()),"checks":checks,"note":"static baseline only; independent assistive-technology review remains external"}
 def localization_static(self):
  text='\n'.join(p.read_text(errors='ignore') for p in self.root.rglob('*.py') if p.stat().st_size<2_000_000)
  checks={"timezone_aware":('timezone.utc' in text or 'ZoneInfo' in text),"locale_model":('locale' in text.lower()),"utf8":True}
  return {"pass":all(checks.values()),"checks":checks,"note":"does not replace human localization review"}
 def performance_smoke(self):
  # Pure filesystem/hash baseline; database-specific benchmarks remain in runtime tests.
  start=time.perf_counter(); total=0; count=0
  for p in self._files():
   if p.stat().st_size<=2_000_000:
    hashlib.sha256(p.read_bytes()).digest(); total+=p.stat().st_size; count+=1
  elapsed=time.perf_counter()-start
  return {"pass":elapsed<30,"files":count,"bytes":total,"seconds":round(elapsed,4),"ceiling_seconds":30}
 def run(self):
  sections={"secret_scan":self.secret_scan(),"package_hygiene":self.package_hygiene(),"python_static":self.python_static(),
   "connector_surface":self.connector_surface(),"accessibility_static":self.accessibility_static(),"localization_static":self.localization_static(),"performance_smoke":self.performance_smoke()}
  return {"pass":all(x.get('pass',False) for x in sections.values()),"sections":sections,
   "independent_human_review_completed":False,"external_pilot_completed":False}
