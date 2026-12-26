#!/usr/bin/env python3
"""Estima campos ED de PLL a partir de pares HDL públicos. Preserva 32 palavras e não assume a frequência de referência."""
from memory import *
from fractions import Fraction
CASES={
 ('reference/test_lcd',0):('Tang_FPGA_Examples/2.LCD/al_ip/ip_pll.v',0),
 ('reference/test_camera',0):('Tang_FPGA_Examples/1.CAM2LCD/project/al_ip/ip_pll.v',0),
 ('ref/da10210b32',0):('ref/Lichee-Tang/NES/src/nes.v',0),
 ('ref/6ac8df43d0',0):('ref/Lichee-Tang/VGA/src/vga.v',0),
 ('ref/1f953f9334',0):('ref/Lichee-Tang-Tutorial/tutorial-6/prj/al_ip/pllhdmi.v',0),
 ('ref/101d2ea8df',0):('ref/eg4s*/deliveries/032*/rtl/hdmi_pll.v',1),
 ('ref/101d2ea8df',1):('ref/eg4s*/deliveries/032*/rtl/hdmi_pll.v',0),
 ('ref/101d2ea8df',2):('ref/eg4s*/deliveries/032*/rtl/sdram_clk_gen_50m.v',0),
 ('ref/6520fe21b7',0):('ref/eg4s*/visual/m6*/project/src/vendor/udp_base/ip/pll_gen.v',0),
}
def labels(name,addr):
    pat,k=CASES[name,addr]
    path=next((BASE/'repositories').glob(pat))
    code=re.sub(r'//[^\n]*|/\*.*?\*/','',path.read_text(errors='replace'),flags=re.S)
    seg=re.split(r'EG_PHY_PLL\s*#\s*\(',code)[1+k]
    opts=dict(re.findall(r'\.(\w+)\s*\(\s*"?([\w-]+)"?\s*\)',re.split(r'\)\s*\)\s*\w+\s*\(',seg)[0]+')'))
    return str(path.relative_to(BASE)),k,opts
def enabled(w,c):
    i,v=[(22,4),(23,8),(20,32),(23,4),(22,8)][c]
    return int(bool(w[i]&v))
def interpret(name,a,d):
    assert len(d)==1152 and d[:36]*32==d
    w=[(int.from_bytes(d[:36])>>(9*i))&511 for i in range(31,-1,-1)]
    ref=w[1]+1;fb=w[2]+1
    tail=tuple(w[30:])
    fbmode={(66,48):'CLKC0_EXT',(83,50):'VCO_PHASE_0'}.get(tail,'?')
    factor=Fraction(fb*(w[4]+1 if fbmode=='CLKC0_EXT' else 1),ref) if fbmode!='?' else None
    base=dict(case=name,ed=f'0x{a:04X}',ref_div=ref,fb_div=fb,tail='%03X_%03X'%tail,path=fbmode,k_vco=str(factor) if factor else '')
    cfg=dict(base,words9=' '.join(map(str,w)),hex36=d[:36].hex())
    rows=[]
    for c in range(5):
        en=enabled(w,c)
        div=w[4+2*c]+1
        phase=w[3+2*c]
        ratio=factor/div if factor and en else None
        rows.append(dict(base,c=c,enable=en,div=div,coarse_raw=phase,ratio=str(ratio) if ratio else '',
                    scenario_25_mhz=float(ratio*25) if ratio else '',scenario_50_mhz=float(ratio*50)if ratio else ''))
    return cfg,rows
def run():
    allcfg=[];frows=[];test=[];td={r['folder']:r['td'] for r in references()}
    for name,cp,path in caselist():
        own=[]
        for o,a,d in parse(path.read_bytes())[2]:
            if a<256:continue
            cfg,rows=interpret(name,a,d)
            allcfg.append(cfg);frows+=rows;own+=rows
            if (name,a-256) in CASES:
                src,k,v=labels(name,a-256)
                for r in rows:
                    p='CLKC'+str(r['c'])
                    ref=v['REFCLK_DIV'];fb=v['FBCLK_DIV'];path_fb=v['FEEDBK_PATH']
                    en=int(v.get(p+'_ENABLE')=='ENABLE')
                    div=v.get(p+'_DIV','')
                    phase=v.get(p+'_CPHASE','')
                    test.append(dict(case=name,td=td[name],ed=hex(a),index=r['c'],source=src,instance=k,ref=ref,fb=fb,path=path_fb,enable=en,div=div,phase=phase,
                       ref_ok=int(int(ref)==r['ref_div']),fb_ok=int(int(fb)==r['fb_div']),path_ok=int(path_fb==r['path']),
                       enable_ok=int(en==r['enable']),div_ok=int(int(div)==r['div']) if en and div else '',phase_delta=int(phase)-r['coarse_raw'] if phase and en else ''))
        if name in ['v07','v06']:
            writecsv(OUT/name/'pll.csv',own)
            print(name,' '.join('%s.C%d ×%s'%(r['ed'],r['c'],r['ratio'])for r in own if r['enable']))
    writecsv(OUT/'pll_words.csv',allcfg)
    writecsv(OUT/'pll_all.csv',frows)
    writecsv(OUT/'pll_comparison.csv',test)
    print(len(CASES),'instâncias,',len(allcfg),'registros, assinaturas',Counter(r['tail']for r in allcfg))
    for k in ('ref_ok','fb_ok','path_ok','enable_ok','div_ok','phase_delta'):print(k,Counter(r[k]for r in test))
if __name__=='__main__':run()
