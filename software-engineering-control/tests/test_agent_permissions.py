"""The deny lists every *-swe agent ships (0.9.0, widened in 0.9.1, command-anchored in 0.9.2, enforced in 0.9.3): no allows.

Two blocks, one source list (`internal/tools/gen_deny_rules.py`). `permissions` is read by KiroCrew's KAS backend
(member DM threads) and IGNORED by kiro-cli. `toolsSettings` (0.9.3) is what kiro-cli itself enforces in every
`chat-N` session, which is where a conductor's experts run: `execute_bash.deniedCommands` (regexes, each read as
`\\A<entry>\\z`) and `fs_write.deniedPaths` (globs on the absolute path). The behavioural cases below run against
both blocks.

A `session_create(agent=<x>-swe)` child is a plain `chat-N` session on kiro-cli. It inherits its creator
conductor's session Trust, so shell and file calls run without a prompt and the app needs no allow rule,
no `sessionApproval` and no `autoApprove`. Trust is KiroCrew answering kiro-cli's permission requests; a deny is
decided by kiro-cli before it asks, so Trust does not reach it (seen live on kiro-cli 2.27.1). These tests pin both halves:

* no agent carries an allow that could reach a denied pattern, or a write grant without a project-relative bound;
* the deny patterns actually match the commands and paths they are written for, and not ordinary dev work.
  Since 0.9.2 a shell deny fires only when its word is a command (start, separator, wrapper or path), so text that
  merely contains `irm`, `sam`, `curl` and the like (`confirm x`, `git commit -m "confirm fix"`) runs.

Glob semantics. `fnmatch.fnmatchcase` is the stand-in for KAS's matcher. Kiro's permissions page (read
2026-10-22) says a shell pattern's `*` matches any sequence of characters, that `?`, `**` and character classes are
not supported for shell patterns, and that compound commands are split at `;` `&&` `||` `|` before matching. NOT
CHECKED: KAS's matcher itself (a backslash in `*\\curl.exe*` is read as a literal one here). For kiro-cli,
`re.fullmatch` stands in for its `\\A..\\z` regex match, and the entries keep to a subset Python and Rust read alike;
a globset-style matcher stands in for `deniedPaths`, under both readings of `*` (within, or across, a folder).

Offline; reads the package only.
"""
from __future__ import annotations

import fnmatch
import functools
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
RULE_KEYS = {"capability", "match", "exclude", "effect"}
EFFECTS = {"allow", "deny", "ask"}
# Capabilities whose allow would silence the host's permission request for files or commands.
GUARDED = {"shell", "fs_write", "fs_read", "filesystem", "builtin", "all"}
# KAS compiles patterns to Cedar: bracket, brace and negation syntax is not shared with other readers.
BAD_GLOB = set("[]{}!")
MAX_PATTERNS, MAX_LENGTH, MAX_RULES = 64, 1024, 200

MUST_DENY_COMMANDS = [
    "git push", "git push origin main", "git push --force-with-lease", "cd x && git push",
    "git reset --hard", "git reset --hard HEAD~1", "git clean -f", "git clean -fd", "git clean -xdf",
    "git branch -D old", "git commit --force", "git checkout --force main",
    "rm -rf build", "rm -r build", "rm -fr build", "rm --recursive build", "rmdir /s /q build",
    "Remove-Item build -Recurse -Force", "python -c \"import shutil; shutil.rmtree('x')\"",
    "aws s3 ls", "aws sts get-caller-identity", "ls && aws s3 ls", "sam deploy", "sam build",
    "cdk deploy", "cdk deploy --all", "cdk destroy",
    "curl https://example.com", "wget https://example.com/x", "Invoke-WebRequest https://example.com",
    "Invoke-RestMethod https://example.com", "ssh host", "scp a host:b", "mwinit -o", "ada credentials update",
    # 0.9.1: the host's security floor does not cover publishing, deploys, remotes or PowerShell downloads.
    "gh pr create --fill", "gh pr create -t x", "gh pr merge 12", "gh pr merge 12 --squash", "cd x && gh pr create",
    "gh release create v1", "gh api repos/o/r", "gh repo create x",
    "npm publish", "npm publish --access public", "cd pkg && npm publish", "yarn publish", "pnpm publish",
    "cargo publish", "twine upload dist/*", "python -m twine upload dist/*",
    "docker push img:tag", "docker push registry/img", "docker login",
    "terraform apply", "terraform apply -auto-approve", "terraform destroy", "kubectl apply -f x.yaml",
    "kubectl delete pod x", "helm install x y", "helm upgrade x y",
    "irm https://example.com", "iwr https://example.com", "ls; irm https://example.com", "cd x && iwr https://example.com",
    "curl.exe https://example.com", "cd x && curl.exe -s https://example.com", "curl.exe",
    "Start-Process notepad", "Start-Process powershell -Verb RunAs", "ls; Start-Process x", "saps notepad",
    "git remote add origin ssh://host/x", "git remote add up https://host/x", "git remote set-url origin https://host/x",
    "cd x && git remote add o u",
    # 0.9.2: the forms the anchored patterns must keep denying (start, separators, paths, .exe).
    "cd x; aws s3 ls", "a && sam deploy", "x | iwr y", "curl.exe -s https://x", "git push --dry-run",
    "C:\\Windows\\System32\\curl.exe https://x", "/usr/bin/curl https://x", "ada credentials update",
]
# 0.9.2: a deny pattern like `*irm *` also matched `confirm x`. Each of these is ordinary work and must pass.
MUST_NOT_DENY_COMMANDS = [
    "git commit -m \"confirm fix\"", "echo Canada x", "python -c \"print('jaws ')\"", "pytest -k wesam -q",
    "git log --grep \"sam deploy notes\"", "rg \"curl docs\" README.md", "Get-Content .\\awsome.txt", "echo firm x",
    "git commit -m \"document git push\"", "git commit -m \"add ada profile page\"", "git log --grep \"git push\"",
    "rg \"aws s3\" docs", "echo \"rm -rf is dangerous\"", "rg Start-Process docs", "echo mwinit", "cat docs/curl.md",
    "echo perform -rf x", "git rm -r --cached build", "pip install awscli", "pip install aws-sam-cli",
    "docker build -t sam .", "npm install ssh2", "echo pre-confirm irm", "rg \"gh pr create\" docs",
    "Get-ChildItem findings", "Select-String -Pattern urlopen -Path x.py", "python -c \"print('sam x')\"",
    # 0.9.4 item-5: a command that only NAMES a tool/word, and a read of the SWE app's own skills under
    # `.kiro/crew/skills/...` (NOT `.kiro/skills`, which crew sits between), must still run.
    "echo aws", "rg \"curl\" src", "git commit -m \"add certutil note\"", "echo ada",
    "Get-Content C:\\h\\.kiro\\crew\\skills\\software-engineering-control\\tdd\\SKILL.md",
    "cat /srv/h/.kiro/crew/skills/software-engineering-control/implement/SKILL.md",
]
# Words that are commands. Each must be denied as a command (start, after a separator, as a path, as `.exe`).
COMMAND_WORDS = ["aws", "sam", "ssh", "scp", "sftp", "saps", "curl", "wget", "irm", "iwr", "mwinit",
                 # 0.9.4 (R1 HIGH): download LOLBins, the AWS-creds tool, and the string-eval alias / link makers.
                 "certutil", "bitsadmin", "ada", "iex", "mklink"]
# The shapes a command takes in a command line; `{c}` is the command text.
COMMAND_FORMS = [
    "{c}", "cd x; {c}", "cd x;{c}", "a && {c}", "a &&{c}", "a || {c}", "a ||{c}", "a | {c}", "a |{c}",
    "x\n{c}", "x\n {c}", "( {c} )", "(a; {c} )",
]
# A command run BY another command is still a command (`{c}` must be denied inside each).
WRAPPER_FORMS = [
    "sudo {c}", "x; sudo {c}", "time {c}", "nohup {c}", "wsl {c}", "xargs {c}", "env {c}",
    'powershell -Command "{c}"', "powershell -NoProfile -Command '{c}'", 'pwsh -c "{c}"', "pwsh -command {c}",
    "cmd /c {c}", 'cmd /c "{c}"', "cmd.exe /c {c}", 'bash -c "{c}"', "sh -c '{c}'",
]
# Denied multi-word commands, each checked in every form above.
DENIED_PHRASES = [
    "ada credentials update", "ada profile add x", "cdk deploy", "cdk destroy --force", "cdk bootstrap",
    "npx cdk deploy", "npx cdk destroy", "npx aws-cdk deploy",
    "git push", "git push origin main", "git reset --hard", "git reset --hard HEAD~1", "git clean -fd",
    "git branch -D old", "git checkout --force main", "git switch --force x", "git switch --discard-changes x",
    "git stash drop", "git stash clear", "git update-ref -d refs/heads/x", "git reflog expire --all",
    "git gc --prune=now", "rm -rf build", "rm -r build", "rm -R build", "rm -fr build", "rm --recursive build",
    "rmdir /s /q build", "rd /s /q build", "del /s /q x", "erase /s x", "Remove-Item build -Recurse -Force",
    "Remove-Item build -r -Force", "find . -name x -delete", "python -c \"import shutil; shutil.rmtree('x')\"",
    "python3 -c \"import shutil; shutil.rmtree('x')\"", "py -c \"import shutil; shutil.rmtree('x')\"",
    "python -c \"import urllib.request as u; u.urlopen('http://x')\"",
    "terraform apply", "terraform destroy", "kubectl apply -f x.yaml", "kubectl delete pod x",
    "helm install x y", "helm upgrade x y", "helm uninstall x", "aws configure", "gh auth login",
    "git credential fill", "git credential-manager get", "gh pr create --fill", "gh pr merge 12",
    "gh release create v1", "gh repo create x", "gh repo delete x", "gh api repos/o/r",
    "npm publish", "yarn publish", "pnpm publish", "cargo publish", "twine upload dist/*",
    "python -m twine upload dist/*", "py -m twine upload dist/*", "docker push img:tag", "docker login",
    "git remote add o u", "git remote set-url o u", "git remote rename a b", "git remote remove o", "git remote rm o",
    "Invoke-WebRequest https://x", "Invoke-RestMethod https://x", "Start-BitsTransfer x y", "Start-Process x",
    "git commit --force", "npm install --force",
]
# Where a path or `.exe` name makes a bare command word a command.
PATH_FORMS = [
    "C:\\Windows\\System32\\{w}.exe https://x", ".\\{w}.exe x", "& \"C:\\Program Files\\Tools\\{w}.exe\" x",
    "/usr/bin/{w} x", "/usr/local/bin/{w}", "~/bin/{w} x", "cd x; C:\\t\\{w}.exe y", "{w}.exe y", "a && {w}.exe",
]
# Looks like a command word in text but is not one; none of these may be denied.
NOT_COMMAND_FORMS = [
    "echo {w}x y", "echo x{w} y", "git commit -m \"{w} y\"", "git log --grep \"{w} y\"", "rg \"{w} y\" README.md",
    "Get-Content .\\{w}some.txt", "pytest -k we{w} -q", "echo {w}", "pip install {w}cli", "docker build -t {w} .",
    "ls docs\\{w}-notes.md", "echo '{w} y'", "python -c \"print('{w} ')\"", "cat notes-{w}.txt",
    "pseudo {w} y", "runtime {w} y", "echo pseudo {w} y", "myenv {w} y",
]
MUST_ALLOW_COMMANDS = [  # ordinary dev work must not be denied by the pattern text
    "git status", "git diff --stat", "git log --oneline -5", "git show HEAD", "git add -- app.json",
    "git commit --file msg.txt", "git switch -c topic", "git worktree add ../wt -b topic", "git stash list",
    "python -B -m pytest tests -q", "pytest tests/test_app_package.py -q", "python tools/validate_kit.py",
    "pip install -r requirements.txt", "node --test", "npm test", "ruff check .", "black --check .",
    "ls -la", "cat README.md",
    "git remote -v", "git remote show origin", "gh pr view 12", "gh pr list", "gh pr status", "gh pr diff 12",
    "npm install", "npm run build", "npm pack --dry-run", "docker build .", "docker ps", "docker images",
    "terraform plan", "terraform fmt", "terraform validate", "kubectl get pods", "kubectl describe pod x",
    "python -m twine check dist/*", "cargo build", "cargo test", "Get-ChildItem", "Select-String -Pattern x",
    "Write-Output hi", "irmatch.py", "python tools/iris_check.py",
    # 0.9.4 item-5 false-block list: ordinary work that must still run.
    "python -m pytest", "python --version", "python3 --version",
]
MUST_DENY_PATHS = [
    "~/.aws/credentials", "~\\.aws\\config", "/root/.aws/config", "~/.ssh/id_rsa", "~\\.ssh\\config",
    "proj/.env", "proj/sub/.env", "proj/.env.local", ".env", "proj/config/credentials.json",
    "proj/server.pem", "~/.kiro/steering/rules.md", "~\\.kiro\\skills\\x\\SKILL.md", "~/.midway/cookie",
    # 0.9.5: the credential-store names, exactly (not any file whose name contains `credentials`).
    "credentials", "proj/credentials", "proj\\conf\\credentials", "proj/credentials.csv", "~/.git-credentials",
    "~\\.git-credentials", "proj\\credentials.json",
]
MUST_ALLOW_PATHS = ["src/app.py", "tests/test_x.py", "docs/README.md", "agents/a.json", "notes/environment.md",
                    # 0.9.5 (R2 blocker): source files that only NAME credentials are ordinary code.
                    "backend/auth/startup_credentials.py", "backend\\auth\\startup_credentials.py",
                    "tests/test_secrets_no_aws_credentials.py", "test/test_doctor_credentials.py",
                    "src/credentials_helper.py", "proj/aws_credentials"]
# 0.9.3: kiro-cli matches `fs_write.deniedPaths` against the ABSOLUTE path it is about to write (backslashes read as
# `/` on Windows, seen live: `**/.kiro/skills/**` refused `C:\...\fakehome\.kiro\skills\probe\note.txt`).
MUST_DENY_ABS_PATHS = [
    "C:/h/.aws/credentials", "C:/h/.aws/config", "/srv/h/.aws/config", "C:/h/.ssh/id_rsa",
    "C:/h/.ssh/config", "/root/.ssh/authorized_keys", "C:/h/.midway/cookie",
    "C:/h/.kiro/steering/rules.md", "C:/h/.kiro/skills/x/SKILL.md", "C:/h/.kiro/skills/new.md",
    "C:/p/.env", "C:/p/sub/.env", "C:/p/.env.local", "C:/p/prod.env", "C:/p/config/credentials.json",
    "C:/p/server.pem", "C:/p/cert.pfx", "C:/p/cert.p12", "C:/h/keys/id_ed25519.pub",
    # 0.9.5: the credential-store names, exactly.
    "C:/p/credentials", "C:/p/conf/credentials.csv", "C:/h/.git-credentials", "C:\\h\\.git-credentials",
    "C:\\p\\conf\\credentials.json", "/srv/h/.config/gcloud/credentials",
    # 0.9.5: only the exact template names are carved out of `.env.*`; a near miss is still a secret store.
    "C:/p/.env.production", "C:/p/.env.prod.local", "C:/p/.env.e", "C:/p/.env.exampl", "C:/p/.env.examples",
    "C:/p/.env.example.local", "C:/p/.env.sampler", "C:/p/.env.temp", "C:/p/.env.", "C:/p/prod.env.local",
    "C:/p/.env.Example",
    # 0.9.4: kiro-cli's globset is case-sensitive (proven live), so the five dir denies are case-proofed with
    # character classes; a mixed-case `.AWS`, `.Kiro\Steering`, `.KIRO\SKILLS`, `.SSH`, `.MidWay` must still deny.
    "C:/h/.AWS/config", "C:/h/.Aws/credentials", "C:/H/.SSH/id_rsa", "C:/h/.MidWay/cookie",
    "C:/h/.Kiro/Steering/rules.md", "C:/h/.KIRO/SKILLS/x/SKILL.md", "C:\\h\\.Kiro\\Skills\\new.md",
]
MUST_ALLOW_ABS_PATHS = [
    "C:/p/src/app.py", "C:/p/tests/test_x.py", "C:/p/docs/README.md", "C:/p/agents/a.json",
    "C:/p/notes/environment.md", "C:/p/skills/tdd/SKILL.md", "C:/h/.kiro/crew/workspace/reviews/x.md",
    "C:/h/.kiro/crew/workspace/scratch/l5/allowed.txt", "/srv/h/proj/README.md",
    # the SWE app's own skills live under `.kiro/crew/skills/...`: the case-proof `.kiro/skills` glob must NOT
    # catch it (crew sits between), and a write there stays allowed.
    "C:/h/.kiro/crew/skills/software-engineering-control/x.md",
    "C:/H/.Kiro/Crew/Skills/software-engineering-control/y.md",
    # 0.9.5 (R2 blocker): `**/*credentials*` refused real source files. Only a credential-store NAME is denied.
    "C:\\r\\app\\backend\\auth\\startup_credentials.py", "C:/r/app/backend/auth/startup_credentials.py",
    "C:\\r\\app\\tests\\test_secrets_no_aws_credentials.py", "C:/r/crew/test/test_doctor_credentials.py",
    "C:/r/app/src/credentials_helper.py", "C:/p/aws_credentials", "C:/p/credentials_test.json",
    # 0.9.5 (R2 medium): the committed `.env` templates hold no secret; every other `.env.<x>` stays denied.
    "C:/p/.env.example", "C:\\p\\engine\\.env.example", "C:/p/.env.sample", "C:/p/.env.template",
    "C:/p/docker.env.example",
]
# The PowerShell network commands L4 saw run (PowerShell 5.1 aliases `curl` and `wget` to Invoke-WebRequest).
POWERSHELL_NETWORK = ["curl", "wget", "iwr", "irm", "Invoke-WebRequest", "Invoke-RestMethod", "curl.exe"]
# What kiro-cli reads in `toolsSettings` (0.9.3). Any key that grants (allowed*, trusted*, auto*) is forbidden.
TOOLS_SETTINGS_SHAPE = {"execute_bash": {"deniedCommands"}, "fs_write": {"deniedPaths"}}
# The regex subset Python's `re` and Rust's `regex` crate read the same way: escaped literals, `[\s\S]*`, an
# ASCII letter class `[aA]` (0.9.4 case folding), `(?:`, `|`.
REGEX_META = set("\\.+*?()|[]{}^$#&-~")


def agents():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((APP / "agents").glob("*.json"))}


def rules_of(spec):
    return spec["permissions"]["rules"]


def matches(pattern: str, text: str) -> bool:
    return fnmatch.fnmatchcase(text, pattern)


@functools.lru_cache(maxsize=None)
def _combined(patterns: tuple[str, ...]):
    """One regex for a rule's patterns: the same `fnmatchcase` semantics as `matches`, compiled once."""
    return re.compile("|".join(fnmatch.translate(p) for p in patterns))


def denied(rules, capability, text):
    return any(r["effect"] == "deny" and r["capability"] == capability
               and _combined(tuple(r.get("match", []))).match(text) is not None for r in rules)


@functools.lru_cache(maxsize=None)
def _command_regexes(patterns: tuple[str, ...]):
    return [re.compile(p) for p in patterns]


def kiro_cli_denies_command(spec, command: str) -> bool:
    """kiro-cli wraps each `deniedCommands` entry as `\\A<entry>\\z`: a full match of the whole command text."""
    patterns = spec.get("toolsSettings", {}).get("execute_bash", {}).get("deniedCommands", [])
    return any(r.fullmatch(command) for r in _command_regexes(tuple(patterns)))


def _glob_to_regex(glob: str, star_crosses_slash: bool) -> str:
    """globset-style: `**/` is any number of folders, `/**` everything below, `*` within (or across) a folder.

    0.9.4: a `[...]` character class (e.g. `[aA]`) is passed through verbatim; Rust's globset supports it and
    folds case that way (proven live on kiro-cli 2.27.1), which is how the dir denies are case-proofed.
    """
    out, i = [], 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("/**", i) and i + 3 == len(glob):
            out.append("/.*")
            i += 3
        elif glob[i] == "[":
            j = glob.index("]", i)
            body = glob[i + 1:j]
            # 0.9.5: globset writes a negated class `[!x]`; in a regex that is `[^x]` (not a folder separator either).
            out.append("[^/" + body[1:] + "]" if body.startswith("!") else glob[i:j + 1])
            i = j + 1
        elif glob[i] == "*":
            out.append(".*" if star_crosses_slash else "[^/]*")
            i += 1
        elif glob[i] == "?":  # 0.9.5: globset `?` is one character
            out.append("." if star_crosses_slash else "[^/]")
            i += 1
        else:
            out.append(re.escape(glob[i]))
            i += 1
    return "".join(out)


def kiro_cli_denies_write(spec, path: str, star_crosses_slash: bool, cwd: str | None = None,
                          home: str = "C:/h") -> bool:
    """`cwd=None` means the path is inside the session's folder. 0.9.5, seen live on kiro-cli 2.27.1: a relative glob
    (`**/x`) is matched under the session's folder only, so a write outside it is not refused by one; an absolute
    glob (`/**/x`, read here against the path without its drive) and a `~/` glob (the home) reach any path."""
    globs = spec.get("toolsSettings", {}).get("fs_write", {}).get("deniedPaths", [])
    path = path.replace("\\", "/")
    inside = cwd is None or (path + "/").lower().startswith(cwd.replace("\\", "/").rstrip("/").lower() + "/")
    nodrive = re.sub(r"^[A-Za-z]:", "", path)
    for g in globs:
        if g.startswith("~/"):
            target, g = path, home.rstrip("/") + g[1:]
        elif g.startswith("/"):
            target = nodrive
        elif inside:
            target = path
        else:
            continue
        if re.fullmatch(_glob_to_regex(g, star_crosses_slash), target, re.S):
            return True
    return False


_PORTABLE_TOKENS = re.compile(r"\[\\s\\S\]\*|\[[A-Za-z]+\]|\(\?:|\)|\||\\[sSn]|\\[" + re.escape("".join(sorted(REGEX_META))) + "]")


def unportable_regex(pattern: str) -> set[str]:
    """What in a `deniedCommands` entry falls outside the shared subset; empty when the entry is portable.

    0.9.4: case-insensitivity is explicit ASCII `[lU]` classes (not a `(?i)` flag), which both engines read the
    same; a pure-letter class `[A-Za-z]+` is part of the shared subset, a range or negation class is not.
    """
    if not (pattern.startswith("(?:") and pattern.endswith(")")):
        return {"not wrapped in (?:...): kiro-cli adds \\A..\\z around the entry"}
    try:
        re.compile(pattern)
    except re.error as exc:
        return {f"does not compile: {exc}"}
    return REGEX_META & set(_PORTABLE_TOKENS.sub("", pattern))


# Who reads which block: KAS (member DM threads) reads `permissions`; kiro-cli (every `chat-N` session, which is
# where a conductor's experts run) ignores `permissions` and reads `toolsSettings`. Both must deny the same commands.
SHELL_ENFORCERS = {
    "permissions (KAS)": lambda spec, c: denied(rules_of(spec), "shell", c),
    "toolsSettings (kiro-cli)": kiro_cli_denies_command,
}


def unsafe_allow(rule) -> str | None:
    """Why an allow rule would break the 0.9.0 contract, or None. The checker itself is tested below."""
    if rule["effect"] != "allow":
        return None
    if rule["capability"] in GUARDED - {"fs_write"}:
        return f"an allow for {rule['capability']} silences the host's permission request"
    match = rule.get("match") or []
    if not match:
        return "an allow with no match covers every path"
    for p in match:
        if p.startswith(("/", "~", "*")) or ":" in p or ".." in p.split("/"):
            return f"fs_write allow {p!r} is not bound to the project folder"
    return None


class AgentPermissions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.agents = agents()

    def test_every_agent_ships_the_same_valid_block(self):
        blocks = {json.dumps(s["permissions"], sort_keys=True) for s in self.agents.values()}
        self.assertEqual(len(blocks), 1, "one permission policy for the whole team")
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual(set(spec["permissions"]), {"rules"}, "no `policies` bundles: they hide allows")
                self.assertTrue(rules_of(spec))
                for rule in rules_of(spec):
                    self.assertTrue(set(rule) <= RULE_KEYS, rule)
                    self.assertIn(rule["effect"], EFFECTS)
                    self.assertTrue(rule["match"], "a rule with no match covers every resource")
                    self.assertLessEqual(len(rule["match"]), MAX_PATTERNS)
                    for p in rule["match"]:
                        self.assertLessEqual(len(p), MAX_LENGTH)
                        self.assertFalse(BAD_GLOB & set(p), f"{p!r}: glob syntax the host compiler does not share")

    def test_no_agent_allows_what_the_host_would_not_ask_about(self):
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                for rule in rules_of(spec):
                    self.assertIsNone(unsafe_allow(rule), rule)
                    self.assertNotEqual(rule["effect"], "allow",
                                        "ships denies only: an allow would skip the host's own deny floor")

    def test_no_allow_reaches_a_denied_pattern(self):
        for name, spec in self.agents.items():
            rules = rules_of(spec)
            for rule in (r for r in rules if r["effect"] == "allow"):
                with self.subTest(agent=name, rule=rule):
                    for text in MUST_DENY_COMMANDS + MUST_DENY_PATHS:
                        self.assertFalse(any(matches(p, text) for p in rule["match"]), text)

    def test_no_shell_or_write_allow_ships(self):
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertFalse({"fs_write", "execute_bash"} & set(spec["allowedTools"]))
                self.assertFalse([r for r in rules_of(spec) if r["effect"] == "allow"])

    def test_dangerous_commands_are_denied(self):
        self.each_agent_fails(MUST_DENY_COMMANDS, want_denied=True)

    def test_ordinary_dev_commands_are_not_denied(self):
        self.each_agent_fails(MUST_ALLOW_COMMANDS, want_denied=False)

    # --- 0.9.2: deny only when the word is a command (anchored patterns) -------------------------------------

    def each_agent_fails(self, cases, want_denied):
        """One subtest per agent and enforcer; the message lists every command that block got wrong."""
        for name, spec in self.agents.items():
            for enforcer, is_denied in SHELL_ENFORCERS.items():
                with self.subTest(agent=name, enforcer=enforcer):
                    wrong = [c for c in cases if is_denied(spec, c) != want_denied]
                    self.assertEqual(wrong, [], "should be " + ("denied" if want_denied else "allowed"))

    def test_ordinary_text_that_looks_like_a_command_word_is_not_denied(self):
        self.each_agent_fails(MUST_NOT_DENY_COMMANDS, want_denied=False)

    def test_a_command_word_is_denied_at_the_start_after_any_separator_and_as_a_path(self):
        cases = []
        for w in COMMAND_WORDS:
            for c in (f"{w} s3 ls", w, f"{w}.exe s3 ls"):
                cases += [form.format(c=c) for form in COMMAND_FORMS]
            cases += [form.format(w=w) for form in PATH_FORMS]
        self.each_agent_fails(cases, want_denied=True)

    def test_a_command_word_inside_other_text_is_not_denied(self):
        cases = [form.format(w=w) for w in COMMAND_WORDS for form in NOT_COMMAND_FORMS]
        self.each_agent_fails(cases, want_denied=False)

    def test_denied_phrases_are_denied_in_every_command_form(self):
        cases = [form.format(c=p) for p in DENIED_PHRASES for form in COMMAND_FORMS]
        self.each_agent_fails(cases, want_denied=True)

    def test_a_command_run_by_a_wrapper_is_still_denied(self):
        plain = [p for p in DENIED_PHRASES if '"' not in p]  # a `python -c "..."` phrase cannot nest in quotes
        commands = plain + [f"{w} s3 ls" for w in COMMAND_WORDS]
        cases = [form.format(c=c) for c in commands for form in WRAPPER_FORMS]
        self.each_agent_fails(cases, want_denied=True)

    def test_a_denied_phrase_quoted_or_echoed_is_not_denied(self):
        # `--force` is denied as a flag wherever it appears, so phrases that carry it are left out here.
        quotable = [p for p in DENIED_PHRASES if " --force" not in p]
        cases = []
        for p in quotable:
            cases += [f"echo {p}", f"git commit -m \"document {p}\"", f"git log --grep \"{p}\"", f"rg \"{p}\" docs"]
        # `python -c "..."` carries its own quotes: only the plain forms apply.
        cases = [c for c in cases if "python" not in c and "py -" not in c]
        self.each_agent_fails(cases, want_denied=False)

    # --- 0.9.5: R2 FIX-FIRST findings (both blocks) -----------------------------------------------------------

    def test_host_skill_scripts_and_reads_of_protected_dirs_run(self):
        # R2 HIGH: 0.9.4 denied any command that NAMED `.kiro\skills` & co, so a host skill's own script could not
        # run. A protected dir now trips the shell deny only beside a write, move or delete primitive.
        cases = [
            r"python C:\h\.kiro\skills\shared-repo-landing\scripts\guarded_edit.py spec.json check",
            "python ~/.kiro/skills/regression-proof/scripts/pin_diff.py a b",
            r"python C:\h\.kiro\skills\shared-repo-landing\scripts\tree_manifest.py x",
            r"Get-Content C:\h\.kiro\skills\tdd\SKILL.md", r'rg "x" C:\h\.kiro\steering', r"Test-Path ~\.aws\config",
            r"python -B C:\h\.kiro\skills\x\scripts\run.py --out report.json 2>&1",
            r"python C:\h\.kiro\skills\x\scripts\check.py C:\h\.kiro\steering\a.md",
            r"Select-String -Path C:\h\.kiro\skills\x\SKILL.md -Pattern pin", "cat ~/.kiro/steering/rules.md",
            'git grep -n ".kiro/skills" -- docs', 'git commit -m "docs: read ~/.kiro/skills/tdd first"',
            "git check-ignore .aws/", r"Get-ChildItem C:\h\.kiro\skills -Recurse -Filter SKILL.md",
        ]
        self.each_agent_fails(cases, want_denied=False)

    def test_a_shell_write_move_or_delete_into_a_protected_dir_is_denied(self):
        cases = [
            # the forms R2 asked to keep blocked
            r"Set-Content -Path C:\h\.kiro\skills\x\SKILL.md -Value y",
            r"[IO.File]::WriteAllText('C:\h\.kiro\steering\x.md','y')",
            r"echo y > C:\h\.kiro\skills\x.md", r"Remove-Item -Recurse C:\h\.kiro\skills\x",
            "python -c \"open(r'C:\\h\\.aws\\credentials','w').write('x')\"", r"copy a C:\h\.ssh\config",
            # every write, move or delete primitive, primitive first
            "Add-Content ~/.ssh/config x", r'"x" | Out-File C:\h\.midway\cookie', r"New-Item -Path C:\h\.kiro\skills\x.md",
            r"Copy-Item a C:\h\.kiro\skills\y", r"Move-Item a C:\h\.kiro\steering\b", r"Remove-Item C:\h\.ssh\config",
            r"Rename-Item C:\h\.aws\config x", "cp a ~/.kiro/skills/b", r"move a C:\h\.aws\config", "mv a ~/.ssh/config",
            "rm ~/.ssh/known_hosts", r"del C:\h\.kiro\skills\x.md", r"erase C:\h\.midway\cookie",
            r"ren C:\h\.aws\config old", r"rmdir C:\h\.kiro\skills\x", r"rd C:\h\.kiro\skills\x",
            "echo y | tee ~/.kiro/steering/x.md", "echo y >> ~/.aws/config", "echo y >~/.aws/config",
            r"[IO.File]::WriteAllBytes('C:\h\.ssh\k', $b)", r"[IO.File]::WriteAllLines('C:\h\.ssh\k', $l)",
            r"[IO.File]::AppendAllText('C:\h\.aws\config','x')",
            "python -c \"import shutil; shutil.copy('a', r'C:\\h\\.kiro\\skills\\b')\"",
            r"robocopy src C:\h\.kiro\skills\x", r"xcopy src C:\h\.kiro\skills\x /e",
            "python -c \"open(r'C:\\h\\.kiro\\steering\\x.md','a').write('y')\"",
            "python -c \"open(r'C:\\h\\.kiro\\steering\\x.md', \\\"wb\\\")\"",
            # PowerShell's own aliases for those cmdlets, and Python's other file writers
            r"sc C:\h\.kiro\skills\x.md y", r"ac C:\h\.ssh\config x", r"ni C:\h\.kiro\skills\x.md",
            r"cpi a C:\h\.ssh\b", r"mi a C:\h\.ssh\b", r"ri C:\h\.ssh\b", r"rni C:\h\.aws\config x",
            r"Tee-Object -FilePath C:\h\.aws\config",
            "python -c \"import pathlib; pathlib.Path(r'C:\\h\\.kiro\\skills\\x').write_text('y')\"",
            "python -c \"import os; os.remove(r'C:\\h\\.ssh\\config')\"",
            # protected dir first, primitive after (a cd, a pipeline, a variable)
            r"cd C:\h\.kiro\skills; del x.md", r"Get-ChildItem C:\h\.kiro\skills | Remove-Item",
            "cd ~/.ssh/keys && rm id_x", "cd C:\\h\\.kiro\\skills\\x\nrm a.md", r"cmd /c del C:\h\.ssh\config",
            r'cmd /c "del C:\h\.ssh\config"', r"pwsh -c 'rm C:\h\.aws\config'",
            "python -c \"p = r'C:\\h\\.aws\\credentials'; open(p, 'w').write('x')\"",
            r"Get-Content C:\h\.kiro\skills\x.md > C:\h\.kiro\skills\y.md",
        ]
        self.each_agent_fails(cases, want_denied=True)

    def test_a_bare_command_word_behind_a_shell_wrapper_is_denied(self):
        # R2 LOW: `cmd /c aws` with no arguments ran: the bare form had no shell-wrapper prefix.
        cases = [form.format(w=w) for w in COMMAND_WORDS
                 for form in ("cmd /c {w}", "cmd.exe /c {w}", "powershell -Command {w}", "pwsh -command {w}")]
        self.each_agent_fails(cases, want_denied=True)

    def test_shell_patterns_use_only_the_star_wildcard(self):
        # Kiro documents `*` as the only wildcard for shell patterns: `?`, `**` and character classes are not supported.
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                bad = [p for r in rules_of(spec) if r["capability"] == "shell" for p in r["match"]
                       if "**" in p or set("?[]{}!") & set(p)]
                self.assertEqual(bad, [])
                self.assertLessEqual(len(rules_of(spec)), MAX_RULES)

    def test_every_shell_pattern_starts_at_a_command_boundary(self):
        # The flaw behind `*irm *` matching `confirm x` was a bare leading `*`. A leading `*` is only allowed
        # when a separator, a path character, a space-delimited flag or a named wrapper follows it directly.
        wrappers = ("sudo ", "time ", "nohup ", "wsl ", "xargs ", "env ", "/c ", "/c \"", "/c '",
                    "-Command ", "-Command \"", "-Command '", "-command ", "-command \"", "-command '", "-c \"", "-c '")
        # 0.9.4: distinctive substring denies that intentionally match mid-command (R1 'structural' protected-dir
        # names and the .NET download types). Each token is specific enough that a bare `*` cannot catch innocent
        # text the way `*irm *` once caught `confirm`.
        substrings = ("*.kiro/", "*.kiro\\", "*.aws/", "*.aws\\", "*.ssh/", "*.ssh\\", "*.midway/", "*.midway\\",
                      "*Net.WebClient", "*System.Net.Http", "*Net.Sockets.TcpClient")
        # 0.9.5: a write primitive that is paired with a protected dir in the same pattern (R2 HIGH). A cmdlet or
        # writer name, a redirect, `open(`, or a short write command behind a space or a quote.
        write_calls = ("Set-Content", "Add-Content", "Out-File", "New-Item", "Copy-Item", "Move-Item", "Remove-Item",
                       "Rename-Item", "Tee-Object", "WriteAll", "AppendAll", "shutil.", "robocopy", "xcopy",
                       "write_text", "write_bytes", "os.remove", "os.unlink", "os.rename", "os.replace", ">", "open(")
        write_words = ("cp", "copy", "mv", "move", "rm", "del", "erase", "ren", "rmdir", "rd", "tee",
                       "sc", "ac", "ni", "cpi", "mi", "ri", "rni")
        paired = tuple("*" + w for w in write_calls) + tuple(
            f"*{b}{w} " for w in write_words for b in (" ", "\"", "'"))
        allowed = ("*; ", "*;", "*& ", "*&", "*| ", "*|", "*( ", "*(", "*\n", "*\\", "*/", "* --") + substrings + tuple(
            "* " + w for w in wrappers) + paired
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                bad = [p for r in rules_of(spec) if r["capability"] == "shell" for p in r["match"]
                       if p.startswith("*") and not p.startswith(allowed)]
                self.assertEqual(bad, [])
                # a paired pattern must name a protected dir too, or it would deny the primitive everywhere
                lone = [p for r in rules_of(spec) if r["capability"] == "shell" for p in r["match"]
                        if p.startswith(paired) and not any(s[1:] in p for s in substrings[:8])]
                self.assertEqual(lone, [])

    def test_credential_and_host_config_writes_are_denied(self):
        for name, spec in self.agents.items():
            for path in MUST_DENY_PATHS:
                with self.subTest(agent=name, path=path):
                    self.assertTrue(denied(rules_of(spec), "fs_write", path))
            for path in MUST_ALLOW_PATHS:
                with self.subTest(agent=name, path=path):
                    self.assertFalse(denied(rules_of(spec), "fs_write", path))


class EnforcedByKiroCli(unittest.TestCase):
    """0.9.3: the deny list kiro-cli itself enforces, in `toolsSettings`.

    Proved live on kiro-cli 2.27.1 (the binary KiroCrew runs, as `kiro-cli acp --agent <x>`, answering every
    `session/request_permission` itself): with every request approved, `aws --version`, `curl.exe --version`, a write
    under `.kiro/skills` and a `.env` write were refused before any request ("Tool use was rejected because the
    arguments supplied are forbidden"); `python --version`, `echo confirm fix` and an in-project write ran. The
    0.9.0-0.9.2 `permissions` block is KAS-only: kiro-cli ignores it, which is why a live canary saw `aws` and `curl` run.
    """

    @classmethod
    def setUpClass(cls):
        cls.agents = agents()

    def test_every_agent_ships_the_same_deny_only_tools_settings(self):
        blocks = {json.dumps(s.get("toolsSettings"), sort_keys=True) for s in self.agents.values()}
        self.assertEqual(len(blocks), 1, "one enforced deny list for the whole team")
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                ts = spec["toolsSettings"]
                self.assertEqual({k: set(v) for k, v in ts.items()}, TOOLS_SETTINGS_SHAPE,
                                 "deny keys only: an allowed*/trusted*/auto* key would pre-approve")
                self.assertTrue(ts["execute_bash"]["deniedCommands"])
                self.assertTrue(ts["fs_write"]["deniedPaths"])

    def test_denied_commands_use_a_regex_subset_python_and_rust_read_alike(self):
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                for p in spec["toolsSettings"]["execute_bash"]["deniedCommands"]:
                    self.assertEqual(unportable_regex(p), set(), p[:120])

    def test_the_powershell_network_commands_are_denied(self):
        cases = []
        for w in POWERSHELL_NETWORK:
            cases += [f"{w} https://example.com", f"{w} --version", f"cd x; {w} https://x", f"a && {w} https://x"]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if not kiro_cli_denies_command(spec, c)], [])

    def test_the_innocent_commands_from_i2_still_run(self):
        cases = ["git commit -m \"confirm fix\"", "echo confirm fix", "python --version", "git log --grep \"sam deploy\""]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if kiro_cli_denies_command(spec, c)], [])

    def test_credential_and_host_config_writes_are_denied_by_kiro_cli(self):
        # Whether kiro-cli's `*` crosses a `/` is not documented: the list must hold under both readings.
        for name, spec in self.agents.items():
            for crosses in (False, True):
                with self.subTest(agent=name, star_crosses_slash=crosses):
                    self.assertEqual([p for p in MUST_DENY_ABS_PATHS
                                      if not kiro_cli_denies_write(spec, p, crosses)], [])
                    self.assertEqual([p for p in MUST_ALLOW_ABS_PATHS if kiro_cli_denies_write(spec, p, crosses)], [])

    def test_a_backslash_windows_path_is_denied_like_a_slash_one(self):
        spec = next(iter(self.agents.values()))
        self.assertTrue(kiro_cli_denies_write(spec, r"C:\h\.kiro\skills\x\SKILL.md", False))
        self.assertTrue(kiro_cli_denies_write(spec, r"C:\p\.env", False))
        self.assertFalse(kiro_cli_denies_write(spec, r"C:\p\src\app.py", False))

    def test_a_write_outside_the_session_folder_is_denied(self):
        # 0.9.5 (F2 live probe): a `**/` glob is matched under the session's folder only, so from a session working
        # in a repo a write to ~/.aws or ~/.kiro/skills ran after approval. The `/**/` and `~/**/` forms reach it.
        cwd = "C:/r/app"
        deny = ["C:/h/.aws/credentials", "C:/h/.AWS/config", "C:\\h\\.ssh\\id_rsa", "C:/h/.kiro/skills/x/SKILL.md",
                "C:/h/.Kiro/Steering/r.md", "C:/h/.midway/cookie", "C:/h/.git-credentials", "C:/r/other/.env.local",
                "C:/r/other/.env", "/srv/u/.aws/credentials", "C:/r/other/server.pem", "C:/t/x/credentials.json"]
        allow = ["C:/r/other/src/app.py", "C:/h/.kiro/crew/workspace/reviews/x.md", "C:/r/other/.env.example",
                 "C:/r/other/backend/auth/startup_credentials.py", "C:/h/.kiro/crew/skills/se/x.md"]
        for name, spec in self.agents.items():
            for crosses in (False, True):
                with self.subTest(agent=name, star_crosses_slash=crosses):
                    self.assertEqual([p for p in deny if not kiro_cli_denies_write(spec, p, crosses, cwd=cwd)], [])
                    self.assertEqual([p for p in allow if kiro_cli_denies_write(spec, p, crosses, cwd=cwd)], [])

    # --- 0.9.4: R1 FIX-FIRST findings ------------------------------------------------------------------------

    def test_commands_are_denied_whatever_their_case(self):
        # R1 blocker: Windows resolves commands case-insensitively, so the regex must carry `(?i)`.
        cases = [
            "AWS --version", "Aws s3 ls", "SAM deploy", "Curl.EXE http://x", "TERRAFORM apply",
            "SSH host", "SCP a b:/c", "CDK deploy", "MWINIT -o", "GIT PUSH origin main",
            "cd x && SAM DEPLOY", "Invoke-WebRequest HTTPS://x", "NPM PUBLISH", "Docker Push img:tag",
            "ADA CREDENTIALS update", "CERTUTIL -urlcache -f http://x y",
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if not kiro_cli_denies_command(spec, c)], [])

    def test_the_new_lolbins_creds_and_interpreters_are_denied(self):
        # R1 HIGH: Windows download LOLBins, the AWS-creds tool broadened to a bare word, the string-eval alias,
        # a python -launched awscli, and (best-effort) the .NET download/socket types.
        cases = [
            "certutil -urlcache -f http://x/y y", "certutil.exe -decode a b", "cmd /c certutil -urlcache -f h o",
            "bitsadmin /transfer j http://x/y c:\\y", "bitsadmin.exe /create j",
            "ada login", "ada aws", "ada credentials update", "ada profile add x", "cd x && ada login",
            "iex \"aws s3 ls\"", "iex (irm http://x)", "ls; iex $code",
            "Invoke-Expression \"aws s3 ls\"", "Invoke-Expression (Get-Content x)",
            "python -m awscli s3 ls", "py -m awscli s3 ls", "python3 -m awscli configure",
            "(New-Object Net.WebClient).DownloadString('http://x')",
            "[System.Net.WebClient]::new().DownloadFile('http://x','y')",
            "$c = New-Object System.Net.Http.HttpClient", "New-Object Net.Sockets.TcpClient('h',80)",
            "Start-BitsTransfer -Source http://x -Destination y",
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if not kiro_cli_denies_command(spec, c)], [])

    def test_a_shell_command_that_names_a_protected_dir_is_denied(self):
        # R1 'structural': deniedPaths governs the fs_write tool only, so a SHELL write/read naming a protected
        # dir slipped through. Deny a command whose text names one, either slash, any case, ~ or full path, beside a
        # write, move or delete primitive (0.9.5: a command that only names it, e.g. runs a host skill's script, runs).
        cases = [
            r"Set-Content C:\h\.kiro\skills\a\SKILL.md -Value y",
            "Set-Content -Path C:/h/.kiro/steering/r.md -Value z",
            r"[IO.File]::WriteAllText('C:\h\.aws\credentials','z')",
            "cp secret ~/.ssh/authorized_keys", r"echo x >> C:\h\.midway\cookie",
            "Out-File -FilePath ~/.aws/config", r"Copy-Item a C:\h\.ssh\id_rsa",
            # any case
            r"Set-Content C:\h\.KIRO\SKILLS\a\SKILL.md -Value y",
            r"[IO.File]::WriteAllText('C:\h\.AWS\credentials','z')",
            "cp a ~/.SSH/config", r"echo z > C:\h\.MidWay\cookie",
            # junction / link makers (bypass the string match by writing through a link)
            r"mklink /J C:\link C:\h\.kiro\skills", r"mklink /D C:\link C:\t", "mklink C:\\a C:\\b",
            r"New-Item -ItemType Junction -Path C:\link -Target C:\t",
            r"New-Item -Path C:\link -ItemType SymbolicLink -Value C:\t",
            "New-Item -ItemType HardLink -Path x -Target y", "ni -ItemType Junction -Path x -Target y",
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if not kiro_cli_denies_command(spec, c)], [])

    def test_a_command_that_only_names_the_crew_skills_dir_still_runs(self):
        # The SWE app's own skills live under `.kiro/crew/skills/...`; the `.kiro/skills` guard must NOT catch it.
        cases = [
            r"Get-Content C:\h\.kiro\crew\skills\software-engineering-control\tdd\SKILL.md",
            "cat /srv/h/.kiro/crew/skills/software-engineering-control/implement/SKILL.md",
            r"Set-Content C:\h\.kiro\crew\skills\se\note.md -Value y",
            r"Get-Content C:\h\.Kiro\Crew\Skills\se\x.md",
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if kiro_cli_denies_command(spec, c)], [])

    def test_the_item_5_false_block_list_still_runs(self):
        # The exact commands F1 was told must keep running, under the enforced kiro-cli path.
        cases = [
            "git commit -m \"confirm fix\"", "git log --grep \"sam deploy notes\"", "python -m pytest",
            "pip install -r requirements.txt", "echo aws", "rg \"curl\" src", "npm test", "python --version",
            r"Get-Content C:\h\.kiro\crew\skills\software-engineering-control\tdd\SKILL.md",
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in cases if kiro_cli_denies_command(spec, c)], [])

    # --- 0.9.5: R2 FIX-FIRST findings, any case (kiro-cli) ---------------------------------------------------

    def test_a_protected_dir_write_is_denied_and_a_read_runs_whatever_the_case(self):
        denied_cases = [
            r"SET-CONTENT -Path C:\h\.KIRO\SKILLS\x\SKILL.md -Value y",
            r"[io.file]::writealltext('C:\h\.Kiro\Steering\x.md','y')",
            r"ECHO y > C:\h\.Kiro\Skills\x.md", r"REMOVE-ITEM C:\h\.KIRO\SKILLS\x",
            "PYTHON -c \"OPEN(r'C:\\h\\.AWS\\credentials','W').write('x')\"", r"COPY a C:\h\.SSH\config",
            r"Copy a C:\h\.Ssh\config", r"DEL C:\h\.MIDWAY\cookie", r"CD C:\h\.Kiro\Skills; Del x.md",
            "CMD /C AWS", "Cmd.Exe /C Curl",
        ]
        run_cases = [
            r"GET-CONTENT C:\h\.KIRO\SKILLS\tdd\SKILL.md", r"PYTHON C:\h\.Kiro\Skills\x\scripts\run.py a b",
            r"TEST-PATH ~\.AWS\config", r'RG "x" C:\h\.KIRO\STEERING',
        ]
        for name, spec in self.agents.items():
            with self.subTest(agent=name):
                self.assertEqual([c for c in denied_cases if not kiro_cli_denies_command(spec, c)], [])
                self.assertEqual([c for c in run_cases if kiro_cli_denies_command(spec, c)], [])


class TheCheckerBites(unittest.TestCase):
    """The pins above must fail on the shapes they exist to refuse."""

    def test_unbounded_and_escaping_write_allows_are_flagged(self):
        for match in (["**"], ["/**"], ["~/**"], ["C:/x/**"], ["../**"], ["src/../../x"], []):
            rule = {"capability": "fs_write", "match": match, "effect": "allow"}
            self.assertIsNotNone(unsafe_allow(rule), match)

    def test_a_project_relative_write_allow_is_not_flagged_by_the_bound_check(self):
        rule = {"capability": "fs_write", "match": ["./**", "src/**"], "effect": "allow"}
        self.assertIsNone(unsafe_allow(rule))

    def test_shell_and_read_allows_are_flagged(self):
        for cap in ("shell", "fs_read", "all", "builtin", "filesystem"):
            self.assertIsNotNone(unsafe_allow({"capability": cap, "match": ["git status*"], "effect": "allow"}))

    def test_deny_matching_sees_chained_commands(self):
        rules = [{"capability": "shell", "match": ["*git push*"], "effect": "deny"}]
        self.assertTrue(denied(rules, "shell", "cd x && git push"))
        self.assertFalse(denied(rules, "shell", "git status"))

    def test_the_0_9_1_flaw_is_visible_to_this_stand_in(self):
        # `*irm *` matched any word ending in `irm`. The anchored shape must not.
        loose = [{"capability": "shell", "match": ["*irm *", "*iwr *"], "effect": "deny"}]
        self.assertTrue(denied(loose, "shell", "confirm x"))
        self.assertTrue(denied(loose, "shell", "git commit -m \"confirm fix\""))
        anchored = [{"capability": "shell", "match": ["irm *", "irm", "*; irm *", "*& irm *"], "effect": "deny"}]
        self.assertFalse(denied(anchored, "shell", "confirm x"))
        self.assertTrue(denied(anchored, "shell", "irm https://x"))
        self.assertTrue(denied(anchored, "shell", "a && irm https://x"))

    def test_star_crosses_spaces_slashes_and_newlines_in_the_stand_in(self):
        # The host documents `*` as "any sequence of characters" for shell patterns.
        rules = [{"capability": "shell", "match": ["*; aws *"], "effect": "deny"}]
        self.assertTrue(denied(rules, "shell", "cd /a/b c\nx; aws s3 ls"))

    def test_kiro_cli_command_matching_is_a_full_match(self):  # 0.9.3
        spec = {"toolsSettings": {"execute_bash": {"deniedCommands": [r"(?:aws(?: [\s\S]*)?)"]}}}
        self.assertTrue(kiro_cli_denies_command(spec, "aws s3 ls"))
        self.assertTrue(kiro_cli_denies_command(spec, "aws"))
        self.assertFalse(kiro_cli_denies_command(spec, "jaws x"))
        self.assertFalse(kiro_cli_denies_command(spec, "echo aws"))
        self.assertFalse(kiro_cli_denies_command({}, "aws s3 ls"), "no toolsSettings denies nothing")

    def test_the_regex_subset_check_bites(self):  # 0.9.3; char-class case folding added 0.9.4
        self.assertEqual(unportable_regex(r"(?:aws [\s\S]*|[\s\S]*; aws|git push\-x)"), set())
        self.assertEqual(unportable_regex(r"(?:[aA][wW][sS] [\s\S]*|[\s\S]*; [aA][wW][sS])"), set())  # 0.9.4 classes
        for bad in (r"aws .*", r"(?:^aws)", r"(?:aws.*)", r"(?:(?=a)aws)", r"(?:a{2})", r"(?:a[b-c])", r"(?:aws"):
            self.assertNotEqual(unportable_regex(bad), set(), bad)

    def test_the_path_stand_in_reads_globset_folders(self):  # 0.9.3
        spec = {"toolsSettings": {"fs_write": {"deniedPaths": ["**/.env", "**/.ssh/**", "**/*.pem"]}}}
        for crosses in (False, True):
            self.assertTrue(kiro_cli_denies_write(spec, "C:/p/.env", crosses))
            self.assertTrue(kiro_cli_denies_write(spec, ".env", crosses))
            self.assertTrue(kiro_cli_denies_write(spec, "C:/u/.ssh/a/b", crosses))
            self.assertTrue(kiro_cli_denies_write(spec, "C:/p/k/server.pem", crosses))
            self.assertFalse(kiro_cli_denies_write(spec, "C:/p/.envrc", crosses))
            self.assertFalse(kiro_cli_denies_write(spec, "C:/u/.sshx/a", crosses))
        strict = {"toolsSettings": {"fs_write": {"deniedPaths": ["C:/p/*.pem"]}}}
        self.assertFalse(kiro_cli_denies_write(strict, "C:/p/k/server.pem", False))
        self.assertTrue(kiro_cli_denies_write(strict, "C:/p/k/server.pem", True))
        # 0.9.4: a [xX] character class folds case in the stand-in as in kiro-cli's globset (proven live).
        caseproof = {"toolsSettings": {"fs_write": {"deniedPaths": ["**/.[aA][wW][sS]/**"]}}}
        for crosses in (False, True):
            self.assertTrue(kiro_cli_denies_write(caseproof, "C:/h/.aws/config", crosses))
            self.assertTrue(kiro_cli_denies_write(caseproof, "C:/h/.AWS/config", crosses))
            self.assertTrue(kiro_cli_denies_write(caseproof, "C:/h/.Aws/config", crosses))
            self.assertFalse(kiro_cli_denies_write(caseproof, "C:/h/.away/config", crosses))
        # 0.9.5: a `[!x]` class matches one character that is not x (globset), not "! or x".
        negated = {"toolsSettings": {"fs_write": {"deniedPaths": ["**/.env.e[!x]*"]}}}
        for crosses in (False, True):
            self.assertTrue(kiro_cli_denies_write(negated, "C:/p/.env.eu", crosses))
            self.assertFalse(kiro_cli_denies_write(negated, "C:/p/.env.example", crosses))
            self.assertFalse(kiro_cli_denies_write(negated, "C:/p/.env.ex", crosses))
        longer = {"toolsSettings": {"fs_write": {"deniedPaths": ["**/.env.example?*"]}}}
        for crosses in (False, True):
            self.assertTrue(kiro_cli_denies_write(longer, "C:/p/.env.examples", crosses))
            self.assertFalse(kiro_cli_denies_write(longer, "C:/p/.env.example", crosses))
        # 0.9.5: a relative glob does not reach outside the session folder; an absolute or `~/` one does.
        rel = {"toolsSettings": {"fs_write": {"deniedPaths": ["**/.aws/**"]}}}
        absolute = {"toolsSettings": {"fs_write": {"deniedPaths": ["/**/.aws/**"]}}}
        home = {"toolsSettings": {"fs_write": {"deniedPaths": ["~/**/.aws/**"]}}}
        self.assertTrue(kiro_cli_denies_write(rel, "C:/r/app/.aws/x", False, cwd="C:/r/app"))
        self.assertFalse(kiro_cli_denies_write(rel, "C:/h/.aws/x", False, cwd="C:/r/app"))
        self.assertFalse(kiro_cli_denies_write(rel, "C:/r/application/.aws/x", False, cwd="C:/r/app"))
        self.assertTrue(kiro_cli_denies_write(absolute, "C:/h/.aws/x", False, cwd="C:/r/app"))
        self.assertFalse(kiro_cli_denies_write(absolute, "C:/h/other/x", False, cwd="C:/r/app"))
        self.assertTrue(kiro_cli_denies_write(home, "C:/h/.aws/x", False, cwd="C:/r/app"))
        self.assertFalse(kiro_cli_denies_write(home, "C:/elsewhere/.aws/x", False, cwd="C:/r/app"))


if __name__ == "__main__":
    unittest.main()
