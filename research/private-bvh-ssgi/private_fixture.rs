// Build a synthetic exact snapshot through the actual production CPU builder.
#[path="crates/larp-gpu/src/bvh/native_blas.rs"] mod native_blas;
#[path="crates/larp-gpu/src/bvh/private_blas.rs"] mod private_blas;
fn main(){
    use private_blas::Geometry;
    let tris=[
        [[0.,0.,1.],[1.,0.,1.],[0.,1.,1.]],
        [[0.,0.,3.],[1.,0.,3.],[0.,1.,3.]],
        [[2.,0.,3.],[3.,0.,3.],[2.,1.,3.]],
        [[-2.,0.,2.],[-1.,0.,2.],[-2.,1.,2.]],
        [[-2.,0.,4.],[-1.,0.,4.],[-2.,1.,4.]],
    ];
    let vertices:Vec<u8>=tris.into_iter().flatten().flatten().flat_map(f32::to_le_bytes).collect();
    let indices:Vec<u8>=(0..15u16).flat_map(u16::to_le_bytes).collect();
    let mut decoded=Vec::new();
    Geometry{vertices:&vertices,indices:&indices,vertex_format:6,index_format:57,stride:12,vertex_count:15,corner_count:15,swap:false,transform:None}.append(&mut decoded).unwrap();
    let (bytes,info)=private_blas::build(decoded).unwrap();
    assert_eq!(native_blas::validate_blas(&bytes,info.root,info.triangles),Some(info));
    let mut out=Vec::new();
    out.extend_from_slice(&info.root.to_le_bytes());
    out.extend_from_slice(&info.triangles.to_le_bytes());
    for f in info.bounds.lo.into_iter().chain(info.bounds.hi){out.extend_from_slice(&f.to_le_bytes());}
    out.extend_from_slice(&bytes);
    std::fs::write(std::env::args_os().nth(1).expect("fixture output path"),out).unwrap();
}
