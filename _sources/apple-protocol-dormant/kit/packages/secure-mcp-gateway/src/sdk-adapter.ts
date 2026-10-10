/**
 * Adapter seam for the official @modelcontextprotocol/sdk v2 transport.
 *
 * Core policy and invocation code deliberately has no registry-time dependency so security tests run
 * offline. A deployment profile can pass the SDK's structurally compatible registration function here.
 */
export interface McpRegistrationSurface {
  registerTool(name: string, metadata: { description: string }, handler: (argumentsValue: unknown) => Promise<unknown>): void;
}

export function bindOfficialSdk(surface: McpRegistrationSurface, invoke: (name: string, input: unknown) => Promise<unknown>): void {
  for (const name of ["filesystem.read_workspace", "filesystem.list_workspace", "filesystem.write_owned_paths", "control_plane.read_status"]) {
    surface.registerTool(name, { description: "Secured through the Apple Agent System gateway pipeline." }, async (input) => await invoke(name, input));
  }
}
