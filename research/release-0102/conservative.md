# Conservative 0.10.2 candidate

This branch isolates changes for qualification. Device removal remains unresolved. No claim of physical stability, frame rate parity or lighting repair follows from this source comparison.

The base is the official 0.10.1 source archive, SHA-256 66c1d8c1f9934eb0043c05d81e93bf8be7c6b5f165018e3c79580d7aa624a1ba, Git tree a9d3f0bba4267ae724b57a9cf281b1602397609d. The reference staging commit f482c038a742249f53cecd99e51a40b17af5c4fd retains the full experimental patch history. Its source tree is 167a2da461017dc985c9ca20514789364f01f6c6. No experimental BVH code is added.

The [workflow](../../.github/workflows/release-0102-candidate.yml) pins the input digest and resulting Git tree for each of the 34 applications. The numbering below follows the original maintenance series. The workflow omits 17 and 26 entirely, narrows 25 and 27, rebases 29 and 31, then applies the version, opt-out and changelog patches. The resulting tree is 64254516e68f8eda12054fb2be9fb9eebf2bf8f0.

|Leaf|Decision and scope|
|---|---|
|01|Keep normal launcher save backups. Only isolated data directories should be used for testing.|
|02|Keep the frame-generation input stamp checks. FG was disabled in the comparison.|
|03|Keep FSR drop classification for generated frames.|
|04|Keep native AMD 66a1 scalar prep selection.|
|05|Keep bounded indirect refusal diagnostics. The extra counters require explicit opt-in. The indirect refusal logging sites differ from the base.|
|06|Keep shared reset diagnostics. Logging is gated and changes no graphics queue fence.|
|07|Keep NGX origin reporting. The comparison uses XeSS.|
|08|Keep the optional texture arena pressure limit. Without the switch the spare trim returns early and refill still uses the old threshold. Pressure sampling adds atomic reads.|
|09|Keep the explicit Streamline launcher selection checks.|
|10|Keep disk-full reporting in the launcher.|
|11|Keep the mixed prep isolation switch. Without it the existing grouped decision also controls mixed prep.|
|12|Keep native AMD 6fdf scalar prep selection.|
|13|Keep the explicit Vega 20 Wine ring option.|
|14|Keep explicit memory cap handling. The smallest valid requested cap wins. With no environment caps the original CLI budget applies.|
|15|Keep watchdog caller validation in launcher crash classification.|
|16|Keep opt-in 1080p focus isolation. Without the option the focus mask is false and no extra layout retry occurs. Mask construction still adds CPU work.|
|17|Defer the early owned-texture release notification. Omit both the patch and its reversal. Keep borrowed and loaded texture lifecycle tests.|
|18|Keep opt-in RDNA1 arena sizing inside the existing budget.|
|19|Keep the corrected 64-byte ResourceDesc1 array stride, field offsets and unaligned reads. Restoring 72 bytes would misread later entries. This is an intentional default ABI difference.|
|20|Keep bounded save migration and retirement checks.|
|21|Keep eviction reason accounting. The same sampled cap feeds budget and burst handling. No new GPU eviction threshold.|
|22|Keep opt-in RDNA1 residency priorities. Other hardware keeps the existing heap tiers.|
|23|Keep the four-core SMT translator policy. Worker scheduling can change for that topology irrespective of GPU.|
|24|Keep explicit card page accounting. Disabled calls check the switch before recording a tag.|
|25|Keep the removal sentinel classification only. Retire removed fences outside the paging lock and never recycle them. Defer the extra pending-fence probe, cursor, switch and between-prune reuse. Normal enqueue, queue wait and fallback code match the base. The prune retirement vector also retains any removed fence.|
|26|Defer sparse far-edge placement and transaction reordering. Even with first-fit the original patch changed whether backing preceded range reservation. Restore both pieces.rs and sparse.rs verbatim and test the original coalescing and boundary rules.|
|27|Defer indexed upload lookup. The base performs its original ordered lookups and keeps its original deferred fill and backing ownership. Adapt the overlap, end-of-range, clear and high-address tests to upload_block_left. Keep the WARP bias test.|
|28|Keep unknown GPU budget handling in the launcher. A known budget remains available.|
|29|Keep opt-in two-block page preservation. The default passes no reservation order and uses the original lowest fitting address. Rebase only the manifest context around the omitted leaf 25 switch.|
|30|Keep native AMD 67df scalar policy limited to 7680–8192 MiB dedicated.|
|31|Keep the opt-in Polaris arena with the same footprint. Rebase only the manifest context around the omitted leaf 25 switch.|
|32|Keep the near-texture priority option. Without it the ordinary band drop function remains selected.|
|33|Keep XeFG present reporting. No generation was requested in the comparison.|

The launcher and core retain the NVIDIA driver settings opt-out for both preparation and gameplay. Select **Leave driver settings unchanged** when testing without driver changes. The default remains 1 GiB. The final changelog records the deferrals.

## Verification limits

The source check compares the staged index with the archived base before committing. It checks identical queue, descriptor, fence, barrier, heap feed and sparse geometry sources, the draw prefix up to indirect execution, paging enqueue and gate functions, and the host file after excluding two optional calls. It does not imply identical compiled instructions, allocation timing or device behavior. The archive check validates both executable build stamps, the source archive commit, CRCs, digests and the five-profile shader-key result. Removed experiment tests remain on the reference branch.

The generic device removal result and past retirement snapshots do not identify a faulting resource. A failed run with the notification already absent rules out its necessity for that symptom. A successful synthetic test cannot establish a physical fix.
