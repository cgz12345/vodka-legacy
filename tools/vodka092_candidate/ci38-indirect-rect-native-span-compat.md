# CI38: preserve both rectangle-clamp modes during native extent validation

Review before publication found that the staged CI36 clamp-output mode check must also cover the real expand_rect_draw path (which calls the same clamp_into_at/record_clamp_at). The zero-GS DRAW expansion preserves the original stride and the DRAW_INDEXED expansion writes packed 16-byte DRAW records. Correct the bound calculation to permit precisely these two modes with their exact matching kind; no combination with each other, split, repeat, or diagnostic mode. Keep all physical input, count and output buffer checks.

Pure exact tests now include padded DRAW/INDEXED source strides, packed output, wrong kind and mixed flags. CI36 and CI37 were never pushed alone; this compatibility correction is required in the same next combined candidate, not an optional follow-up.
