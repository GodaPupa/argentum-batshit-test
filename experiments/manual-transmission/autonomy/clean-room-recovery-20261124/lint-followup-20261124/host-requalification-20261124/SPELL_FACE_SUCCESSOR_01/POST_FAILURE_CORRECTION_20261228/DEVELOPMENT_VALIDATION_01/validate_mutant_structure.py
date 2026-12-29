from pathlib import Path
import hashlib,json,subprocess,tempfile
root=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
record=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
w=json.loads((record/'COMPILE_WITNESSES.json').read_text())['mutants']
m=json.loads((record/'TEST_MATRIX.json').read_text())
assert len(w)==len(m['mutants'])==14
sha=lambda b:hashlib.sha256(b).hexdigest()
res=[]
for item,matrix in zip(w,m['mutants']):
 assert item['id']==matrix['id'] and item['witness']==matrix['witness'] and item['positive_control']==matrix['positive_control']
 assert item['normal_expected'] != item['mutant_expected'] and item['witness'] != item['positive_control']
 original=(root/item['path']).read_bytes();patch=(record/item['patch']).read_bytes()
 assert sha(original)==item['normal_sha256'] and sha(patch)==item['patch_sha256']
 with tempfile.TemporaryDirectory(prefix='manual-v3-mutant-structure-') as tmp:
  f=Path(tmp)/item['path'];f.parent.mkdir(parents=True);f.write_bytes(original)
  subprocess.run(['git','apply','--check','-'],cwd=tmp,input=patch,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  subprocess.run(['git','apply','-'],cwd=tmp,input=patch,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  assert sha(f.read_bytes())==item['mutant_sha256']
 res.append(dict(id=item['id'],normal_sha256=item['normal_sha256'],mutant_sha256=item['mutant_sha256'],patch_sha256=item['patch_sha256'],witness=item['witness'],positive_control=item['positive_control']))
print(json.dumps(dict(state='PASS',scope='structural-only',mutants=14,forms=15,behavioral_witness_tests_run=False,results=res),indent=2))
