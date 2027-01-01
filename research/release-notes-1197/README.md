# Update notes formatting (upstream #1197)

Independent, narrower adaptation of [upstream #1197](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1197) Konungsbok, head `004dda0b6d9897b271cac17c5283dbc24d1adc22`. Exact Legacy release 0.10.2 displays escaped raw Markdown in the forward update dialog, so headings, bullets, tables and code show punctuation rather than structure. The update review now formats a small subset and uses width 580px bounded by 90vw; rollback dialog and installer are unchanged.

Security boundary: every text segment is escaped with the existing `esc`; links/images become copyable plain text, not live links, image requests, data attributes or navigation. No Tauri command, new dependency, remote markup, click handlers or URL-opening capability. Non-recursive inline parser, 65,536-character input cap with visible ellipsis, per-line inline cap 8,192. Unsupported markup remains text; malformed or unfinished code blocks remain escaped. This deliberately does not port the upstream optional external-link feature.

Local exact cumulative tree: all 49 predecessor SHA/tree checks passed. Three new tests and ten existing updater fixture tests passed; all 570 frontend tests and TypeScript check passed. Negative control restoring old escaped plain note display makes the actual integration assertion fail. The five current upstream published note bodies (1.1.4 beta2, beta3, stable, 1.1.5 and 1.1.6 beta1) parsed without navigation tags. Actual native window/UI smoke and Windows CI pending. No runtime or GPU shader changes. Source patch was independently retrieved after upload, SHA-256 `a2004cdf3b0f3fa4a3a0d758312c3714e5ef2a1f8933adc3022243a8ba80af6d`; leaf49 `6f1a01eda5fd7a8aaad41161fab53f3c8e7ce066` → leaf50 `6130ebcbc56d4ef6e6bbb2c5524641f4dee540a2`. Reverse/reapply exact; whitespace clean; also applies to stock 0.10.2 source. Staged, not a public release.

Exact tests:
- release notes format headings, lists, code and tables without navigation
- release notes preserve untrusted markup as escaped text and bound input
- only the forward update review renders release notes with the formatter

Upstream PR #1197 motivates the formatting change; this implementation does not copy its recursive renderer or browser-opening feature. No upstream code execution.
