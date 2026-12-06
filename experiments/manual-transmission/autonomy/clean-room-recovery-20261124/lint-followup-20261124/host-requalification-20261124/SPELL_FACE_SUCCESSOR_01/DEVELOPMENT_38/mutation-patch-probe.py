import hashlib,json,subprocess,tempfile
from pathlib import Path
root=Path.cwd();rec=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114';mutants=json.loads((rec/'COMPILE_WITNESSES.json').read_text())['mutants'];assert len(mutants)==14;sha=lambda b:hashlib.sha256(b).hexdigest()
for m in mutants:
 normal=(root/m['path']).read_bytes();patch=(rec/m['patch']).read_bytes();assert sha(normal)==m['normal_sha256'],m['id']+' normal';assert sha(patch)==m['patch_sha256'],m['id']+' patch'
 with tempfile.TemporaryDirectory(prefix='manual-mutant-patch-control-') as d:
  d=Path(d);f=d/m['path'];f.parent.mkdir(parents=True);f.write_bytes(normal);p=d/'probe.patch';p.write_bytes(patch);subprocess.run(['git','apply','--check',str(p)],cwd=d,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);subprocess.run(['git','apply',str(p)],cwd=d,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);assert sha(f.read_bytes())==m['mutant_sha256'],m['id']+' mutant';assert (root/m['path']).read_bytes()==normal,m['id']+' original modified'
 print(m['id'],'PASS exact normal, patch and isolated mutant bytes')
print('AUDIT-ONLY isolated temp files; original source unchanged; no build or behavioral qualification')
