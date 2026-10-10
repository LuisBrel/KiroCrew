# Initialize Encrypted Onboarding

- **Status:** implemented

## Purpose

Explicit-user initialization of the local Luis-B shell, privacy defaults, timezone, locale, and IICS domain map.

## Boundary

- Operates through the governed LifeOS service and dispatcher boundary.
- Stores no credentials or raw external-content payloads in audit traces.
- Does not convert research content into personal evidence or Luis-B identity.
- External research content remains tainted until separately verified and synthesized.