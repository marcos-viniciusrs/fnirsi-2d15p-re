"""Acrescenta rodada ao histórico e salva o estado para retomada."""
from datetime import datetime,timezone
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
state=root/'STATE.md'
tag,title,findings,files,limits,follow=sys.argv[1:]
now=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
chk=root/f'checkpoints/{tag}.md'
if chk.exists():raise SystemExit('checkpoint já salvo')
entry=f"## {tag} · {title} · {now}\n\n{findings}\n\n- Arquivos — {files}\n- Limites — {limits}\n- Próxima ação — {follow}\n"
old=state.read_text()
if old.startswith('# Estado inicial'):old='# FNIRSI 2D15P · histórico de execução offline\n\nEstado de origem em `checkpoints/00-STATE-inicial.md`. Última rodada no topo. Ver `reports/evidencias.md` para as medidas prévias.\n\n'
idx=old.find('## ')
if idx==-1:idx=len(old)
tmp=state.with_suffix('.tmp')
tmp.write_text(old[:idx]+entry+'\n'+old[idx:])
tmp.replace(state)
chk.write_text(entry)
print('Salvo',tag)
