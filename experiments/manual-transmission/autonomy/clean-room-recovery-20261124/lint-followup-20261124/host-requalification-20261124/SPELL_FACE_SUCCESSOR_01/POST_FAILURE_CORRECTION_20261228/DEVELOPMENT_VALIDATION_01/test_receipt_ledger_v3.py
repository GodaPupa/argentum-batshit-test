import copy,hashlib,json,sys
from pathlib import Path
root=next(p for p in Path(__file__).resolve().parents if (p/'.git').exists())
p=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/POST_FAILURE_CORRECTION_20261228/CONTROL_V3_DRAFT'
sys.path.insert(0,str(p));import authority_v3 as a,receipt_ledger_v3 as r
current=json.loads((root/a.NAMESPACE/'CURRENT.json').read_text())
blob=b'synthetic archive only';d='sha256:'+hashlib.sha256(blob).hexdigest()
q=dict(source='a'*40,source_tree='b'*40,candidate_index='02',candidate_pins_blob='c'*40,validation='d'*40,validation_tree='e'*40,workflow_blob='f'*40,workflow_sha256='1'*64,run_number=1,source_freeze_sha256='2'*64)
n=current['post_failure_qualification_20261228'];n.update(state='ACTIVATION_OBSERVED',hosted_activation_reservations=1,hosted_activations=1,qualification_starts=None,qualification_completions=None,source_freeze=q,activation=dict(run_id=123,job_id=456,event='3'*40))
meta=dict(repository='GodaPupa/argentum-batshit-test',branch=a.BRANCH,attempt_id=a.ATTEMPT_ID,candidate_index='02',attempt=1,run_number=1,status='completed',job_status='completed',fresh_reconciliation=True,sole_writer=True,automation_disabled=True,already_received=False,prior_receipt_count=0,run_id=123,job_id=456,event='3'*40,artifact_id=789,artifact_size=len(blob),artifact_digest=d,**{k:v for k,v in q.items() if k not in ('source_freeze_sha256','candidate_index','run_number')})
meta['candidate_index']='02';meta['run_number']=1
claim=r.evolve(current,'reserve',metadata=meta)
failed=[]
def reject(label,fn):
 try:fn()
 except (ValueError,KeyError,TypeError):failed.append(label);return
 raise AssertionError('accepted '+label)
reject('duplicate reservation',lambda:r.evolve(claim,'reserve',metadata=meta))
for key,value in [('attempt_id',a.EPOCH+'/java-pin-ci-01'),('run_number',2),('attempt',2),('artifact_size',0),('event','4'*40),('already_received',True)]:
 wrong=copy.deepcopy(meta);wrong[key]=value;reject('mismatched '+key,lambda wrong=wrong:r.evolve(current,'reserve',metadata=wrong))
pending=r.evolve(claim,'download_pending')
reject('wrong archive',lambda:r.evolve(pending,'download_verified',archive=blob+b'x'))
ready=r.evolve(pending,'download_verified',archive=blob)
reject('second download',lambda:r.evolve(ready,'download_pending'))
waiting=r.evolve(ready,'receive_pending')
receipt=dict(schema='manual-transmission/surge-original-receipt/v1',original_received_once=True,admitted=False,state='FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED',metadata=meta)
runtime=dict(readiness_started=0,readiness_completed=0,qualification_started=0,qualification_completed=0)
published=r.evolve(waiting,'receipt_published',receipt=receipt,runtime=runtime)
reject('second receiver',lambda:r.evolve(published,'receive_pending'))
readback=dict(original_ci_pass_readback_verified=False,complete_failure_evidence_readback=True,scientific_admission=False)
done=r.evolve(published,'readback_published',readback=readback)
assert done['post_failure_qualification_20261228']['state']=='ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED'
assert done['java_pin_qualification_01']==current['java_pin_qualification_01']
wrong=dict(readback,original_ci_pass_readback_verified=True)
reject('contradictory readback',lambda:r.evolve(published,'readback_published',readback=wrong))
print(json.dumps(dict(state='PASS',synthetic_only=True,formal_runs=0,rejected=failed,old_receipt_unchanged=True),indent=2))
