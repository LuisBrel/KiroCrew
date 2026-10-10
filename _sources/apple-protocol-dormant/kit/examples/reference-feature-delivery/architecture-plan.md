# Architecture Plan

Add `dueAt` and `reminderOffset` to domain/transport/persistence models through an additive API version. A `ReminderScheduling` protocol maps canonical task state to local notification requests. The repository queues idempotent changes and schedules only after local commit; replay reconciles identifiers. The main actor owns presentation state; scheduling and persistence adapters are isolated and cancellation-aware.
