RWByteAddressBuffer Args : register(u7, space2);
RWByteAddressBuffer Other : register(u10, space2);
cbuffer Inputs : register(b0) { uint dynamicOffset; }
[numthreads(1,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
    Args.Store3(4, uint3(1,2,3));
    Other.Store(64, 9);
    Args.Store(dynamicOffset, id.x);
}
