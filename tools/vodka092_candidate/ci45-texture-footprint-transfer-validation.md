# CI45: native footprint transfer and partial readback validation

Reject out-of-bounds native texture subresources and multisample buffer copies before recording, and validate box/offset/extent for same-family single-plane uncompressed 2D uploads and readbacks. The actual retained texture copy is used for both GPU resource and state accounting. Cross-family, BC, planar and other specialized native format interpretations retain their previous geometry behavior apart from the universal sample/index checks.

A partial readback that fills only part of a larger footprint copies back only the actually written rows and bytes to title memory, with the actual native footprint row stride. This avoids copying unwritten trailing texels from a recycled readback buffer. Existing callers of the old full-row API keep its original stride. GPU-owned readback now records GPU-work/indirect-epoch bookkeeping as the ordinary readback path already did.

The exact extracted region fixture passed; full Windows native CI and hardware confirmation remain separate. This is a code-level hazard, not a proven cause of an individual community TDR.
