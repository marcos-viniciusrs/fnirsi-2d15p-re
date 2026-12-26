"""Testa as discrepâncias TD via LUT unitária no caminho. Não altera as ligações."""
from timing import *
def run():
    rows=[]
    for cp,report,r in scenes():
        pairs=[e for e in csv.DictReader((OUT/'reference_paths.csv').open()) if e['cram']==r['folder'] and e['status']=='different']
        if not pairs:continue
        mat=cram(cp)
        luts,a,_,attrs,_=decode(mat,'plb')
        arcs=corrected(mat,a+decode(mat,'pib')[1])[0]
        d,l,h,t,g=trace(arcs)
        for p in pairs:
            x,y,o=splitname(p['predicted']);j=int(o[-1]);s,i=divmod(j,2)
            loc=f'x{x}y{y}'
            ls=[v for v in luts if v['x']==x and v['y']==y and v['slice']==s and v['idx']==i]
            terms={k:nodename(h[x,y,k+str(j)][0])for k in 'ABCDE' if (x,y,k+str(j)) in h}
            flags=[k for k in attrs.get(loc,{})if k.endswith('_S'+str(s))]
            through=any(b['function']=='BUF' and terms.get(b['support'])==p['src'] for b in ls) and not any('RIPMODE' in k or 'LUT5' in k for k in flags)
            row=dict(file=p['cram'],line=p['line'],driver=p['src'],intermediate=p['predicted'],load=p['dst'],truth=' '.join(b['init']for b in ls),terms=json.dumps(terms),flags=' '.join(flags),via_buf=int(through))
            print(row);rows.append(row)
    if rows:writecsv(OUT/'timing_differences.csv',rows)
if __name__=='__main__':run()
