# Device and simulator matrix

Run the device lab with `expand` for the default risk-focused matrix, `--pairwise` for minimum pair coverage, or `--full-matrix` for every combination. Device identities are resolved from the target platform tooling at execution time. Launch arguments map each condition to deterministic fixture adapters. Reports use JUnit and Markdown envelopes; where the required host tooling is absent the execution status is `NOT_RUN_ENVIRONMENT_UNAVAILABLE`.
