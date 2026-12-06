import copy,hashlib,importlib.util,json
from pathlib import Path
ns=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124');p=ns/'SPELL_FACE_SUCCESSOR_01/successor_receipt_ledger_DRAFT.py';spec=importlib.util.spec_from_file_location('ledger',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);base=json.loads((ns/'CURRENT.json').read_text());s=base['spell_face_successor'];s['hosted_activations']=1;s['activation']={'run_id':111,'job_id':222,'event':'e'*40};archive=b'SYNTHETIC ORIGINAL ZIP';metadata=dict(repository='GodaPupa/argentum-batshit-test',branch='manual-transmission/clean-room-recovery-20261124',already_received=False,prior_receipt_count=0,run_id=111,job_id=222,event='e'*40,artifact_id=333,artifact_digest='sha256:'+hashlib.sha256(archive).hexdigest(),artifact_size=len(archive),fresh_reconciliation=True,sole_writer=True,automation_disabled=True,candidate_index='02',attempt=1,run_number=2,status='completed',job_status='completed',source='s',source_tree='t',validation='v',validation_tree='w',candidate_pins_blob='p',workflow_blob='b',workflow_sha256='h');s['source_freeze']={k:metadata[k] for k in ('source','source_tree','validation','validation_tree','candidate_index','candidate_pins_blob','workflow_blob','workflow_sha256','run_number')};s['source_freeze']['source_freeze_sha256']='freeze';old=copy.deepcopy(base)
r=m.evolve(base,'reserve',metadata=metadata);assert base==old and r['attempts']==old['attempts'] and r['artifact_recovery_01']==old['artifact_recovery_01'];print('SYNTHETIC exact reservation preserves historical counters and uncertainty PASS')
a=m.evolve(r,'download_pending');assert a['spell_face_successor']['receiving']['download_invocations'] is None;print('SYNTHETIC pending transport remains unknown PASS')
b=m.evolve(a,'download_verified',archive=archive);c=m.evolve(b,'receive_pending');assert c['spell_face_successor']['receiving']['receiving_invocations'] is None;print('SYNTHETIC pending receiver remains unknown PASS')
receipt={'schema':'manual-transmission/surge-original-receipt/v1','original_received_once':True,'admitted':False,'state':'FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED','metadata':metadata};counts=dict(readiness_started=1,readiness_completed=1,qualification_started=1,qualification_completed=1);d=m.evolve(c,'receipt_published',receipt=receipt,runtime=counts);assert d['admitted'] is False and d['attempts']==old['attempts'];print('SYNTHETIC failed qualification receipt preserved without admission PASS')
def reject(label,fn):
 try:fn()
 except (ValueError,KeyError) as e:print(label,'REJECT',str(e));return
 raise AssertionError(label+' accepted')
reject('duplicate reservation',lambda:m.evolve(r,'reserve',metadata=metadata))
reject('unverified ZIP',lambda:m.evolve(a,'download_verified',archive=b'wrong'))
reject('duplicate invocation',lambda:m.evolve(a,'download_pending'))
reject('receipt before invocation',lambda:m.evolve(b,'receipt_published',receipt=receipt,runtime=counts))
reject('duplicate receipt',lambda:m.evolve(d,'receipt_published',receipt=receipt,runtime=counts))
changed=copy.deepcopy(c);changed['spell_face_successor']['source_freeze']['source_freeze_sha256']='changed';reject('changed source freeze',lambda:m.evolve(changed,'receipt_published',receipt=receipt,runtime=counts))
changed=copy.deepcopy(counts);changed['qualification_started']=0;reject('impossible runtime order',lambda:m.evolve(c,'receipt_published',receipt=receipt,runtime=changed))
for key,value in [('already_received',True),('prior_receipt_count',1),('branch','main'),('artifact_id',0),('attempt',2)]:
 x=copy.deepcopy(metadata);x[key]=value;reject('changed provider '+key,lambda x=x:m.evolve(base,'reserve',metadata=x))
