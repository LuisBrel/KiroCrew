"""Course-bound historical job lookup; scripted generation admission is retired."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import threading
import time
import uuid

#: Derived per catalog, never hard-coded: a fixed six-course set refused video jobs
#: for the two authored families, so a course the app exposes could not produce an
#: explainer at all. Cached by the catalog file's identity.
COURSE_CACHE={}

def course_ids(root):
    """Every course the app can write, from the merged catalog, cached by file identity."""
    catalog=checked(root/"knowledge/learning-hub/catalog.json")
    info=catalog.stat()
    key=(str(catalog),info.st_mtime_ns,info.st_size)
    if key not in COURSE_CACHE:
        scripts=str(Path(__file__).resolve().parent)
        if scripts not in sys.path:sys.path.insert(0,scripts)
        from family_courses import merged_course_ids
        COURSE_CACHE.clear()
        COURSE_CACHE[key]=frozenset(merged_course_ids(json.loads(catalog.read_bytes())))
    return COURSE_CACHE[key]
JOB=re.compile(r"video-[a-f0-9]{24}")
MAX_SECONDS=300

def checked(path):
    path=Path(path).absolute()
    if any(p.is_symlink() for p in (path,*path.parents)):raise ValueError("Media job paths cannot be symlinks")
    return path

def write_json(path,value):
    temp=path.with_suffix(".tmp")
    with temp.open("x") as stream:
        os.chmod(temp,0o600);json.dump(value,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())
    os.replace(temp,path)

def roots(config,course):
    root=checked(config["protocol_root"])
    if course not in course_ids(root):raise ValueError("Unknown course")
    state=checked(config["state_root"])
    if not state.is_dir():raise ValueError("Video jobs require the configured course state root")
    given=config.get("media_root")
    media=checked(Path(given) if isinstance(given,str) and given else state/"media-explainers")
    return root,state,media

def status_path(config,course,identifier):
    if not isinstance(identifier,str) or not JOB.fullmatch(identifier):raise ValueError("Invalid video job")
    root,state,media=roots(config,course)
    folder=checked(media/"_jobs"/identifier)
    path=checked(folder/"status.json")
    if not path.is_file():raise KeyError("Video job not found")
    data=json.loads(path.read_text())
    if data.get("course_id")!=course:raise KeyError("Video job not found in this course")
    return path,data

def job_status(config,course,identifier):
    path,data=status_path(config,course,identifier)
    if data["status"] in {"queued","running"} and time.time()>data["deadline"]:
        return {**data,"status":"failed","message":"Local rendering exceeded its deadline; start a fresh job."}
    return data

def make_svg(step):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def materialize_lesson(root,author,course,identifier):
    from learning_video_policy import reject_scripted_video
    reject_scripted_video()

def create_job(config,course,artifact_id):
    from learning_video_policy import reject_scripted_video
    roots(config,course)
    reject_scripted_video()

def run(request_path):
    from learning_video_policy import MESSAGE
    path=checked(request_path);request=json.loads(path.read_text())
    config=request["config"];course=request["course_id"];identifier=request["job_id"]
    root,state,media=roots(config,course)
    if path!=media/"_jobs"/identifier/"request.json":
        raise ValueError("Unexpected job request path")
    status_file,status=status_path(config,course,identifier)
    if status["status"]!="queued":
        raise ValueError("Job is not queued")
    # The FastMetal (FastVideo MLX) text-to-video adapter was the only wired video
    # route and is retired, so no local provider is connected: fail closed, never
    # fabricate a clip. Keeps the learning_video_policy.MESSAGE fail-closed contract.
    status.update(status="failed",message=MESSAGE + " The FastMetal text-to-video adapter was retired, so no video-generation route is connected.")
    write_json(status_file,status)
    if "LEARNING_MEDIA_LOCK_FD" in os.environ:
        os.close(int(os.environ["LEARNING_MEDIA_LOCK_FD"]))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--run",required=True);args=parser.parse_args();run(args.run)
