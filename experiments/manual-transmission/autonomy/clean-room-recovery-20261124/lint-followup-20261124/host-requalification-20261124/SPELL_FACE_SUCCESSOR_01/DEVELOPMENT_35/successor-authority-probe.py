import copy,hashlib,importlib.util,json,subprocess
from pathlib import Path
p=Path('experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114/verify_dispatch.py');spec=importlib.util.spec_from_file_location('vd',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
source='b7bd572d39444640ec974dc746dfadfebc552e92';first='SYNTHETIC_FIRST';validation='SYNTHETIC_VALIDATION';event='SYNTHETIC_EVENT';ns=m.HOST_NAMESPACE+'/SPELL_FACE_SUCCESSOR_01';prior=json.loads(m.raw('8ba711c0395fedc59be5aff50c6034b3314a665c',m.HOST_NAMESPACE+'/CURRENT.json'));current=copy.deepcopy(prior)
current['status']='SPELL_FACE_SUCCESSOR_QUALIFICATION_RESERVED';succ=current['spell_face_successor'];succ.update(state='QUALIFICATION_RESERVED',formal_qualification_authorized=1,formal_qualification_started=0,hosted_activations=1)
workflow=b'SYNTHETIC FROZEN WORKFLOW';helper=b'SYNTHETIC READINESS HELPER';receiver=b'SYNTHETIC RECEIVER';readback=b'SYNTHETIC READBACK';contract=json.dumps({'full_source_bindings':381}).encode();sha=lambda x:hashlib.sha256(x).hexdigest();blob=m.git('rev-parse',source+':'+m.RECORD+'/CANDIDATE_PINS.json')
frozen={'source':source,'source_tree':'SYNTHETIC_TREE','candidate_pins_blob':blob,'candidate_index':'02','binding_count':381};freeze=json.dumps({'qualification':frozen}).encode();q=dict(frozen,validation=validation,validation_tree='SYNTHETIC_VALIDATION_TREE',workflow_path=m.HOST_WORKFLOW_PATH,workflow_blob='SYNTHETIC_WORKFLOW_BLOB',workflow_sha256=sha(workflow),source_freeze_sha256=sha(freeze),receiver_sha256=sha(receiver),receiver_blob='SYNTHETIC_RECEIVER_BLOB',readback_sha256=sha(readback),readback_blob='SYNTHETIC_READBACK_BLOB',readiness_contract_sha256=sha(contract),readiness_helper_sha256=sha(helper),readiness_helper_blob='SYNTHETIC_HELPER_BLOB',run_number=2);succ['source_freeze']=q
scope=dict(recovery_id=m.HOST_EPOCH,branch=m.CLEAN_BRANCH,attempt=1,attempt_id=m.HOST_EPOCH+'/spell-face-ci-01',candidate_index='02');envelope=dict(first_parent=first,source=source,validation=validation,event=event,qualification=q,spell_face_successor=scope,job_id=123,run='456',attempt=1)
auth=m.raw('cc5d7b8db123ffb3ea66f9ad01f662ad38bd88c7',ns+'/AUTHORIZATION.json');mapping={(first,m.HOST_NAMESPACE+'/CURRENT.json'):json.dumps(current).encode(),(first,ns+'/AUTHORIZATION.json'):auth,(first,ns+'/CI_ACTIVATION_SUCCESSOR.yml'):workflow,(event,m.HOST_WORKFLOW_PATH):workflow,(validation,m.HOST_WORKFLOW_PATH):workflow,(first,ns+'/SOURCE_FREEZE_SUCCESSOR.json'):freeze,(first,ns+'/hosted_runtime_successor.py'):helper,(first,ns+'/receive_successor.py'):receiver,(first,ns+'/immutable_successor_readback.py'):readback,(first,ns+'/READINESS_CONTRACT_SUCCESSOR.json'):contract};raw=m.raw;git=m.git
def fake_raw(ref,path):return mapping.get((ref,path),None) if (ref,path) in mapping else raw(ref,path)
def fake_git(*args):
 lookup={('merge-base','--is-ancestor',source,first):'',('diff','--name-only',source,first):ns+'/CURRENT.json',('show','-s','--format=%P',event):first+' '+validation,('show','-s','--format=%P',validation):source,('diff','--name-only',source,validation):m.HOST_WORKFLOW_PATH,('diff','--name-only',first,event):m.HOST_WORKFLOW_PATH,('rev-parse',source+'^{tree}'):'SYNTHETIC_TREE',('rev-parse',validation+'^{tree}'):'SYNTHETIC_VALIDATION_TREE',('rev-parse',event+':'+m.HOST_WORKFLOW_PATH):'SYNTHETIC_WORKFLOW_BLOB',('rev-parse',first+':'+ns+'/hosted_runtime_successor.py'):'SYNTHETIC_HELPER_BLOB',('rev-parse',first+':'+ns+'/receive_successor.py'):'SYNTHETIC_RECEIVER_BLOB',('rev-parse',first+':'+ns+'/immutable_successor_readback.py'):'SYNTHETIC_READBACK_BLOB'}
 return lookup[args] if args in lookup else git(*args)
m.raw=fake_raw;m.git=fake_git
m.verify_spell_face_authority_draft(envelope);print('SYNTHETIC exact reserved successor PASS; no run started')
def reject(label,mut):
 global current,envelope
 saved=copy.deepcopy(current);mut();mapping[(first,m.HOST_NAMESPACE+'/CURRENT.json')]=json.dumps(current).encode()
 try:m.verify_spell_face_authority_draft(envelope)
 except (ValueError,KeyError) as e:print(label,'REJECT',str(e))
 else:raise AssertionError(label+' accepted')
 finally:current=saved;mapping[(first,m.HOST_NAMESPACE+'/CURRENT.json')]=json.dumps(current).encode()
reject('second activation',lambda:current['spell_face_successor'].__setitem__('hosted_activations',2))
reject('already started',lambda:current['spell_face_successor'].__setitem__('formal_qualification_started',1))
reject('changed old attempts',lambda:current['attempts'].__setitem__('qualification_started',0))
reject('new owner',lambda:current.__setitem__('owner','other'))
reject('enabled scheduler',lambda:current['lease'].__setitem__('scheduled_executor_enabled',True))
reject('pre-admission',lambda:current.__setitem__('admitted',True))
reject('phase2 games',lambda:current['safeguards'].__setitem__('phase2_games',1))
