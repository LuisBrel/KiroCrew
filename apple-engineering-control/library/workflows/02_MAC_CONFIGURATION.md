# Configure the Mac and choose the toolchain


**Trigger:** first setup, new workstation, Xcode update or build-environment failure.
**Load:** `project-configuration`, `signing-ci`, `dependency-supply-chain`, optionally `xcodebuildmcp`.

1. Read A02 (submission requirements) and A03 (Xcode/macOS compatibility) from [sources](../research/SOURCES.md). Select a compatible **released** Xcode rather than blindly selecting the first/beta row. A vendor tool's minimum Xcode version is not Apple's upload requirement.
2. Run `bash scripts/doctor.sh` on the Mac and inspect `sw_vers`, `xcode-select -p`, `xcodebuild -version`, `xcodebuild -showsdks`, `xcrun simctl list devices available`, Python and Swift versions. Record actual output with private paths redacted when sharing. The doctor is an inspection, not an installer.
3. The owner installs/accepts Xcode and any requested components/license. Selecting a developer directory changes machine state; prefer scoped `DEVELOPER_DIR` where appropriate and never use sudo or license acceptance without authorization.
4. Choose project generation, deployment minimum, bundle prefix, Swift settings, local persistence and product IDs. Replace placeholder IDs deliberately. Keep `config/toolchain-lock.json` and project decision records synchronized.
5. Review package manifests, macros, build phases and plugin code before a build. A trusted repository can still introduce a new untrusted dependency. Commit resolved dependency versions where applicable. Do not automatically approve macro/plugin bypass flags.
6. Create test simulators only when required and approved. Assign one simulator to one active UI worker; use separate DerivedData per worktree/task. Do not erase unrelated simulators to fix a build.
7. Decide direct CLI versus optional [XcodeBuildMCP](../docs/engineering/XCODEBUILDMCP.md). Inspect its version, privacy controls and advertised schemas. Do not install it as an app dependency or enable paid telemetry/services in the product.
8. Run simulator build/test through `scripts/run_checks.py` after code review. Keep receipt/log, actual test count, toolchain and destination. Run an independent native build without unreviewed validation bypasses before treating MCP success as release evidence.
9. Signing belongs to a separate owner-controlled setup: team selection, App ID, capabilities and development credentials. No `.p8`, `.p12`, profiles, session tokens or passwords in the repository.

**Output:** reproducible local environment record and native build evidence, or an explicit blocker.
**Stop:** incompatible host, beta accidentally selected, signing secrets exposed, external tools unreviewed, or client cannot find intended project.
**Sources:** A02/A03/A25; T02–T10. CI template is manual and not a substitute for hardware testing.

## v2.1 execution path
Follow [native validation](../docs/engineering/NATIVE_VALIDATION.md). The pin is XcodeGen 2.46.0; its presence alone does not certify compatibility. `mac_build.sh` now previews by default. Preserve the native unit/UI scheme action and run `native_contract.py` after project changes. GitHub native CI is manual-only and not run in this archive.
