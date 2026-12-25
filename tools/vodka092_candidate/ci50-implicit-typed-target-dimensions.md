# CI50: default typeless render/depth view dimensions

A title's implicit RTV/DSV on a native typeless texture no longer synthesizes a single-slice 2D descriptor unconditionally. The existing typed format selection now uses the actual retained native geometry for 1D, 2D, 2D array, 2D MSAA and MSAA array views, plus 3D RTV depth slices. Explicit descriptions and genuinely default typed native views are unchanged. Array ranges start at mip/slice zero and cover the default extent. This avoids an invalid dimension or accidentally selecting only part of an array; it is not a proven individual player crash cause.

The exact extracted native-layout tests passed; physical GPU validation remains separate.
