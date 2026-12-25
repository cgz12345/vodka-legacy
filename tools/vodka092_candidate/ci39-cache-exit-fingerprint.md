# CI39: exact legacy cache fingerprint after shutdown diagnostics

Run 51728267650 / job 159910996953 had one failed runtime regression: `pipeline::inline_v2::tests::legacy_v1_fingerprint`. Launcher regression passed. The CI34 exit cache diagnostics changed `pipeline.rs`, which the existing legacy hash deliberately keys. The old golden values remained unchanged.

Using the unchanged `legacy_pass` and Rust 1.98.1 with BLAKE3, the prior source recomputes both previous LF/CRLF golden values. The exact CI35 and CI38 source recomputes LF `599dddde153b6f79464fc5be88cc01abc339ce30dccc5be8f220aa1213554d3b` (matches actual Windows CI) and CRLF `7bd491655e9cf127c25207353d076c3380e2047d3f7833158c3b0689cdb73811`. Update only the expected hashes; do not relax the test or change cache invalidation. CI38 pipeline.rs is byte-identical to CI35. No physical hardware claim; the candidate still requires full Windows CI.
