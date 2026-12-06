import base64,hashlib,importlib.util,io,json,tempfile,zipfile
from pathlib import Path,PurePosixPath
root=Path.cwd();ns=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/ARTIFACT_RECOVERY_01';index=json.loads((ns/'ARCHIVE_PARTS.json').read_text());data=b''.join(base64.b64decode((ns/p['file']).read_bytes()) for p in index['parts']);assert len(data)==index['bytes'] and hashlib.sha256(data).hexdigest()==index['sha256'];record=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114';spec=importlib.util.spec_from_file_location('successor_auditor',record/'audit_reports.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);mutants=json.loads((record/'COMPILE_WITNESSES.json').read_text())['mutants'];assert len(mutants)==14
with tempfile.TemporaryDirectory(prefix='manual-historical-audit-control-') as t:
 t=Path(t)
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  for info in z.infolist():
   name=info.filename;path=PurePosixPath(name)
   assert not path.is_absolute() and '..' not in path.parts
   if not info.is_dir() and (name=='qualification/COMMANDS.json' or any(name.startswith('qualification/'+m['id']+'/') for m in mutants)):
    dest=t.joinpath(*path.parts[1:]);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(info))
 for m in mutants:
  expected={m['witness']:1,m['positive_control']:1};result=audit.check_rows(t/m['id'],expected,negative=m)
  assert result['failures']==1
  print(m['id'],'PASS',json.dumps(result,sort_keys=True))
print('AUDIT-ONLY: original prior reports, no mutation, build, qualification or CI invocation')
