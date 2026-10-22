#!/usr/bin/env python3
"""Owner-only local setup. Does not install an app, activate a tutor or change a provider."""
import argparse
import json
import os
import tempfile
import re
import importlib.util
import sys
from pathlib import Path
from backend.service import load_hub, COURSES


def configure(protocol_root, state_root, learner_id, config_path):
    root=Path(protocol_root).resolve(strict=True)
    if not (root/"scripts/learning_hub.py").is_file():
        raise ValueError("Learning Protocol course adapter is missing")
    state=Path(state_root).resolve()
    # Learner state may live outside the protocol tree. The gateway-spawned backend runs under
    # KiroCrew's TCC identity, and a protocol checkout under ~/Desktop (or another protected
    # path) makes its first hub call block in open(); the supported host layout is the installed
    # runtime plus an explicit state directory outside those paths. Still refuse a file where a
    # directory is required.
    if state.exists() and not state.is_dir():
        raise ValueError("State root must be a directory")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}",learner_id):
        raise ValueError("Invalid learner identifier")
    config={"schema_version":1,"protocol_root":str(root),"state_root":str(state),"learner_id":learner_id}
    config_path=Path(config_path);config_path.parent.mkdir(parents=True,exist_ok=True)
    if config_path.exists() and json.loads(config_path.read_text())!=config:
        raise ValueError("Existing configuration differs; refusing to rebind learner state")
    state.mkdir(parents=True,exist_ok=True)
    scripts=root/"scripts"
    sys.path.insert(0,str(scripts))
    spec=importlib.util.spec_from_file_location("learning_hub_configuration",scripts/"learning_hub.py")
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    hub=module.LearningHub(state)
    # Refuse mixed app/protocol versions before changing any course state.
    missing = set(COURSES) - set(hub.courses)
    if missing:
        raise ValueError("Update canonical Learning Protocol before setup; missing courses: " + ", ".join(sorted(missing)))
    # Preflight all existing courses before initializing any new course.
    for course in COURSES:
        if (state/course/".learning-state/CURRENT.json").exists():
            existing=hub.resume(course)["progress"].get("learner_id")
            if existing and existing!=learner_id:raise ValueError("Existing course belongs to another learner")
    for course in COURSES:
        hub.initialize(course,learner_id)
        hub.seed_starter_artifacts(course)
    fd,name=tempfile.mkstemp(dir=config_path.parent)
    with os.fdopen(fd,'w') as stream:json.dump(config,stream,indent=2)
    os.chmod(name,0o600);os.replace(name,config_path)
    return {"configured":True,"courses":list(COURSES),"tutors_activated":False,"state_root":str(state)}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--protocol-root",required=True);p.add_argument("--state-root",required=True);p.add_argument("--learner-id",required=True);p.add_argument("--config",default=str(Path(__file__).parent/'data/config.json'))
    a=p.parse_args()
    try:
        report=configure(a.protocol_root,a.state_root,a.learner_id,a.config)
    except (ValueError,OSError,KeyError,RuntimeError) as error:
        # A raw traceback told an operator nothing about what to fix, while every
        # refusal here already carries its own reason. Name it in one line.
        # RuntimeError covers StateStoreError, which the hub raises for a
        # missing/corrupt protocol (e.g. an unreadable CURRENT.json).
        p.exit(1,type(error).__name__+': '+str(error)+'\n')
    print(json.dumps(report))
