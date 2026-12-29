"""Exercise inventory adapter against a scratch copy of the preserved failed XML."""
from pathlib import Path
from collections import Counter
import ast,base64,gzip,hashlib,importlib.util,json,sys,tempfile,zipfile,xml.etree.ElementTree as ET
root=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
ns=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01'
record=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
control=ns/'POST_FAILURE_CORRECTION_20261228/CONTROL_V3_DRAFT'
sys.path.insert(0,str(control));import audit_v3 as adapter
spec=importlib.util.spec_from_file_location('frozen_actual_auditor',record/'audit_reports.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
inventory=json.loads((control/'INVENTORY_V3.json').read_text())
parts=sorted((ns/'JAVA_PIN_QUALIFICATION_01/RECEIVED_CI_01').glob('original.part*.b64'))
assert parts
archive=b''.join(base64.b64decode(p.read_bytes(),validate=False) for p in parts)
assert len(archive)==9980277 and hashlib.sha256(archive).hexdigest()=='599dc7332112a3295e9b183a485e2d712b77e84004c03a84829177fbcb112611'
baseline=json.loads(gzip.decompress(base64.b64decode((record/'ACCEPTED_INVENTORY.json.gz.b64').read_bytes())))
matrix=json.loads((record/'TEST_MATRIX.json').read_text())
r2=json.loads((record.parent/'reckless-own-prior-spell-diagnostic-proposal-20261106/PROTOCOL.json').read_text())
assigns={}
for node in ast.walk(ast.parse((record/'audit_reports.py').read_text())):
 if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('lint_names','spell_face_names'):
  assigns[node.targets[0].id]=ast.literal_eval(node.value)
ordinary=Counter(baseline['ordinary']['identities'])
ordinary.update({r['identity']:1 for r in matrix['rows'] if r['family']!='client'})
ordinary.update({'rules-engine\tcom.wingedsheep.engine.scenarios.SelfAlternativePriorSpellEligibilityDiagnosticTest\t'+n:1 for n in r2['cases']})
ordinary.update({'mtg-sdk\tcom.wingedsheep.sdk.serialization.SelfAlternativeChoiceLintTest\t'+n:1 for n in assigns['lint_names']})
ordinary.update({'mtg-sets/2023/tests\tcom.wingedsheep.engine.scenarios.AdventureSpellFaceCostRegressionTest\t'+n:1 for n in assigns['spell_face_names']})
skips=Counter(baseline['ordinary']['skips'])
assert sum(ordinary.values())==19446 and sum(skips.values())==43
assert adapter.counter_sha256(ordinary)==inventory['prior_ordinary_multiset_sha256']
assert adapter.counter_sha256(skips)==inventory['historical_skip_multiset_sha256']
with tempfile.TemporaryDirectory(prefix='manual-v3-inventory-synthetic-') as tmp:
 tmp=Path(tmp);e=tmp/'qualification';directory=e/'ordinary'
 with zipfile.ZipFile(__import__('io').BytesIO(archive)) as z:
  for name in z.namelist():
   if not name.startswith('qualification/ordinary/') or name.endswith('/'):continue
   rel=Path(name)
   assert not rel.is_absolute() and '..' not in rel.parts
   target=tmp/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
 try:mod.check_rows(directory,ordinary,skips)
 except ValueError as exc:assert 'unexpected failures' in str(exc)
 else:raise AssertionError('preserved failure was not observed')
 rows=mod.xml_rows(directory);failing=[x for x in rows if x['failure'] is not None]
 assert len(rows)==19446 and len(failing)==1 and 'InsideInformationScenarioTest' in failing[0]['identity']
 path=directory/failing[0]['xml'];tree=ET.parse(path);suite=tree.getroot()
 found=[c for c in suite.iter('testcase') if c.find('failure') is not None];assert len(found)==1
 found[0].remove(found[0].find('failure'))
 suite.set('failures',str(int(suite.get('failures'))-1))
 _,klass,name=adapter.NEW_IDENTITY.split('\t')
 ET.SubElement(suite,'testcase',classname=klass,name=name,time='0')
 suite.set('tests',str(int(suite.get('tests'))+1));tree.write(path,encoding='utf-8',xml_declaration=True)
 class FakeHistorical:
  check_rows=staticmethod(mod.check_rows)
  def audit_all(self,evidence):return {'ordinary':self.check_rows(Path(evidence)/'ordinary',ordinary,skips)}
 fake=FakeHistorical();result=adapter.audit_with_base(fake,e,inventory)
 assert result['ordinary']==dict(rows=19447,skips=43,failures=0)
 ET.SubElement(suite,'testcase',classname=klass,name=name,time='0');suite.set('tests',str(int(suite.get('tests'))+1));tree.write(path,encoding='utf-8',xml_declaration=True)
 try:adapter.audit_with_base(fake,e,inventory)
 except ValueError as exc:assert 'identity/multiplicity mismatch' in str(exc)
 else:raise AssertionError('duplicate added identity accepted')
print(json.dumps(dict(state='PASS',synthetic_only=True,old_original_archive_sha256=hashlib.sha256(archive).hexdigest(),
 old_original_failure_observed=True,edited_only_scratch_copy=True,old_ordinary=19446,new_ordinary=19447,
 old_skips=43,new_skips=43,duplicate_new_identity='REJECTED',formal_runs=0),indent=2))
