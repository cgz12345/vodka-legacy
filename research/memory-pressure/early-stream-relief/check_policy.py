#!/usr/bin/env python3
"""Compile actual source-extracted pressure policy in a standalone Rust test.

No graphics hardware or simulated allocation success is assumed.
The source anchors are deliberately strict: rerun with an audited update.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
REL = Path("crates/larp-gpu/src/cardmem.rs")
EXPECTED = {
    "old": "ace5c54421c26066ed8cd372e7306b1915e04e2a9cf0fd2313279566cfea5ea1",
    "current": "8ffd455d772eafa22384cce54c2315ab4d4dfcbabedd5eb4703bee7db0cea4f7",
    "proposed": "2432bb3d86cbc2380fd87a09cd8ed07affc280ee7ae2fe3849489ff9f7517348",
}


def anchored(path, key):
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED[key], f"{key} source differs"
    return raw.decode()


def block(src, marker):
    # Selected declarations contain no brace literals in comments or strings.
    start = src.index(marker)
    begin = src.index("{", start)
    depth = 0
    for i, ch in enumerate(src[begin:], begin):
        depth += (ch == "{") - (ch == "}")
        if depth == 0:
            return src[start:i + 1]
    raise ValueError(marker)


def const(src, name):
    return re.search(rf"(?m)^(?:pub\(crate\) )?const {name}: .*?;", src)[0]


def module(src, name):
    old = name == "old"
    proposed = name == "proposed"
    names = ["MARGIN_LEAST", "RESERVE_LEAST", "RESERVE_MOST", "MOST_PRESSURE",
             "CARD_OVER_MOST", "STREAM_MARGIN_DEFAULT", "RAISE_FRAMES",
             "LOWER_FRAMES", "BOUNCE_FRAMES", "MOST_BOUNCES"]
    if not old:
        names += ["CARD_OVER", "EMERGENCY", "SUSTAINED_FRAMES", "EMERGENCY_BOUNCE_FRAMES"]
    pieces = [f"mod {name} {{", "use super::Input;"]
    pieces += [const(src, n) for n in names]
    for derive, marker in [
        ("Debug, Clone, Copy", "pub(crate) struct Figures"),
        ("Debug, Clone, Copy, PartialEq, Eq", "pub(crate) struct Pressure"),
        ("Debug, Clone, Copy", "pub(crate) struct Sample"),
    ]:
        pieces.append(f"#[derive({derive})]\n" + block(src, marker))
    for marker in ["impl Figures", "impl Default for Pressure", "impl Pressure",
                   "fn stream_target(", "fn card_pressure_limit(", "fn stream_margin_pct_for("]:
        pieces.append(block(src, marker))
    if old:
        pieces.append('''pub fn run(inputs: &[Input]) -> Vec<u32> {
            let mut p = Pressure::default();
            inputs.iter().map(|i| {
                let card = (i.budget != 0).then_some(Figures {budget:i.budget, system:i.system, used:i.used});
                let pct = stream_margin_pct_for(i.pct, i.dedicated);
                let stalled = i.stalled && pct != 0 && i.nomesh;
                let card_floor = card.map(|f| card_pressure_limit(f, pct).max(if stalled {CARD_OVER_MOST} else {0}));
                p.step(Sample{refused:i.refused, pool_milli:i.pool_milli, card_floor});
                p.level
            }).collect()
        }''')
    else:
        pieces += [
            "#[derive(Debug, Clone, Copy, PartialEq, Eq)]\n" + block(src, "enum CardPressure"),
            block(src, "impl CardPressure"), block(src, "fn fg_headroom("), block(src, "fn target_for("),
            "thread_local! { static HEADROOM: std::cell::Cell<u64> = const { std::cell::Cell::new(0) }; }",
            "fn configured_fg_headroom() -> u64 { HEADROOM.get() }",
            block(src, "pub(crate) fn pressure_figures("),
            "use std::time::Instant;",
            "#[derive(Clone, Copy, Default)]\n" + block(src, "struct Look"),
            "impl Look {", block(src,"fn record_with_headroom("), block(src,"fn pressure(&self)"), "}",
            block(src, "pub(crate) fn adaptive_drop("),
        ]
        if proposed:
            pieces.append(block(src, "fn early_stream_pressure("))
        pressure = ("early_stream_pressure(look.pressure(), card, pct, i.nomesh, stalled, i.enabled)"
                    if proposed else "look.pressure()")
        pieces.append('''pub fn run(inputs: &[Input]) -> Vec<u32> {
            let mut p = Pressure::default();
            let mut look = Look::default();
            inputs.iter().enumerate().map(|(f,i)| {
                let card = (i.budget != 0).then_some(Figures {budget:i.budget, system:i.system, used:i.used});
                let pct = stream_margin_pct_for(i.pct, i.dedicated);
                let stalled = i.stalled && pct != 0 && i.nomesh;
                HEADROOM.set(fg_headroom(i.generated));
                look.record_with_headroom((f+1) as u64, card, configured_fg_headroom());
                let card = PRESSURE_EXPRESSION;
                p.step(Sample{refused:i.refused, ram_held:i.ram_held, pool_milli:i.pool_milli, card});
                p.level
            }).collect()
        }
        pub fn near_drop(level:u32)->u32 {adaptive_drop(level,3)}
        '''.replace("PRESSURE_EXPRESSION", pressure))
    pieces.append("}")
    return "\n".join(pieces)


HARNESS = r'''
#[derive(Clone, Copy)]
struct Input {
    budget:u64, system:u64, used:u64, dedicated:u64, generated:u32,
    refused:u64, ram_held:bool, pool_milli:u64, pct:Option<&'static str>,
    nomesh:bool, stalled:bool, enabled:bool,
}
const M:u64=1<<20;
const BASE:Input=Input{budget:7000*M,system:7000*M,used:6700*M,dedicated:8192*M,
    generated:0,refused:0,ram_held:false,pool_milli:750,pct:None,
    nomesh:true,stalled:false,enabled:true};
fn levels(xs:&[u32])->Vec<(usize,u32)> {
    xs.iter().enumerate().filter(|(i,l)| **l!=0 && (*i==0 || xs[*i-1]!=**l))
        .map(|(i,l)|(i+1,*l)).collect()
}
fn test_case(i:Input,n:usize)->(u32,u32,u32) {
    let rows=vec![i;n];
    (*old::run(&rows).last().unwrap(),*current::run(&rows).last().unwrap(),
     *proposed::run(&rows).last().unwrap())
}
fn main() {
    let rows=vec![BASE;400];
    let a=old::run(&rows);let b=current::run(&rows);let c=proposed::run(&rows);
    assert_eq!(levels(&a),vec![(8,1),(16,2),(24,3)]);
    assert!(levels(&b).is_empty());
    assert_eq!(levels(&c),vec![(8,1),(16,2)]);
    assert_eq!(proposed::near_drop(c[399]),0);
    println!("7000 MiB budget, 6700 MiB used, FG off: 0811 {:?}; 092 {:?}; prototype {:?}",levels(&a),levels(&b),levels(&c));
    assert_eq!(test_case(Input{used:6400*M,..BASE},400),(0,0,0));
    assert_eq!(test_case(Input{used:6700*M,pct:Some("0"),..BASE},400),(0,0,0));
    assert_eq!(test_case(Input{used:6700*M,nomesh:false,..BASE},400),(3,0,0));
    assert_eq!(test_case(Input{enabled:false,..BASE},400),(3,0,0));
    assert_eq!(test_case(Input{budget:0,..BASE},400),(0,0,0));
    assert_eq!(test_case(Input{used:6900*M,..BASE},400),(3,3,3));
    assert_eq!(test_case(Input{used:7000*M+1,..BASE},32),(4,4,4));
    assert_eq!(test_case(Input{refused:1,..BASE},32),(4,4,4));
    // True pressure remains upstream: exactly-full budget raises gradually,
    // while the old pre-margin floor asked for 4 immediately.
    assert_eq!(test_case(Input{used:7000*M,..BASE},32),(4,2,2));
    assert_eq!(test_case(Input{used:6300*M,generated:1,..BASE},400),(0,0,0));
    assert_eq!(test_case(Input{used:6500*M,generated:1,..BASE},400),(0,2,2));
    assert_eq!(test_case(Input{used:6400*M,stalled:true,..BASE},400),(2,0,2));
    // Keep upstream emergency recovery and the closest texture band intact.
    let mut trace=vec![Input{used:7000*M+1,..BASE};32];
    trace.extend(vec![BASE;400]);
    let c=proposed::run(&trace);
    assert_eq!(c[31],4);assert_eq!(*c.last().unwrap(),2);
    trace.extend(vec![Input{used:6400*M,..BASE};400]);
    assert_eq!(*proposed::run(&trace).last().unwrap(),0);
    // A short pressure spike must not reach even the first new level.
    let mut brief=vec![BASE;7];brief.extend(vec![Input{used:6400*M,..BASE};400]);
    assert!(levels(&proposed::run(&brief)).is_empty());
    // Randomized exact baseline equivalence when opt-in is disabled,
    // native Mesh, or zero configured margin.
    let mut rng=20261225u64;
    for gate in 0..3 {
        let mut r=Vec::with_capacity(100_000);
        for _ in 0..100_000 {
            rng=rng.wrapping_mul(6364136223846793005).wrapping_add(1);
            let mut i=Input{used:(6000+(rng>>32)%1500)*M,
                generated:((rng>>12)&1) as u32, refused:u64::from(rng&7==0),
                ram_held:rng&31==0,pool_milli:((rng>>20)%1000),
                budget:if rng&127==0 {0}else{7000*M},stalled:rng&31==0,..BASE};
            if gate==0 {i.enabled=false;} else if gate==1 {i.nomesh=false;} else {i.pct=Some("0");}
            r.push(i);
        }
        assert_eq!(current::run(&r),proposed::run(&r));
    }
    println!("Passed 300000 exact disabled/native/zero-margin frames and 14 fixed pressure, recovery and brief-excursion cases");
}
'''


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--old",type=Path,required=True)
    parser.add_argument("--current",type=Path,required=True)
    parser.add_argument("--rustc",default="rustc")
    args=parser.parse_args()
    old=anchored(args.old/REL,"old")
    current=anchored(args.current/REL,"current")
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        dest=td/REL
        dest.parent.mkdir(parents=True)
        dest.write_text(current)
        subprocess.run(["git","apply","--check",str(HERE/"runtime-opt-in.patch")],cwd=td,check=True)
        subprocess.run(["git","apply",str(HERE/"runtime-opt-in.patch")],cwd=td,check=True)
        proposed=anchored(dest,"proposed")
        harness=td/"policy.rs"
        harness.write_text("#![allow(dead_code, unused_variables)]\n"+module(old,"old")+module(current,"current")+module(proposed,"proposed")+HARNESS)
        exe=td/"policy"
        subprocess.run([args.rustc,"--edition=2024","-O","-o",str(exe),str(harness)],check=True)
        subprocess.run([str(exe)],check=True)


if __name__=="__main__":
    main()
