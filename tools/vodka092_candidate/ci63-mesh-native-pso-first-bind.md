# CI63: native PSO first-bind ownership

- First bind protection (upstream first-bind driver workaround) is now tracked independently for each known native PSO of a title pipeline, including alternate Mesh compute/graphics, fused and indexed variants. Deferred draws retain the exact token set. Shared preparation/compact PSOs retain their own token. Unknown later siblings conservatively use the existing stripe lock.
- Pure extracted production tests 5/5 passed, including concurrent bind and exact distinct PSO identity/alias deduplication. Scoped Windows runtime and diagnostics tests typechecked (78s, 86s). This is synchronization correctness, not proof of improved real-game speed or eliminated hangs.
- Base fdfefabfcec915af0594987b4bdcc2b1e6b983ee, output b45a0c9f84b1bd8b93932c5d07fb28b19eed8ded.
