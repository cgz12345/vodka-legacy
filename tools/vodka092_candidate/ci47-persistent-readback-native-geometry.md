# CI47: validate persistent readback allocation geometry

Persistent texture-to-CPU readback buffers now retain the actual native geometry and subresource shape their allocation was validated against. The full padded footprint span is checked without overflow and actual native depth/multisample/buffer resources are refused. Submission work is filtered against the retained geometry before any trailing barriers or native copies; incompatible textures no longer write a stale allocation. An exact geometry match uses cheap cached immutable values, without a new per-frame driver query. First-copy bookkeeping uses the same geometry test.

Exact extracted geometry fixture passed; Windows CI and physical GPU tests remain separate. No diagnosis is claimed for an individual player report.
