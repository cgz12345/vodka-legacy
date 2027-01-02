# CNF 2.0 base request (#394)

2027-01-02 15:30 UTC source-only review. [Issue #394](https://github.com/cgz12345/vodka-legacy/issues/394) reports a GTX 1060 6 GB / 582.78 / Legacy 0.10.2 and claims CNF 2.0 offers twice the FPS. There are no logs, matching scene/settings, exact CNF runtime variant, native/generated frame split or evidence that this was measured on the stated GPU.

## Source availability and compatibility

- [January 1 release metadata](https://git.gtahub.st/recklessfish/CNF-Larp/releases/tag/v2027.01.01.10.14) states the renderer needs a D3D12 device supporting SM 6.7, mesh shaders, DXR tier 1.1 and VRS tier 2. Pascal GTX 1060 and Volta V100 do not meet this combined contract. An adapter merely launching a modified variant does not prove the stock CNF supports it.
- Forgejo's tag API for [CNF-Larp](https://git.gtahub.st/recklessfish/CNF-Larp) returned **the same commit** `345fcde44a671b57ef3ff3a296e7d5cc6acb6d90` for both `v2026.12.05.11.18` and `v2027.01.01.10.14`. January release asset is `cnf-ee424ca0e9.7z`, not new source. In the separate [cnf-v2 mirror](https://git.gtahub.st/recklessfish/cnf-v2), the tagged commit `3a9fc43d4b0743ef762f440ff5852bc5d5777e80` contains only README.md (7293 bytes; release archive metadata 226021277 bytes). The mirror identifies itself as a mirror rather than the author. No new runtime source or license for that new code has been verified.
- Do not download or run the closed-source binary, infer a source tree from the old tag, or copy third-party SDKs/game files. No binary was fetched in this review.

The [maintenance reply](https://github.com/cgz12345/vodka-legacy/issues/394#issuecomment-8310228632) asks whether the existing measurement is from the stated GPU, an independently modified build, or newer hardware. No new test is required. Also relevant to the earlier CNF request in #391.

**Disposition:** maintain Continued 1.1.3 Legacy. Continue observing the upstream source availability; when a legitimate exact new source and license are available, assess source delta, platform/feature checks, shader compiler/pack, root and resource lifetime ABI, NoMesh compute/raster, NoRT fallback, and real native FPS/visual reliability. A source audit does not authorize changing the base or replacing the release. Do not promise a 2x gain.
