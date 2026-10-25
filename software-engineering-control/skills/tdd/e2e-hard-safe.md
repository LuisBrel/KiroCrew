# Hard-safe end-to-end runs

Read this before driving a real frontend against a real backend in a browser, as a user would, on a machine
where the same backend can also reach live systems.

## Rules

- When you plan an end-to-end run, do not rely on care alone to avoid live writes. Put a hard boundary in the
  server's start-up: a dry-run switch that turns every write into a no-op, a mock data source, and a forced test
  role. The run is only safe if a write is impossible, not just unlikely.
- When you start the server, do not launch it until a preflight script has checked every gate and exited 0: the
  switches above, a free port that is not the real app's port, and the browser and runtimes the run needs. A
  gate that fails stops the launch; it does not become a warning.
- When you set the gates as environment variables, do not set them in a different shell from the one that starts
  the server. They must be inherited, or the server runs without them.
- When the real app is already running, do not stop it or take its port. Use your own port.
- Before each check, do not trust the environment you set at launch. Read the mode back from the server itself
  (a health or diagnostics endpoint): a cache refresh or a restart can drop an override while the process keeps
  running.
- When a check needs a permission group, do not use a real user's group. Force a named test group and read it
  back from the server.
- When the run is over, do not leave the server or the browser open. Stop only the processes you started, and
  confirm the port is free.

## Report

Name the gates and their read-back values, the screenshots or responses taken, and every check that could not
run as NOT CHECKED.
