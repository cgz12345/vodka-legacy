# CI56: malformed OM inputs and clear resource lifetime

- Validate OM count <= 8 and non-null array pointer for nonzero count before reading title handles or allocating. A contiguous range has checked arithmetic; a zero start is only meaningful for an explicitly empty single slot. Malformed calls flush prior deferred draws, invalidate the OM state (not a successful empty binding), and refuse further graphics until a valid rebind.
- Clear RTV/DSV acquires a live registered title texture pin before consulting raw object addresses, including native descriptor validation and the actual clear. A null or stale record has no live target and is refused. Existing CI51 shape/format/read-only checks remain.
- Exact extracted pure range fixture 1/1 passed; Windows scoped offline runtime/HLE tests typechecked normal 34.54 s and diagnostics 36.27 s. Native runtime fixture execution awaits CI. No GPU/hardware diagnosis or performance claim.
- Base e788ada699a35ff662c9b03977a52cbdb4f4c4ec, resultant source 638ae1bde77254af482f23c5851e6d8db553709d.
