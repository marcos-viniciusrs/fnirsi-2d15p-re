import subprocess,tempfile
from pathlib import Path
d=Path(__file__).resolve().parents[1]/'pcb_analysis/registro29'
src=d/'comparar.html'
with tempfile.TemporaryDirectory() as tmp:
 def chrome(url,*args):
    return subprocess.run(['chromium','--headless','--disable-gpu','--user-data-dir='+tmp,'--window-size=1300,860',*args,url],capture_output=True,check=True).stdout
 for n,name in enumerate(['SWD_UART','JTAG'],1):
    chrome(src.as_uri()+'#'+str(n),'--screenshot='+str(d/(name+'.png')))
    assert (d/(name+'.png')).stat().st_size>320000
 t=Path(tmp)/'test.html'
 t.write_text(src.read_text().replace('</script>',"""
 for(let checkbox of document.querySelectorAll('input[type=checkbox]'))checkbox.checked=true;
 for(let p of D.pads){select(p.ref,p.terminal);if(chosen.rede!==p.rede)throw Error('pad')}
 mix(100);if($('back').getAttribute('opacity')!=='1')throw Error('mix');
 if($('layers').querySelectorAll('polyline').length!==32)throw Error('routes');
 document.title="PASS751";</script>"""))
 assert b'<title>PASS751</title>' in chrome(t.as_uri(),'--dump-dom')
 print('PASS 751 pads, layer selection, 32 fragments and two full screenshots.')
