# CI46: readback item allocation and native copy validation

Validate the item's mip and array slice using checked flattening, refuse multisampled textures and invalid driver footprint output, and check the whole pitched readback allocation including padding before allocating. The title's 3D mip selection retains its previous single-subresource-per-level semantics.

Before actual item CopyTextureRegion recording, query the current native texture's exact subresource footprint, check format/extent/minimum pitch and the actual destination buffer allocation span. This guards stale or incompatible items after a native resource change. No barrier or copy is recorded for invalid inputs; existing source layout bracketing is unchanged. Exact extracted mip and overflow/alignment fixture passed; native CI and hardware verification remain separate.
