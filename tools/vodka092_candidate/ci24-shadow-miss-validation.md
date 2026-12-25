# Experimental empty-scene distant-shadow replacement

Issue #308's submitted launcher log (actual 0.9.1-dev GTX1070) records five unbuilt-console traversal drops. Four correspond to distant-shadow shaders: 17829ac71aab4e8d, a1b20bc47e3c9597, afeea48bbb9913ad, e8c962358d862e3f. Their replacement sources already exist; the separate RaytraceVBuffer 6d7fe7745ab9c6d8 remains outside this change. #313 cross-references #308, not a second GPU log. The allocation capacity warning by itself does not prove that any of the requested extra slots were written or sampled in these screenshots.

For the four programs only, the same HLSL body now supports a deterministic no-hit query; there are explicit portable/wide and Wave32/Wave64 pairs. No BVH traversal, fabricated hit, forced GPU capability or removed output pass. The actual PSV0 bindings of every added variant are b0 space0, s1 space0, t252/t253 space1. The selected no-ray replacement strips the unused old translator's title address-directory/fault and RTAS roots (and their synthetic constants, with indices retained for all other user data); otherwise a dropped walk can still be classified by the runtime as an unbuilt-console-memory traversal. The strip fails closed if the replacement actually declares any of those resources.

**Opt in only:** set LARP_NORT_DISTANT_SHADOW=1 on the 0.9.2 development candidate, with the existing no-RT miss mode active. Default behavior on NoDXR remains the original translation/drop path. The native RT path and external replacement packs are not gated by this switch. The runtime warm manifest identity uses the same bundled replacement policy as lookup.

Local evidence using official verified DXC/DXV 1.10.2611:
- All eight native portable/wide outputs byte-identical before versus after macro adaptation.
- All sixteen new no-ray DXIL modules compile and validate. Fixed Wave32/64 PSV contracts confirmed; no SFI0 ray flag, no RayQuery op, no traversal root bindings; output store calls remain (2 or 4 depending on program).
- Twelve compact-layout regenerated modules validate, and each normal/compact pair retains the exact PSV/SFI/signature contract.
- Normal and diagnostics Windows-target Rust library/test typechecks passed with local native C/SEH/link stubs only. Actual native Windows CI will run the specific packaged loader fixture.
- Exact PowerShell package dependency test passed portable and wide native-source staleness and Wave64 ordinary-source staleness. Full Windows packaging regression is CI work.

No real GPU or game assets were used. This is not proof of a black-ground fix, a shadow-quality improvement or a performance gain. Real same-save A/B is needed (separate launch, warmed cache, switch absent vs =1, same resolution/FG/quality), after a matching verified development package exists.


## CI23 repair before advancing this candidate

CI 51696010035 finished with one failing runtime test, vendor::tests::only_vendor_module_selects_host_policy. The actual native Legacy readback fixture and ambient classifier passed. The new ambient diagnostic called the translator's direct host_is_amd selector, forbidden by the central vendor-policy lint. Repair logs the selected vendor from the central HostPolicy (no rendering change), and removes the now-stale exact exception for the former AMD-only ambient diagnostic gate. The unchanged production-tree policy scanner, extracted verbatim into a standalone Rust test, reproduced the failure before repair and passed 2/2 after repair (both lint tests). No exception was broadened or test skipped.
