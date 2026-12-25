# CI60: actual typed native OM and graphics PSO formats

- Compare known live RTV/DSV types against the actual built graphics PSO's native typed slots. Unknown or absent slots are not inferred to be mismatches. Cache successful checks per real PSO and OM binding.
- Microsoft [D3D12 CPU Efficiency](https://microsoft.github.io/DirectX-Specs/d3d/CPUEfficiency.html) documents matching OM attachments and PSO formats/sample counts. No new GPU query on draws. A proved mismatch refuses the invalid draw rather than submitting it.
- Extracted actual pure fixture 1/1 passed; scoped Windows normal 32.08s and diagnostics 33.44s passed. Native GPU execution and performance pending; no particular hardware report proven solved.
- Base 7813a973d177c204f0b7c4b32ab4e80baf66e50d, output d8b11764aa51f74b4b63f93b806b7d9b6dcc1c93.
