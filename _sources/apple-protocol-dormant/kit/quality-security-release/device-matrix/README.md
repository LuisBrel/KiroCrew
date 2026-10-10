# Device and simulator matrix

Run `apple-device-lab expand` for the default risk-focused matrix, `--pairwise` for minimum pair coverage, or `--full-matrix` for every combination. Simulator UUIDs are resolved from `xcrun simctl` at execution time. Launch arguments map each condition to deterministic fixture adapters. Reports use JUnit and Markdown envelopes; off macOS the execution status is `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
