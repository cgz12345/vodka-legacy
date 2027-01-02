from pathlib import Path
import sys
root=Path(sys.argv[1])
names=[root/'shaders/replace/191ecaed66eea3b1.compute.hlsl',root/'shaders/nomesh-variants/heap-2097152/191ecaed66eea3b1.compute.hlsl']
def extract(p):
    text=p.read_text(encoding='utf-8')
    start='void mark_contact_shadow_slot(uint slot, bool ask)'
    assert text.count(start)==1
    a=text.index(start)
    end=text.index('\n}',a)+2
    assert text.count('mark_contact_shadow_slot(wave_slot, 0.0f > probe_d);')==1
    assert text.count('groupshared uint wave_flags[8];')==1
    return text[a:end]
helper=extract(names[0])
assert helper==extract(names[1]),'compact and ordinary helper differ'
Path(sys.argv[2]).write_text('groupshared uint wave_flags[8];\n'+helper+'''
groupshared uint old_flags[8];
RWStructuredBuffer<uint4> result : register(u0);
[numthreads(256,1,1)]
void main(uint3 group:SV_GroupID, uint lane:SV_GroupIndex)
{
    uint c=group.x;
    uint slot=(lane>>6)+(((lane+c)&1)*4);
    bool enabled=c==0 || c==1 || (lane+c)%5!=0;
    bool ask=c==1 || (c>=2 && (lane*17+c*13)% (c+3)==0);
    if (lane<8) { old_flags[lane]=0; wave_flags[lane]=0; }
    GroupMemoryBarrierWithGroupSync();
    if (enabled) {
        if (ask) InterlockedOr(old_flags[slot],1);
        mark_contact_shadow_slot(slot,ask);
    }
    GroupMemoryBarrierWithGroupSync();
    result[c*256+lane]=uint4(old_flags[slot],wave_flags[slot],slot,WaveGetLaneCount());
}
''',encoding='utf-8')
