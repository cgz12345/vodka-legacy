# CI49: validate deferred CPU readback spans

Validate the independently pitched CPU destination and actual native source readback spans before queuing the deferred CPU copy, including nonzero geometry, overflow, source buffer dimension/width and destination pointer arithmetic. Existing full-row callers retain their original alignment behavior. One resource description query occurs at registration, not when copying each row.

The exact production row-copy helper is tested with independent source and destination pitches and sentinel padding/trailing rows so only written bytes change. Invalid pitches and arithmetic overflow are also covered. The fixture passed; native CI and physical GPU confirmation remain separate.
