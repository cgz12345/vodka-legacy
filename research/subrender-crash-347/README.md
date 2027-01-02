# #347 title crash: subrender stack evidence, not a proven cause

See [exact log analysis](../thin-submission-347/README.md) and
[reporter comment](https://github.com/cgz12345/vodka-legacy/issues/347#issuecomment-8295239415).
Fault location title+0x32a679c is an access violation on an invalid
noncanonical pointer. The stack's title+0x43c4314 return address is exactly
after the byte-verified `SITE_EXEC` call at title+0x43c430f to title+0x43c4370,
wrapped by `apps/larp/src/subrender.rs::lpt_exec_task`. Another stack frame
title+0x43c4591 is within that target's vicinity. This places the exception
within a call chain from the subrender-task wrapper; it **does not identify
the active phase or prove a task scheduler, GPU, lighting, RAM or allocation
failure**. Do not infer root cause from a candidate register value, skip
unknown title instructions, or swallow the exception.

The same player's log shows eight title rendering threads, four deferred
translators, eight logical CPU threads, LPT Dynamic, defer-wake on. The
official Legacy default `default_workers(8,8)` is six (Auto, async off).
Selected eight suggests an explicit setting or different effective pool,
but the log does not include that specific setting. The existing launcher
Rendering threads / Auto option is reasonable for ordinary play if set to 8;
do not force a change or request deliberate chase reproduction. The
maintainer's [existing reply](https://github.com/cgz12345/vodka-legacy/issues/347#issuecomment-8295305548)
was updated once to include this lead.

Upstream mirror search found no matches for the exact two title offsets
32a679c and 32a4270. Analogous police chase [#772](https://git.gtahub.st/ClemEsBot1/vodka-continued/issues/772)
recorded a GPU failure 0x887A0005 on RX7900XTX/Linux, not this stack.
[#1224](https://git.gtahub.st/ClemEsBot1/vodka-continued/issues/1224) has
an NVIDIA driver-DLL AV then DEVICE_HUNG, not this title AV; [#1254](https://git.gtahub.st/ClemEsBot1/vodka-continued/issues/1254)
RTX4070 Laptop device removal likewise differs. No matched upstream cause or
verified fix identified from these reports.

## Bounded next evidence, no functional change

Optional `LARP_SUBRENDER_CRASH_CONTEXT=1` scopes a plain thread-local
`SubrenderContext` only around the existing original subrender call. It
reuses already-read phase ID and function-pointer candidate, sanitizes the
relative RVA by checked subtraction and u32 range, and records worker count,
light/P11 role, RT and dynamic/deferred policy flags. No extra title pointer
reads, raw task pointer, heap object, allocation, GPU operation, scheduler
selection, or priority change. Existing PSO context illustrates the same
thread-local restoration pattern; the new context is restored after return
or unwind, never carried to another thread. Ordinary crash formatter uses
`try_with` and a fixed 256-byte line marked "not fault attribution", leaves
emergency stack/heap branches minimal, and keeps the launcher card wait
receipt order. When the flag is off no per-call context is stored. A new
one-time startup log always records effective logical frame count, explicit
override presence, resolved count, async request, context flag. No raw
environment string or machine identifiers.

Exact published .2 source ZIP SHA
`8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2`
tree `64254516e68f8eda12054fb2be9fb9eebf2bf8f0` →
`a41e38e25e5c42aa232d6fab8790ee45538263f4`.
[Patch](context.patch) SHA-256 `d275fb48be27d912a537241791d4c5903504edffa3c6786cc36848c7a7006d7f`,
independently applied and reversed; whitespace clean. [Isolated Windows
CI 53227624324](https://github.com/cgz12345/vodka-legacy/actions/runs/53227624324)
runs exact TLS/unwind and synthetic no-heap report tests, original app worker
and LPT safety tests, and ordinary app check. The two #347 diagnostics also
apply cleanly in tentative order on official-based 23-leaf tree
`2dc84b91c6e58f88cc3da1b8c7a59ac75d06c056` -> thin audit
`2ac7a509a814ab55caafaab35252ffecb2dc6dc4` -> subrender context
`135400109e19bea78d32843ebce58a6160c29b0f`; not integrated until their
individual CI and previous package are verified.

No crash induced in actual game, no new release, no claim of root fix or
performance improvement. Future ordinary play logs can distinguish actual
running phase and resolved worker settings if the opt-in diagnostic is used.


### Independent qualification receipt

[Run 53227624324](https://github.com/cgz12345/vodka-legacy/actions/runs/53227624324) passed the three exact loader tests (including no-heap reporting) and three exact application scheduler tests plus app typecheck. Downloaded artifact 18436879663 all four CRCs verified; SHA-256 `2709ce3b2e7b4e3f8a34a28ef9f27bfd5fc3b21607129dde3c3a4beb544ad7cc`, source `4205df79e358aa36aab6666827cb34c0d3bd2fd0`, tree `a41e38e25e5c42aa232d6fab8790ee45538263f4`. This measures synthetic behavior; it has not identified the bad pointer or fixed the crash. Appended to the internal 25-leaf qualification only after the 23-leaf baseline passed.
