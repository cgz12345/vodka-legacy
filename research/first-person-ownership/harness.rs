// FrameWarp notification is irrelevant to ownership; this exercises the
// exact firstperson module, not a duplicate implementation.
extern crate self as larp_gpu;
pub mod framewarp { pub fn set_first_person(_: bool) {} }
#[path = "firstperson.rs"]
mod firstperson;
