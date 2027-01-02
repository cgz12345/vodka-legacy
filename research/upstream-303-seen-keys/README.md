# Upstream 21:30 UTC review, 2027-01-02 — unpublished

Continued stable 1.1.5 and 1.1.6-beta.2 are unchanged. Legacy remains the 1.1.3 migration, without experimental software BVH. No release or hardware acceptance.

| PR | Exact head / diff SHA-256 | Legacy decision |
|---|---|---|
| [303](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/303) | 38ab0e9f574da37fb0553ec91f8b507a70d6d591 / 30a9697675a7a7f32258642c13dd8f091c6af92110719c6bdf8b5902e21e9d36 | Narrow adaptation below. |
| [309](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/309) | 6c93439bae35b29cdde72675e7bb18f41a52ec9c / 885cdd3a8d360cee3063f61f4ace4e972f3ec2d07a586c19c6c7a1af798aeed2 | Audio queue lazy check; Legacy filter is still inline. Requires separate haptics tests; not needed for GPU correctness. |
| [299](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/299) | 438673dcf330ab1b4d8e3577f7d3b9cefaf5c513 / 55ed8eae32138501a359fe674e467860775d8bf1a57633faf2b7388606c3149c | Carrier tail placement bookkeeping; applies cleanly to stock but changes scheduling state; defer until placement/sealing and concurrency contracts are checked. |
| [297](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/297) | c5c0b66dc32a5189ebd68b0cb038e5da0689090e / 0b63f8fc5c10747d5bef3b50f60a5b510c2ba818f82b5a99dfbf1586abe59f48 | Ready queue fast claim; applies cleanly but scheduling uniqueness and order must be shown before importing. |
| [295](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/295) | 40f3baa54e697318ea57a61c3bb3a37bca72aef8 / 6c944505edf4a45ffd36264fa2c4174469eeb553e583c5bc62f700ea0dce317b | Changes barrier classification and drops some buffer probes; patch conflicts with Legacy tests. No import without equivalent resource/lifetime/order proof. |
| [1332](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1332) | 1d16bdfc19d2b9a72bc7e9805276ce23bf83e087 / 2e0ef365704a94c2a48542489ed1fbb321c3f849dca5a12a4868b9864153fd51 | Native hardware RT reserved instance table / zero geometry header, relies on tiled-resource constraints. Not a NoRT/NoMesh fix; not imported. |

## #303 exact-key adaptation

The public 0.10.2 source includes a separate dispatched-receipt category and lacks the newer upstream entry::drew hook. Preserve the existing recording, persistence, and category semantics; do not import that hook or change the disk cache format, resource allocation, queue order, or shader data. Use fixed-byte sets for the expected 32-byte pipeline keys and 16-byte shader hashes; preserve exact strings for all other lengths (including UTF-8). Each category remains independent. New test compares insert results directly against the old HashSet across duplicate, unexpected-length and UTF-8 keys, plus all five receipt categories. Existing persistent-replay and stream tests are also required.

Patch: `seen.patch`, SHA-256 `9af953fb69915f7a1fd2dcbfdabb2d64075319d1bb5aaa0ddd23dda3dd383b67`, pinned wrapper `c2d6dee374551071a50c848561edd74f80242038`. Independently downloaded bytes match and strict replay on exact official tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` gives isolated tree `f2b48fe7426d06980b616cac13305c7ed52eb11f`. All prior 51 patch digests and intermediate trees independently rechecked; applying this as leaf 52 gives `e3fcf5902959ca17c77ae29991a2fffbbf610171`, whitespace check passed. [Isolated Windows CI](https://github.com/cgz12345/vodka-legacy/actions/runs/53361371638) pending. Not a measured FPS improvement; no new complete candidate package or physical acceptance.
