# CI51: native target clear geometry and depth components

Before a native RTV/DSV clear, validate the actual retained native texture's flags, view type, mip, array/depth/plane ranges, sample count and format family/cast information. DSV clears must write a permitted component, use finite depth within [0,1] when clearing depth, and cannot clear a read-only component or stencil in a depth-only format. Nonzero rectangle counts with null pointers no longer accidentally become full clears. Use the same actual retained resource for state tracking and command recording. Existing private shadow clear selection remains unchanged.

The exact extracted range/component fixture passed. Invalid requests are omitted with bounded diagnostics; this is not an attributed community TDR fix.
