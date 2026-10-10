#!/usr/bin/env python3
"""Pre-flight for mcp_server.sh: start XcodeBuildMCP only when every reviewed pin holds.

    python3 scripts/mcp_pin.py check --repo /abs/repo --bin /path/to/xcodebuildmcp
    python3 scripts/mcp_pin.py show  --repo /abs/repo --bin /path/to/xcodebuildmcp

The pins live in config/toolchain-lock.json under "xcodebuildmcp":

* version -- the bounded `--version` output must name it;
* installed_binary_sha256 -- sha256 of the resolved executable. null means it has not been
  recorded on the owner's Mac yet, and `check` refuses (fail closed); `show` prints the
  value to review and record. For a script launcher (npm) this pins the launcher file only;
* project_config_sha256 -- the reviewed .xcodebuildmcp/config.yaml (CRLF folded to LF).
  The kit's own profile must match it, and so must the selected repository's, because the
  server reads its profile from its working directory.

Exit 0: every pin holds (check) or values printed (show). 2: usage or missing input.
3: a pin does not hold or is not recorded yet. Nothing is installed, fetched or started.
"""
from __future__ import annotations
import argparse,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
from kitlib import KIT_ROOT,load

PROFILE='.xcodebuildmcp/config.yaml'
VERSION_TIMEOUT=15


def profile_sha(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def file_sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def resolve_binary(name):
    found=shutil.which(name)
    if not found:raise FileNotFoundError('XcodeBuildMCP executable not found: '+name)
    real=Path(os.path.realpath(found))
    if not real.is_file():raise FileNotFoundError('XcodeBuildMCP executable is not a file: '+str(real))
    return real


def read_version(binary,timeout=VERSION_TIMEOUT):
    try:proc=subprocess.run([str(binary),'--version'],capture_output=True,text=True,timeout=timeout,stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:return None
    return (proc.stdout+proc.stderr).strip()


def evaluate(lock,kit,repo,binary,version_text):
    """Every unmet pin as a sentence; an empty list means the server may start."""
    entry=lock.get('xcodebuildmcp',{});problems=[];kit=Path(kit);repo=Path(repo);binary=Path(binary)
    want=entry.get('version')
    if version_text is None:problems.append(f'{binary} --version did not answer within {VERSION_TIMEOUT} s')
    elif not want or not re.search(r'(^|[^0-9])'+re.escape(want)+r'([^0-9]|$)',version_text):
        problems.append(f'Expected reviewed version {want}; {binary} reports {version_text!r}. Inspect and update the lock before use.')
    actual=file_sha(binary);recorded=entry.get('installed_binary_sha256')
    if not recorded:
        problems.append(f'Installed binary hash not recorded yet. Review {binary} (sha256 {actual}) as the reviewed '
                        f'{want} install, then record it as xcodebuildmcp.installed_binary_sha256 in config/toolchain-lock.json.')
    elif recorded!=actual:problems.append(f'{binary} sha256 {actual} differs from the recorded {recorded}; refusing an unreviewed binary.')
    pinned=entry.get('project_config_sha256');kit_profile=kit/PROFILE;repo_profile=repo/PROFILE
    if not pinned:problems.append('xcodebuildmcp.project_config_sha256 is missing from config/toolchain-lock.json.')
    elif not kit_profile.is_file() or profile_sha(kit_profile)!=pinned:problems.append(f'The kit profile {kit_profile} differs from its lock pin; review both together.')
    if repo_profile.is_symlink():problems.append(f'Refusing a symlinked project profile: {repo_profile}')
    elif not repo_profile.is_file():
        problems.append(f'{repo} has no {PROFILE}, so the server would run with upstream defaults. Review the kit profile, '
                        f'then copy it: mkdir -p "{repo_profile.parent}" && cp "{kit_profile}" "{repo_profile}"')
    elif pinned and profile_sha(repo_profile)!=pinned:
        problems.append(f'{repo_profile} differs from the reviewed profile {kit_profile}; reconcile it by hand, do not overwrite it.')
    facts={'binary':str(binary),'binary_sha256':actual,'version':version_text,
           'kit_profile_sha256':profile_sha(kit_profile) if kit_profile.is_file() else None,
           'repo_profile_sha256':profile_sha(repo_profile) if repo_profile.is_file() and not repo_profile.is_symlink() else None}
    return problems,facts


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('mode',choices=['check','show']);p.add_argument('--repo',required=True,type=Path)
    p.add_argument('--bin',default=os.environ.get('XCODEBUILDMCP_BIN','xcodebuildmcp'))
    a=p.parse_args(argv)
    try:
        if not a.repo.is_absolute() or not a.repo.is_dir():raise FileNotFoundError('Repository path must be an absolute directory: '+str(a.repo))
        binary=resolve_binary(a.bin);lock=load(KIT_ROOT/'config/toolchain-lock.json')
        problems,facts=evaluate(lock,KIT_ROOT,a.repo.resolve(),binary,read_version(binary))
    except (OSError,ValueError,KeyError) as exc:print(str(exc),file=sys.stderr);return 2
    if a.mode=='show':
        print(json.dumps({**facts,'unmet_pins':problems,'started':False},indent=2));return 0
    for line in problems:print(line,file=sys.stderr)
    return 3 if problems else 0


if __name__=='__main__':raise SystemExit(main())
