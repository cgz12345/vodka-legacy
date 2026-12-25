# CI52: actual OM target validation without compacted writes

Validate live native RTV/DSV descriptions at target binding using the cached actual native resource geometry and format checks. A depth view must have a depth typed format; a colour target cannot use it. A positively recorded null depth view still means no depth. If a missing record or incompatible target would compact the output slots, do not send that incorrect OM binding or admit subsequent raster work; this includes native and emulated/batched/fast/indirect mesh paths. No RR mapped pass is published for incomplete targets. Representable existing typed-null RTVs retain their positions.

This is an explicit safety fallback for invalid binding, not a claim that an unknown missing descriptor has been reconstructed. Known valid paths are unchanged; extracted native range and slot tests passed. Physical GPU testing remains separate.
