#!/bin/sh
# The owner retired the Protocol no-tools MCP. Never inherit a provider default.
# This existing launcher remains only to make old registrations fail explicitly.
printf '%s\n' 'Protocol launch disabled: required MCP safety transport was retired.' >&2
exit 78
