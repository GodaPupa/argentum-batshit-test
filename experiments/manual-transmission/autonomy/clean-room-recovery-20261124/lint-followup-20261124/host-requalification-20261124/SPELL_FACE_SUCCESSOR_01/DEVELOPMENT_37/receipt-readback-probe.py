import copy,hashlib,importlib.util,json,types
from pathlib import Path
root=Path.cwd();base=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124';sd=base/'SPELL_FACE_SUCCESSOR_01'
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
l=module('ledger',sd/'successor_receipt_ledger_DRAFT.py');r=module('readback',sd/'immutable_successor_readback_DRAFT.py');prior=json.loads((base/'CURRENT.json').read_text());c=copy.deepcopy(prior);s=c['spell_face_successor'];s['hosted_activations']=1;s['activation']={'run_id':111,'job_id':222,'event':'e'*40};data=b'SYNTHETIC ORIGINAL ZIP';meta=dict(repository=r.REPOSITORY,branch=r.BRANCH,already_received=False,prior_receipt_count=0,run_id=111,job_id=222,event='e'*40,artifact_id=333,artifact_digest='sha256:'+hashlib.sha256(data).hexdigest(),artifact_size=len(data),fresh_reconciliation=True,sole_writer=True,automation_disabled=True,candidate_index='02',attempt=1,run_number=2,status='completed',job_status='completed',source='s',source_tree='t',validation='v',validation_tree='w',candidate_pins_blob='p',workflow_blob='b',workflow_sha256='h');s['source_freeze']={k:meta[k] for k in ('source','source_tree','validation','validation_tree','candidate_index','candidate_pins_blob','workflow_blob','workflow_sha256','run_number')};s['source_freeze']['source_freeze_sha256']='freeze';claim=l.evolve(c,'reserve',metadata=meta);step=l.evolve(claim,'download_pending');step=l.evolve(step,'download_verified',archive=data);step=l.evolve(step,'receive_pending');receipt={'schema':'manual-transmission/surge-original-receipt/v1','original_received_once':True,'admitted':False,'state':'FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED','metadata':meta};counts=dict(readiness_started=1,readiness_completed=1,qualification_started=1,qualification_completed=1);published=l.evolve(step,'receipt_published',receipt=receipt,runtime=counts)
first='a'*40;commit='b'*40;receipt_commit='c'*40;meta['first_parent']=first;obs={'EXPECTED.json':b'SYNTHETIC EXPECTATION','GITHUB_RUN.json':b'SYNTHETIC RUN','GITHUB_JOB.json':b'SYNTHETIC JOB','GITHUB_ARTIFACT.json':b'SYNTHETIC ARTIFACT'};sha=lambda b:hashlib.sha256(b).hexdigest();binding=lambda name:{'commit':commit,'path':r.PLAN_DIRECTORY+'/'+name,'sha256':sha(obs[name])};claim_bytes=json.dumps(claim).encode();entry={'commit':commit,'current_path':r.NAMESPACE+'/CURRENT.json','current_sha256':sha(claim_bytes),**{k:meta[k] for k in l.IDENTITY}};r.RECEIVER_SHA='1'*64;r.RECEIVER_BLOB='2'*40;prov={'schema':'manual-transmission/spell-face-receiving-provenance/v1','download_reservation':entry,'expected':binding('EXPECTED.json'),'api_observations':{k:binding(v) for k,v in r.API_FILES.items()},'receiver':{'commit':first,'path':r.RECEIVER_PATH,'blob':r.RECEIVER_BLOB,'sha256':r.RECEIVER_SHA}};files={**obs,'RECEIVING_PROVENANCE.json':json.dumps(prov).encode()};args=types.SimpleNamespace(repo=root,receipt_commit=receipt_commit,directory=r.DIRECTORY,expected_live_head=receipt_commit);reader=r.Reader(args);reader.meta=meta;reader.q=s['source_freeze'];reader.ancestor=lambda *a:None;reader.tree=lambda *a:{};reader.text=lambda *a:'';reader.file=lambda name:files[name]
def raw(ref,path):
 if ref=='8ba711c0395fedc59be5aff50c6034b3314a665c':return json.dumps(prior).encode()
 if ref==commit and path==r.NAMESPACE+'/CURRENT.json':return claim_bytes
 if ref==receipt_commit and path==r.NAMESPACE+'/CURRENT.json':return json.dumps(published).encode()
 if ref==commit and path.startswith(r.PLAN_DIRECTORY+'/'):return obs[path.rsplit('/',1)[1]]
 raise AssertionError((ref,path))
reader.raw=raw;assert reader.provenance();print('SYNTHETIC ledger-to-readback reservation and published receipt PASS; no real transport')
def reject(label,mut):
 global published
 saved=copy.deepcopy(published);mut()
 try:reader.provenance()
 except (ValueError,KeyError) as e:print(label,'REJECT',str(e))
 else:raise AssertionError(label+' accepted')
 finally:published=saved
reject('missing actual download',lambda:published['spell_face_successor']['receiving'].__setitem__('download_invocations',0))
reject('changed historical attempt',lambda:published['attempts'].__setitem__('qualification_started',0))
reject('changed published owner',lambda:published.__setitem__('owner','other'))
reject('changed safeguard',lambda:published['safeguards'].__setitem__('phase2_games',1))
reject('changed frozen source',lambda:published['spell_face_successor']['receiving'].__setitem__('source_freeze_sha256','other'))
