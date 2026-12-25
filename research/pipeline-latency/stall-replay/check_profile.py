#!/usr/bin/env python3
"""Test exact isolated runtime parser and admission against a stub Pending.
The separately scheduled Windows integration compiles and tests the real type.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REL = Path("crates/larp-gpu/src/pipeline/make.rs")
SOURCE = "04162e6c8afb8d79889b47a00298b16fa30a530ca7647f5156a23c4f3b558cab"
PATCHED = "eb1daecddd364000e98ac80dd6bd5dc6ac447da72ec37070eaa8dc4b24c18dc8"


def block(src, marker):
    start = src.index(marker)
    begin = src.index("{", start)
    depth = 0
    for i, ch in enumerate(src[begin:], begin):
        depth += (ch == "{") - (ch == "}")
        if depth == 0:
            return src[start:i+1]
    raise ValueError(marker)


HARNESS = r'''
use std::collections::HashSet;
use std::sync::atomic::{AtomicU8,Ordering};
struct Pending { name: String, preload_tier: AtomicU8, compute:bool, cull:bool, lasting:bool, base:Option<()> }
impl Pending {
    fn key(&self)->&str {&self.name}
    fn preload_tier(&self)->u8 {self.preload_tier.load(Ordering::Relaxed)}
    fn computes(&self)->bool {self.compute}
    fn culls(&self)->bool {self.cull}
    fn lasting(&self)->bool {self.lasting}
}
fn main(){
    let profile=std::fs::read(std::env::args().nth(1).unwrap()).unwrap();
    let keys=parse_stall_replay_keys(&profile).unwrap();
    assert_eq!(keys.len(),64);
    let k=keys.iter().next().unwrap().clone();
    let key= k.as_str();
    assert_eq!(parse_stall_replay_keys(format!("{key}\r\n{key}\n").as_bytes()).unwrap().len(),1);
    assert!(parse_stall_replay_keys(b"").unwrap().is_empty());
    for invalid in [b"bad".as_slice(),b"0000000000000000000000000000000A",
        b"00000000000000000000000000000001\n\xff",b"\n"] {
        assert!(parse_stall_replay_keys(invalid).is_none());
    }
    assert!(parse_stall_replay_keys(&vec![b'0';STALL_REPLAY_BYTES+1]).is_none());
    let too_many=(0..STALL_REPLAY_LIMIT+1).map(|n|format!("{n:032x}\n")).collect::<String>();
    assert!(parse_stall_replay_keys(too_many.as_bytes()).is_none());
    let empty=HashSet::new();
    let mut checked=0;
    for tier in [TIER_NONE,TIER_DRAWN,TIER_NO_DEPTH_SHADOW,TIER_NO_DEPTH_OTHER,TIER_PREDICTED] {
        for flags in 0..64u8 {
            let lazy=flags&1!=0;let known=flags&2!=0;
            let compute=flags&4!=0;let cull=flags&8!=0;let lasting=flags&16!=0;let has_base=flags&32!=0;
            let p=Pending{name:k.clone(),preload_tier:AtomicU8::new(tier),compute,cull,lasting,base:has_base.then_some(())};
            let want=lazy && known && !compute && !cull && !lasting && !has_base
                && matches!(tier,TIER_NO_DEPTH_SHADOW|TIER_NO_DEPTH_OTHER);
            assert_eq!(mark_stall_prediction(&p,lazy,if known{&keys}else{&empty}),want);
            assert_eq!(p.preload_tier(),if want{TIER_PREDICTED}else{tier});
            assert!(!mark_stall_prediction(&p,lazy,if known{&keys}else{&empty}));
            checked+=1;
        }
    }
    // Competing title creation/list replay may mark one key only once.
    let p=std::sync::Arc::new(Pending{name:k,preload_tier:AtomicU8::new(TIER_NO_DEPTH_SHADOW),
        compute:false,cull:false,lasting:false,base:None});
    let wins=std::thread::scope(|s| {
        let threads=(0..32).map(|_|s.spawn(||mark_stall_prediction(&p,true,&keys))).collect::<Vec<_>>();
        threads.into_iter().map(|t|u32::from(t.join().unwrap())).sum::<u32>()
    });
    assert_eq!(wins,1);
    println!("Passed {checked} exact admission combinations and 32 competing mark attempts; strict profile bounds passed");
}
'''


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--rustc",default="rustc")
    args=p.parse_args()
    raw=(args.source/REL).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SOURCE
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        dest=td/REL
        dest.parent.mkdir(parents=True)
        dest.write_bytes(raw)
        subprocess.run(["git","apply","--check","--whitespace=error-all",str(HERE/"runtime-opt-in.patch")],cwd=td,check=True)
        subprocess.run(["git","apply",str(HERE/"runtime-opt-in.patch")],cwd=td,check=True)
        raw=dest.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==PATCHED
        s=raw.decode()
        constants=["TIER_NONE","TIER_DRAWN","TIER_NO_DEPTH_SHADOW","TIER_NO_DEPTH_OTHER","TIER_PREDICTED","STALL_REPLAY_LIMIT","STALL_REPLAY_BYTES"]
        code="\n".join(re.search(rf"(?m)^const {c}: .*?;",s)[0] for c in constants)
        for marker in ["fn parse_stall_replay_keys(", "fn mark_stall_prediction("]:
            code+="\n"+block(s,marker)
        (td/"fixture.rs").write_text(code+HARNESS)
        subprocess.run([args.rustc,"--edition=2024","-O",str(td/"fixture.rs"),"-o",str(td/"fixture")],check=True)
        subprocess.run([str(td/"fixture"),str(HERE/"stall-pipelines.txt")],check=True)


if __name__=="__main__":
    main()
