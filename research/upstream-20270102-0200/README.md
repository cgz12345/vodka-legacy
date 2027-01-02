# Continued upstream review — 2027-01-02 (02:00 UTC)

Stable [1.1.5](https://git.gtahub.st/ClemEsBot1/vodka-continued/releases/tag/vodka-continued-1.1.5)
and [1.1.6-beta.1 on releases](https://git.gtahub.st/ClemEsBot1/vodka-continued/releases)
unchanged; this project remains the released Continued 1.1.3 Legacy migration.
Reviewed the [recent public upstream PR list](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls?state=open)
from the upstream web UI; API access was unavailable in the prior check.

- [#1264](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1264/files): adapted missing shaders.rpf check to our shared actual runner and PC Setup; exact isolated CI pending. Linux presence-function test already passed, no entire Linux launcher claim.
- [#1263](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1263/files): adapted restart-only particle shadows and removed automatic Pro override, both catalogs, HLE and frontend safety fixtures. Isolated CI pending. Neither patch changes lighting shaders or asserts hardware repair.
- [#1262](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1262/files): exact 1366×768/1360×768 Auto panel handling is potentially useful. Defer until both shared launcher budget/actual runtime resolution and optional Native behavior agree. Our old 1.1.3 Native has a materially smaller resolution catalog (11 presets), whereas hosted Legacy offers 24 sizes; its supported non-title patched sizes are limited. New upstream separate Native runner does not exist on current baseline. Do not change Auto predictions without a corresponding supported actual path, or alter other aspect choices such as 1280×800. No cherry-pick/merge.
- [#1258](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1258): damaged-only save quarantine on save/delete is a worthwhile data-safety lead but substantial and dependent on upstream #351. Need full exact source review, independent partial-write/interruption/no-loss fixtures, and compatibility with existing verified backups/migration. No direct port or save modification yet.
- [#1260](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1260): better XeSS/XeFG Win32 loader errors and specific Code Integrity log diagnosis; review only error preservation against exact 1.1.3 code. Never suggest bypassing Code Integrity or weakening Windows protection. Native startup/event query is separate architecture.
- #1268 Native x86-64-v3 baseline is incompatible with old CPUs; #1266, #1257, #1252, #1251, #1250 and #1247–1249 Native-only work not direct Legacy imports. #1255 Frame Warp camera cut continuity has separately independently reviewed adaptation, not blindly duplicate it. #1261 vehicle radio wheel and #1265 onscreen input mode UI need independent applicability review. #1267/#1259 docs-only scope, avoid changing Legacy behavior.
- [CNF 2.0 mirror](https://git.gtahub.st/recklessfish/CNF-Larp/releases/tag/v2027.01.01.10.14) lists only a binary release, hardware mesh/RT requirements. No verified matching 2.0 source as yet. No execution, third-party binary import, or base switch.

Exact 27-leaf official-based source (not release) additional local replay:
28 camera receipt → `f66bb708d4a41ae69dad1df0b60d44662f9e1024`;
29 archive preflight → `6711b6a45a66f88ce697decb34a3f5582e574507`;
30 particle restart → `8fa0b005172447256209505d00dad77ba1ae4116`.
All strict local patch applications and staged whitespace check passed.
Only after the 27 package and two remaining individual isolated CIs pass
and artifacts verify, issue an exact ordered combined workflow. The
manual selected-shader packed-colour PSO experiment stays isolated; it
passed WARP but requires real shader evidence and is not included in these
30 leaves. No changes to public release, stable branch or user saves.

## Updated qualification

#1264 exact Windows and Linux standalone presence tests independently
passed; see individual report. #1263 initial catalog assertion incorrectly
used at_launch (output-size env, not persisted restart-only bool); corrected
fixture keeps exact `When::Start`, verifies no env and non-at-launch
in both catalogs. New isolated patch hash/tree are in its report.
Corrected prospective 30th combined tree
`7dafaab42f85857219a74a86f2d526352f815855`, independently replayed after
29th tree `6711b6a45a66f88ce697decb34a3f5582e574507`. Do not combine before
27 actual package and corrected particle CI verification.

Our exact current Legacy save current() returns InvalidData for damaged-only
versions AND record_metadata returns InvalidData for linked save records;
therefore generic InvalidData is not authorization to quarantine or replace
anything. Future #1258 adaptation must distinguish a positive damaged-only
classification from access errors, symlinks/reparse records, identity
mismatch and uncertain external changes. Keep all existing recovery and
migration protections; do not blindly rename/remove the player's save.
