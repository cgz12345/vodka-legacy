# CI53: preserve explicitly empty RTV slots

A zero title RTV handle is now represented as an explicit null record rather than disappearing from the output-merger slot list. At native binding it receives a typed null RTV from the already recorded graphics PSO's format and sample count; unknown/typeless/depth format and unavailable PSO hints still refuse the incomplete bind instead of fabricating a target. No pipeline compile is triggered merely to resolve the hint. When the PSO changes with a zero slot still bound, replay the OM binding before the next draw. An unknown **nonzero** descriptor remains unavailable, not a typed null guess.

A native descriptor fixture covers concrete single-sample/MSAA formats and refused unknown/typeless/depth formats. Native CI and hardware verification remain separate.
