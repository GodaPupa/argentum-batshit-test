"""Perform pre-dispatch checks only; never reserve or execute a hosted run."""
from pathlib import Path
import datetime,hashlib,json,subprocess,sys,xml.etree.ElementTree as ET
import yaml
root=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
post=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/POST_FAILURE_CORRECTION_20261228'
controls=post/'CONTROL_V3_DRAFT';dev=post/'DEVELOPMENT_VALIDATION_01'
sys.path.insert(0,str(controls));import authority_v3 as a,qualification_ledger_v3 as ledger
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(*x):return subprocess.check_output(['git',*x],cwd=root).decode().strip()
def raw(ref,path):return subprocess.check_output(['git','show',ref+':'+path],cwd=root)
head='cec0966399828782d6afddc509db45db51d72466';source='7b3af13f2b866d37d9f7c5bcec0babb1c4c0095a';validation='6f7d5d7470d5220f672a358b77d5ecd8c86547dc'
assert git('rev-parse','HEAD')==head and not git('diff','--name-only')
assert git('merge-base','--is-ancestor',source,head)==''
q=ledger.freeze(root,validation)
assert q['source']==source and q['source_tree']==git('rev-parse',source+'^{tree}')
pins=json.loads(raw(source,a.PINS_PATH));old=json.loads(raw(a.OLD_SOURCE,a.PINS_PATH))
assert len(pins['bindings'])==382 and set(pins['bindings'])==set(old['bindings'])|{a.TEST}
assert {p for p in old['bindings'] if old['bindings'][p]!=pins['bindings'][p]}=={a.PRODUCTION}
for path,pin in pins['bindings'].items():
 b=raw(source,path);assert pin==dict(sha256=sha(b),bytes=len(b)) and (root/path).read_bytes()==b
assert set(git('diff','--name-only',a.OLD_SOURCE,source).splitlines())=={a.PRODUCTION,a.TEST,a.PINS_PATH}
class Verifier:
 @staticmethod
 def raw(ref,path):return raw(ref,path)
 @staticmethod
 def check(ok,message):
  if not ok:raise ValueError(message)
a._verify_exact_patch(Verifier,head,source)
test=raw(source,a.TEST).decode();assert 'castAction.manaCostString shouldBe "{0}"' in test and 'lifeBefore - 4' in test
assert git('rev-parse',head+':'+a.OLD_RECEIPT)==git('rev-parse',a.BASELINE+':'+a.OLD_RECEIPT)
assert raw(head,a.OLD_READBACK)==raw(a.BASELINE,a.OLD_READBACK)
historical=json.loads((dev/'PRIOR_FAILURE_INDEPENDENT_READBACK.json').read_bytes())
assert historical['state']=='ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED' and historical['complete_failure_evidence_readback'] is True
assert historical['exact_original_archive_bytes_verified'] is True and historical['independent_raw_audit']['state']=='FAIL'
expected={'InsideInformationScenarioTest':4,'WoeCardsBatch12ScenarioTest':13,'AdventureSpellFaceCostRegressionTest':17,'SurgeCostCompositionTest':20}
focus={}
for klass,count in expected.items():
 path=dev/'FOCUSED_XML'/('TEST-com.wingedsheep.engine.scenarios.'+klass+'.xml');b=path.read_bytes();x=ET.fromstring(b)
 assert int(x.get('tests'))==count and all(int(x.get(k))==0 for k in ('failures','errors','skipped'))
 if klass=='InsideInformationScenarioTest':assert any(c.get('name')==a.NEW_IDENTITY.split('\t')[-1] for c in x.iter('testcase'))
 focus[klass]=dict(tests=count,sha256=sha(b))
assert sum(x['tests'] for x in focus.values())==54
mutation=json.loads((dev/'MUTATION_STRUCTURE.JSON').read_bytes())
assert mutation['state']=='PASS' and mutation['scope']=='structural-only' and mutation['mutants']==14 and mutation['forms']==15 and mutation['behavioral_witness_tests_run'] is False
again=json.loads(subprocess.check_output(['python3',str(Path(__file__).with_name('validate_mutant_structure.py'))],cwd=root))
assert again==mutation
inventory=json.loads((controls/'INVENTORY_V3.json').read_bytes());assert inventory['baseline_ordinary']==19429 and inventory['prior_additions']==17 and inventory['new_additions']==1 and inventory['ordinary_total']==19447 and inventory['historical_skips']==43
realxml=json.loads((dev/'INVENTORY_REAL_XML_SYNTHETIC.JSON').read_bytes());assert realxml['state']=='PASS' and realxml['old_original_failure_observed'] and realxml['edited_only_scratch_copy'] and realxml['duplicate_new_identity']=='REJECTED'
rehearsal=json.loads((dev/'SYNTHETIC_CONTROL_REHEARSAL.json').read_bytes());assert rehearsal['state']=='PASS' and rehearsal['synthetic_only'] and rehearsal['formal_runs']==0 and rehearsal['refs_updated']==0
assert rehearsal['negative_count']>=21 and rehearsal['receipt']['readback_state']=='ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED'
assert rehearsal['success_receipt']['readback_state']=='ORIGINAL_HOSTED_PASS_READBACK_VERIFIED_ADMISSION_PENDING'
assert rehearsal['success_receipt']['ordinary']==dict(rows=19447,skips=43,failures=0)
assert rehearsal['control_sha256']=={n:q['control_files'][n]['sha256'] for n in a.CONTROL_FILES}
derivation=json.loads((dev/'CONTROL_DERIVATION.json').read_bytes());assert derivation['state']=='PASS' and derivation['formal_runs']==0
workflow=yaml.load((controls/'CI_ACTIVATION_V3.yml').read_text(),Loader=yaml.BaseLoader)
assert workflow['on']['push']['branches']==[a.BRANCH] and workflow['on']['push']['paths']==[a.WORKFLOW]
assert workflow['jobs']['verify']['if']=='github.run_number == 1 && github.run_attempt == 1' and workflow['jobs']['verify']['runs-on']=='ubuntu-24.04'
assert workflow['concurrency']['cancel-in-progress']=='false'
current=json.loads((root/a.NAMESPACE/'CURRENT.json').read_bytes());prior=json.loads(raw(a.BASELINE,a.NAMESPACE+'/CURRENT.json'))
assert all(current[k]==prior[k] for k in set(prior)-{'updated_utc'})
new=current['post_failure_qualification_20261228']
assert new['state']=='AUTHORIZED_PREPARATION' and new['hosted_activations_authorized']==1 and new['hosted_activation_reservations']==new['hosted_activations']==new['qualification_starts']==0
assert current['java_pin_qualification_01']['hosted_activations']==1 and current['java_pin_qualification_01']['activation']['run_id']==50243601761
provider=json.loads((post/'PROVIDER_RECONCILIATION_PRE_RESERVATION.json').read_bytes())
assert provider['branch_head']==head and provider['active_branch_runs']==provider['active_manual_runs_across_repository']==0
assert provider['prior_run']==50243601761 and provider['prior_run_conclusion']=='failure' and provider['new_workflow_endpoint']=='404_NOT_FOUND'
assert provider['new_workflow_runs_on_branch']==provider['new_workflow_runs_since_2026_12_28']==0
report=dict(schema='manual-transmission/post-failure-pre-dispatch/v1',state='PASS',observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 source=source,source_tree=q['source_tree'],validation=validation,validation_tree=q['validation_tree'],binding_count=382,
 ordinary_total=19447,historical_skips=43,new_identity=a.NEW_IDENTITY,hosted_activations=0,admitted=False,
 focused=dict(inside_information=4,woe=13,adventure=17,surge=20),
 controls=dict(inventory='PASS',historical_evidence='PASS',source_integrity='PASS',mutation_structure='PASS',readiness_derivation='PASS',control_rehearsal='PASS'),
 focused_xml=focus,ordinary_baseline=19429,previous_additive=17,new_additive=1,ordinary_pass_required=19404,
 mutation_witnesses=14,mutation_behavioral_execution='PENDING_FULL_HOSTED_QUALIFICATION',
 hosted_readiness='REQUIRED_IN_SAME_DOCKER_CAPABLE_HOST_BEFORE_QUALIFICATION',
 prior_failure_run=50243601761,prior_failure_immutable_readback='VERIFIED',
 qualification_state='NOT_STARTED',local_focused_tests_are_not_formal_acceptance=True,
 workflow_path=a.WORKFLOW,workflow_blob=q['workflow_blob'],control_sha256=rehearsal['control_sha256'],
 provider_reconciliation_sha256=sha((post/'PROVIDER_RECONCILIATION_PRE_RESERVATION.json').read_bytes()))
out=post/'PRE_DISPATCH.json';assert not out.exists();out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('state','source','validation','ordinary_total','historical_skips','focused','controls','qualification_state')},indent=2))
