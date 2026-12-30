#include "avx2_emulation.h"
#include <immintrin.h>
#include <cstdio>
#include <cstdint>
struct R{uint32_t bits,flags;};
template<uint8_t op> R run(uint32_t dst,uint32_t v,uint32_t rm) {
  alignas(16) uint32_t buf[12]={dst,dst,dst,dst,v,v,v,v,rm,rm,rm,rm};
  auto old=_mm_getcsr(); _mm_setcsr(0x1f80);
  asm volatile("vmovups 0(%0),%%xmm0\n vmovups 16(%0),%%xmm1\n vmovups 32(%0),%%xmm2\n .byte 0xC4,0xE2,0x71,%c1,0xC2\n vmovups %%xmm0,0(%0)"::"r"(buf),"i"(op):"xmm0","xmm1","xmm2","memory");
  uint32_t f=_mm_getcsr()&63u; _mm_setcsr(old); return {buf[0],f};
}
unsigned total=0,diff=0;
template<uint8_t op> void go() {
  for(uint32_t d:{0x3f800000u,0u,1u,0x7f800000u,0x7fc00111u,0x7f800111u})
   for(uint32_t v:{0x3f800000u,0u,1u,0xff800000u,0xffc00222u,0xff800222u})
    for(uint32_t m:{0x3f800000u,0u,1u,0x7f800000u,0x7fc00333u,0x7f800333u}) {
       uint32_t a=(op&0xf0)==0x90?d:v,b=(op&0xf0)==0xa0?d:m,c=(op&0xf0)==0x90?v:((op&0xf0)==0xa0?m:d);
       uint32_t out=0,flags=0;
       if(!rt::avx2_emulation::fma_nan_lane(a,b,c,out,flags))continue;
       R r=run<op>(d,v,m); ++total; if(out!=r.bits||flags!=r.flags){if(diff++<20) printf("%02x %08x,%08x,%08x got%08x %02x native%08x %02x\n",op,d,v,m,out,flags,r.bits,r.flags);}
    }
}
int main(){go<0x98>();go<0xa8>();go<0xb8>();go<0x9a>();go<0xaa>();go<0xba>();go<0x9c>();go<0xac>();go<0xbc>();go<0x9e>();go<0xae>();go<0xbe>();printf("AMD local NaN lane comparisons=%u mismatches=%u\n",total,diff);return diff?1:0;}
