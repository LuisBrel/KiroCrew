# Date-planning adapters

date-planner owns intake, city/budget/mood fit, venue verification, travel,
weather fallback, plan structure, consent, and approval. Provider access is a
separate, session-specific capability, not something this skill installs.

## Available capability first

1. Use an actually available authorized research/browser tool to verify public
   venue facts. The existence of Ego Browser guidance does not establish that
   the browser or an authenticated session is connected.
2. For mutual availability, use only an actually connected read-only calendar
   capability with known calendar IDs and permission to inspect both calendars.
   Do not invent IDs, assume access, or treat an unread calendar as free time.
3. When that capability is missing, plan from the user's stated time window and
   label mutual calendar availability unverified. Already-fetched material must
   retain its source and date; expired venue facts require fresh verification.

## Retired and candidate routes

The Monitoring MCP and its former mutual-free-slot tool are retired. Do not
import the deleted source path, call the old interface, start another service,
or install a fallback. Its absence does not prevent source-grounded planning.
The frozen candidate's Web Research proposal tool is not an implicitly approved
replacement: search proposals are not verified opening hours, prices, travel,
or availability. Candidate presence grants no deployment authority.

Network errors must remain visible; retries must be bounded. Nothing here books,
sends a message, or modifies a calendar. Those effects require the exact approval
boundary in the parent skill and the actual connected provider.
