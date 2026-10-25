# Windows PowerShell 5.1 traps

Read this before a reference sweep, a count over a log, a `.ps1` file or a native-command check on Windows
PowerShell 5.1. Each trap fails quietly: the output looks like a clean answer.

## Searching and counting

- When sweeping for references with `Select-String -Path 'dir\**\*.py'`, do not trust the result: `**` matches
  one directory level, so deeper files are skipped and the command still exits 0. Build the file list with
  `Get-ChildItem -Recurse -File -Include <exts>`, print its count, then pipe it in.
- When a sweep reports zero hits for something that ships, do not call it unused. Search for a string you know is
  there first (a positive control); if that finds nothing too, the query is broken.
- When counting lines in a log another process holds open, do not read it with `[System.IO.File]::ReadAllText`.
  It throws, and a script that continues prints 0 for every later count. Stream it instead, and confirm the read
  worked before you print a number.

## Writing scripts and text

- When writing a `.ps1` file, do not put any non-ASCII character in it, not even in a comment. PowerShell 5.1
  reads a file without a byte-order mark as the local code page, and the parse error then points at correct
  code.
- When naming a variable, do not use `$host` or `$pid`: they are read-only automatic variables. When naming a
  function, do not reuse a built-in alias (`rd`, `rm`, `gc`, `cp`): the alias wins and runs a different command.
- When you need text from git or another tool in a file, do not use `>` or `Out-File`: they write UTF-16. Let
  the tool write the file (`git diff --output=<file>`), or run it from Python and write UTF-8 yourself.
- When writing UTF-8 from PowerShell, do not use `Set-Content -Encoding utf8`: it adds a byte-order mark, which
  breaks JSON readers and templates. Write without one, or write from Python.
- When calling a `[System.IO.File]` method, do not pass a relative path: it resolves against the process
  directory, which `Set-Location` does not change.

## Native commands

- When a piped native command (a test runner, git, a cloud CLI) shows exit 1, do not read that as the verdict:
  text on stderr is turned into an error. Redirect the run to a log and trust the tool's own summary line or the
  exit code of the redirected run.
- When passing a glob to a native command, do not leave it for the command to expand: PowerShell passes it
  literally. Expand it first: `$f = @((Get-ChildItem tests -Filter 'test_x*.py').FullName)`.
- When a native command is still running, do not pipe it into `Select-Object -First N`: that stops the command
  part way.
- When a check expects a resource to be absent, do not count every non-zero exit as "absent". Pass only on the
  documented not-found answer; an expired credential, a timeout or garbled output must fail.
