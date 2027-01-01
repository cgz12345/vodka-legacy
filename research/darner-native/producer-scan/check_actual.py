import sys
from pathlib import Path
from scan import scan

body=Path(sys.argv[1]).read_text(encoding="utf-8-sig")
args=scan(body,7,2,4)
other=scan(body,10,2,64)
# Actual compiler may split the Store3; coverage is only a union of
# possible instructions, never a claim that the control path runs all.
seen=set().union(*(set(s["argument_overlap_dwords"]) for s in args["static_raw_store_sites"]))
assert seen=={4,8,12},args
assert args["known_other_register_sites"]>=1 and args["unresolved_raw_store_sites"]>=1,args
assert any(s["argument_overlap_dwords"]==[64] for s in other["static_raw_store_sites"]),other
assert not any(s["single_site_covers_12"] for s in other["static_raw_store_sites"]),other
print("actual SDK DXIL: u7 space2 covers candidate dwords 4,8,12; u10 space2 distinct; dynamic store remains unresolved")
