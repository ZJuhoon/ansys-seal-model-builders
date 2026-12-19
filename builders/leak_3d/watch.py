import time,subprocess,sys
from pathlib import Path
pending=['h40','h80']
while pending:
 for c in pending[:]:
  f=Path(c,'solve.out')
  s=f.read_text(errors='ignore')
  if 'RUN COMPLETED' in s or 'NUMBER OF ERROR  ' in s and not Path(c,'seal.lock').exists():
   pending.remove(c)
   if 'FINAL_TIME=3' in s.replace(' ',''):
    for args in [['post.py',c,'plot'],['audit.py',c],['results.py']]:
     subprocess.run([sys.executable,*args],check=True)
   else:print(c,'failed')
 if pending: time.sleep(10)
