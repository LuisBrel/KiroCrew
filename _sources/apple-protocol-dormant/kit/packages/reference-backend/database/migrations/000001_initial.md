# Initial migration procedure

Apply inside a maintenance-aware deployment after a fresh backup and connection-capacity check. The forward migration takes one transaction-scoped advisory lock. For rollback, first verify no production data must be retained; export account/project/task counts and checksums, stop writers, run the down migration, then confirm all four relations are absent. This destructive rollback requires explicit production approval and is suitable only before first production use; later migrations must preserve data through compatibility phases.
