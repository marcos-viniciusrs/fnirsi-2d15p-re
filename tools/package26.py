"""Join the logical MCU mux to the VET7/VET6 LQFP100 table, Synwit 1.35 §5.8."""
import csv, re, json, sqlite3, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'reconstruction/mcu'
text=subprocess.check_output(['pdftotext','-layout','-f','24','-l','34',str(root/'vendor/synwit/SWM341.pdf'),'-']).decode()
pins={}
for s in text.splitlines():
    fields=s.split()
    if len(fields)>=6 and fields[0].isdigit() and all(v.isdigit() or v=='/' for v in fields[1:5]):
        n=int(fields[0])
        pins[n]={60:'EFLASHVSS',61:'EFLASHVDD',96:'ADC1_REFP'}.get(n,fields[5])
assert set(pins)==set(range(1,101)),set(range(1,101))-pins.keys()
with (out/'swm341_pinmux.csv').open() as f:
    mux={x['pin']:x for x in csv.DictReader(f)}
ports={'P'+name:n for n,name in pins.items() if re.fullmatch('[ABCDMN][0-9]+',name)}
assert ports['PM2']==70 and ports['PC8']==100
rows=[]
for n,name in sorted(pins.items()):
    port='P'+name if 'P'+name in ports else ''
    info=mux.get(port,{})
    rows.append((n,name,port,info.get('func_name',''),info.get('gpio_dir','') if info.get('func_name')=='GPIO' else ''))
with (out/'u3_lqfp100.csv').open('w',newline='') as file:
    w=csv.writer(file)
    w.writerow(['pad','datasheet','port','mux','gpio_direction'])
    w.writerows(rows)
unbonded=[p for p in mux if p not in ports]
with (out/'u3_unbonded.csv').open('w',newline='') as file:
    w=csv.writer(file)
    w.writerow(['port','mux'])
    w.writerows((k,mux[k]['func_name']) for k in unbonded)
print('package',len(rows),'mux',len(mux),'bonded',len(mux)-len(unbonded),'excluded',len(unbonded),'SDR excluded',sum(mux[p]['func_name'].startswith('SDR_') for p in unbonded))
print('SDR on physical pads',[(n,name,fn) for n,name,p,fn,d in rows if fn.startswith('SDR_')])
with sqlite3.connect(root/'database/fnirsi_2d15p.sqlite') as db:
    q=db.execute
    q('CREATE TABLE IF NOT EXISTS u3_lqfp100(pad INTEGER PRIMARY KEY,datasheet TEXT,port TEXT,mux TEXT,gpio_direction TEXT)')
    q('DELETE FROM u3_lqfp100')
    db.executemany('INSERT INTO u3_lqfp100 VALUES (?,?,?,?,?)',rows)
    q("UPDATE mcu_pinmux SET board_signal=NULL WHERE pin NOT IN (SELECT port FROM u3_lqfp100)")
    q("UPDATE mcu_periph_config SET config_json=?,summary=? WHERE periph='MCU_ID'",(json.dumps(dict(pkg='LQFP100',family_candidates=['SWM341VET7','SWM34SVET6'],mux_entries=len(mux),mux_bonded=len(mux)-len(unbonded))), '25 pads per side. Part number unresolved.'))
    q("UPDATE mcu_periph_config SET summary='Logical SDRAMC configuration. U2 ownership unresolved.' WHERE periph='SDRAMC'")
    q("UPDATE mcu_periph_config SET summary=replace(summary,'62W','68W')")
    q("UPDATE evidence SET topic='U3 LQFP100',method='Photo count and VET7/6 table',source='frames 00569, 00899 and Synwit 1.35 section 5.8',location='reconstruction/mcu/u3_lqfp100.csv',summary='100 physical pads. Logical mux entries include non-bonded ports.' WHERE ev_id=21")
    q("UPDATE evidence SET confidence='aberta',summary='MCU memory references do not identify U2. SDRAM may be stacked.' WHERE ev_id=6")
    q("UPDATE buses SET direction='?',src='?',clock='?',confidence='aberta',evidence='Synwit 1.35',notes='U2 controller unresolved' WHERE bus_name='EXT_SDRAM_U2_MCU'")
    q("UPDATE unresolved_resources SET impact='Panel mapping and U3 part remain open' WHERE category='DISPLAY_RGB_ORDER'")
    if not q("SELECT 1 FROM unresolved_resources WHERE category='U2_OWNER'").fetchone():
        q("INSERT INTO unresolved_resources(category,item,count,reason,impact) VALUES('U2_OWNER','U2',1,'SDR port group not exposed on VET7/6','Control and data mapping unresolved')")
