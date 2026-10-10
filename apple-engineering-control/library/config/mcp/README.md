# Opt-in MCP client configuration

These templates do not install, enable, authenticate or start anything. Review [tool policy](../../docs/steering/TOOL_POLICY.md) and [integration decision](../../docs/engineering/XCODEBUILDMCP.md) first. Replace `/ABS/KIT` and `/ABS/REPO`; the paths may differ in attached mode. Start a new client session and inspect actual discovery, permissions, cwd and tools.

`codex.example.toml` is a snippet for a trusted project/client MCP configuration; merge, do not overwrite. `claude.example.json` uses the MCP server mapping. `cursor.example.json` uses Cursor's server mapping. Consult current upstream client docs before adoption. Configurations reference our wrapper rather than an unpinned download.

`native-xcode.example.toml` is an alternative native bridge, **not** another required server. Do not enable native and duplicate upstream IDE bridges without a reason. Read A38/T10 and the installed Xcode documentation. All examples are syntax-checked, not runtime client-tested.

Canonical skills live in `.agents/skills`. For Claude's discovery layout use the separate `install_client_skills.py` dry-run/apply workflow. MCP tool configuration and skill discovery are separate mechanisms; configuring one does not prove the other works.
