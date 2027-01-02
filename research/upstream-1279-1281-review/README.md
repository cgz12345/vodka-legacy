# Upstream review: #1279–1281 (2027-01-02)

Public upstream release listing still shows stable 1.1.5 and 1.1.6-beta.2; the Legacy target remains Continued 1.1.3. Reviewed the actual public PR diffs, not titles alone.

| PR | Diff SHA-256 | Legacy disposition |
| --- | --- | --- |
| [1279](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1279/files) | `27cf85c69996918577ae67a7078b8752c956c29dfb6a341de60ee7d6a931fef6` | Moves development benchmarking guidance between documentation files; no runtime change. No imported instructions. |
| [1280](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1280/files) | `8165efd0513d064a8c41de0da7f53a1933af740c994c68b15ef6439855555107` | Native-only opt-in 4K interface-plane support. Stock Legacy 0.10.2 already has this behavior; no duplicate patch needed. |
| [1281](https://git.gtahub.st/ClemEsBot1/vodka-continued/pulls/1281/files) | `5a5955bb63414b0896455fe5cef03f848cd166fe99cf495b8b475f49ab2a` | Research crate for disassembling the title's RDNA2 compute machine code, independently re-encoding instructions and expressing modules for a modified Mesa ACO driver. No runtime caller or actual GPU run in this PR. Not a replacement for Legacy DXIL translation, not support for Vega 20/RDNA1/Pascal/Volta, not a NoMesh or lighting correction. Keep as a research lead only. |

Exact official 0.10.2 source archive SHA-256 `8b237914d25aefcf44ef7c0eafc6e24d3936a750149442df442d6872a6827ea2` independently downloaded and inspected. Legacy `crates/larp-game/src/settings.rs::plane_at_4k` already samples the explicit switch; `apps/larp/src/hooks.rs::backbuffer_budget_for` reserves 64 MiB at 4K without the plane and 128 MiB with it; `crates/larp-hle/src/settings.rs::ui_plane_for` honors approved custom UI extent and the same opt-in. Existing source tests include both memory budgets and interface selection. Do not port the Native budget algorithm across Legacy. 

#1281 adds an isolated workspace crate with an independent encoder, effects check, a count-only corpus example, and the PVCC v2 target module for CARD 0x0a03; its own source explicitly excludes drawing, rays, dynamically indexed registers and other cards. It cannot establish a performance gain or runtime compatibility. No actual game material processed; no external driver installed or executed. No runtime, CI, package, default, translator identity or release changes in this review.
