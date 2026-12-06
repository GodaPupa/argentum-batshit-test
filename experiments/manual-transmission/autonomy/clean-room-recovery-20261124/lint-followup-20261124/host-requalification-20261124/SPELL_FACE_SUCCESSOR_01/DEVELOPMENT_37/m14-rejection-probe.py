import base64,copy,hashlib,importlib.util,io,json,tempfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
root=Path.cwd();ns=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/ARTIFACT_RECOVERY_01';index=json.loads((ns/'ARCHIVE_PARTS.json').read_text());data=b''.join(base64.b64decode((ns/p['file']).read_bytes()) for p in index['parts']);assert len(data)==index['bytes'] and hashlib.sha256(data).hexdigest()==index['sha256'];record=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114';spec=importlib.util.spec_from_file_location('successor_auditor',record/'audit_reports.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);m=json.loads((record/'COMPILE_WITNESSES.json').read_text())['mutants'][-1];assert m['id']=='M14-copy-choice';expected={m['witness']:1,m['positive_control']:1}
with zipfile.ZipFile(io.BytesIO(data)) as z:
 name=next(n for n in z.namelist() if '/M14-copy-choice/' in n and n.endswith('.xml'));xml=z.read(name);commands=z.read('qualification/COMMANDS.json');rel=PurePosixPath(name).relative_to('qualification/M14-copy-choice')
def check(label,action=None):
 with tempfile.TemporaryDirectory(prefix='manual-m14-synthetic-') as d:
  d=Path(d);folder=d/'M14-copy-choice';path=folder.joinpath(*rel.parts);path.parent.mkdir(parents=True);obj=ET.fromstring(xml);cmd=json.loads(commands)
  if action:action(obj,cmd)
  path.write_bytes(ET.tostring(obj));(d/'COMMANDS.json').write_text(json.dumps(cmd))
  try:
   audit.check_rows(folder,expected,negative=m);accepted=True;reason='PASS'
  except Exception as e:accepted=False;reason=str(e)
  assert accepted==(action is None),(label,reason);print(label,'PASS' if accepted else 'REJECT',reason)
def witness(r):return next(t for t in r.findall('testcase') if t.find('failure') is not None)
def failure(r):return witness(r).find('failure')
def replace_failure(r,old,new):
 f=failure(r);f.set('message',f.get('message').replace(old,new));f.text=(f.text or '').replace(old,new)
def testrow(r,name):return next(t for t in r.findall('testcase') if t.get('name')==name)
def extra_failure(r):
 t=testrow(r,m['positive_control'].split('\t')[-1]);ET.SubElement(t,'failure',{'type':'org.opentest4j.AssertionFailedError'});r.set('failures','2')
def added_error(r):
 t=testrow(r,m['positive_control'].split('\t')[-1]);ET.SubElement(t,'error',{'type':'SyntheticError'});r.set('errors','1')
def skip_control(r):
 ET.SubElement(testrow(r,m['positive_control'].split('\t')[-1]),'skipped');r.set('skipped','19')
def removed_row(r):r.remove(r.findall('testcase')[-1]);r.set('tests','19');r.set('skipped','17')
def selector(r,c):next(x for x in c if x['name']==m['id'])['argv'][-1]='-Psynthetic'
check('preserved original')
check('wrong witness identity',lambda r,c:witness(r).set('name','synthetic wrong witness'))
check('wrong control identity',lambda r,c:testrow(r,m['positive_control'].split('\t')[-1]).set('name','synthetic wrong control'))
check('wrong exception type',lambda r,c:failure(r).set('type','java.lang.AssertionError'))
check('wrong assertion line',lambda r,c:replace_failure(r,'SurgeCostCompositionTest.kt:137','SurgeCostCompositionTest.kt:138'))
check('wrong expected',lambda r,c:replace_failure(r,'Expected SELF_ALTERNATIVE','Expected NORMAL'))
check('wrong actual',lambda r,c:replace_failure(r,'actual was null','actual was true'))
check('reversed values',lambda r,c:replace_failure(r,'Expected SELF_ALTERNATIVE but actual was null','Expected null but actual was SELF_ALTERNATIVE'))
check('missing expected label',lambda r,c:replace_failure(r,'Expected SELF_ALTERNATIVE','SELF_ALTERNATIVE'))
check('ambiguous second values',lambda r,c:replace_failure(r,'Expected SELF_ALTERNATIVE but actual was null','Expected SELF_ALTERNATIVE but actual was null; expected NORMAL but actual was true'))
check('misleading embedded values',lambda r,c:replace_failure(r,'Expected SELF_ALTERNATIVE but actual was null','prefixExpected SELF_ALTERNATIVE but actual was nullSuffix'))
check('extra failure',lambda r,c:extra_failure(r))
check('extra error',lambda r,c:added_error(r))
check('skipped control',lambda r,c:skip_control(r))
check('missing row',lambda r,c:removed_row(r))
check('wrong selector command',lambda r,c:selector(r,c))
print('AUDIT-ONLY synthetic copies; original ZIP and XML unchanged; no test or qualification run')
