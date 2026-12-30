#include "avx2_emulation.h"
#include <immintrin.h>
#include <cstdio>
#include <cstdint>
uint64_t mismatches=0,total=0;
template<unsigned imm> void f(uint32_t bits,unsigned mode) {
 alignas(16) uint32_t b[8]={0,0,0,0,bits,bits,bits,bits};
 unsigned old=_mm_getcsr();_mm_setcsr(mode);
 asm volatile("vmovups 16(%0),%%xmm1\n .byte 0xC4,0xE3,0x79,0x1D,0xC8,%c1\n vmovups %%xmm0,0(%0)"::"r"(b),"i"(imm):"xmm0","xmm1","memory");
 unsigned fl=_mm_getcsr()&63;_mm_setcsr(old);
 auto got=rt::avx2_emulation::f32_to_f16_status(bits,(imm&4)?(mode>>13)&3:imm&3,mode);
 ++total;
 if((b[0]&0xffff)!=got.bits||fl!=got.flags) {
   if(mismatches++<30) printf("DIFF %08x imm%u mx%04x ->%04x flags%02x vs%04x flag%02x\n",bits,imm,mode,b[0]&0xffff,fl,got.bits,got.flags);
 }
}
int main(){
 for(unsigned mode:{0x1f80u,0x1fc0u,0x9f80u,0x9fc0u}){
   for(unsigned x=0x387fbfffu;x<=0x38800001u;x++){
    for(unsigned sign:{0u,0x80000000u}) {unsigned v=x|sign;f<0>(v,mode);f<1>(v,mode);f<2>(v,mode);f<3>(v,mode);}
   }
   uint32_t x=12345;for(unsigned i=0;i<100000;i++){x^=x<<13;x^=x>>17;x^=x<<5;f<0>(x,mode);f<1>(x,mode);f<2>(x,mode);f<3>(x,mode);}
 }
 printf("AMD local native half comparisons=%llu mismatches=%llu\n",(unsigned long long)total,(unsigned long long)mismatches);
 return mismatches?1:0;
}
