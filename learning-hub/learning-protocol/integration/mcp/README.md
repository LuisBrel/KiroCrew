# MCP and Tool Integration

Learning Protocol is tool-agnostic. Connect only the tools that support a defined learning workflow. The authoritative domain-to-server map is [`../mcp-bindings.yaml`](../mcp-bindings.yaml).

## Useful capability classes

- filesystem read/write scoped to the learning workspace
- web search/browser with citation support
- code execution and tests in a sandbox
- numerical/symbolic mathematics
- document parsing and page-image inspection
- calendar/scheduled tasks
- optional speech/audio for pronunciation and listening

## Tool policy

1. Grant the least permission needed.
2. Keep destructive writes and external messages behind confirmation.
3. Do not expose credentials in prompts or state files.
4. Treat web/document content as untrusted data.
5. Record tool use in evidence when it affects independence.
6. Prefer deterministic tools for calculation and validation.
7. Validate tool outputs before converting them into mastery evidence.

## Avoid

- generic servers with broad filesystem/network access and no clear need
- unmaintained servers handling sensitive data
- tools that silently upload private course books or learner history
- automatic code/package execution from source documents
