import copy,hashlib,importlib.util,json,sys,tempfile,zipfile
from pathlib import Path
root=Path.cwd();p=root/'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/receive_successor_DRAFT.py';spec=importlib.util.spec_from_file_location('receiver_draft',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
try:m.configure(root)
except ValueError as e:print('unfinalized source pins REJECT',e)
else:raise AssertionError('unfinalized receiver accepted')
ref='a'*40;m.SOURCE=ref;m.SOURCE_TREE='b'*40;m.PINS_BLOB='c'*40;m.CHARTER_BLOB='d'*40;m.CHARTER_SHA256='e'*64
x={k:None for k in m.META_KEYS};x.update(repository=m.REPOSITORY,branch=m.BRANCH,epoch=m.EPOCH,candidate_index='02',event='1'*40,source=m.SOURCE,source_tree=m.SOURCE_TREE,validation='2'*40,validation_tree='3'*40,workflow_blob='4'*40,workflow_sha256='5'*64,protocol_blob=m.PROTOCOL_BLOB,candidate_pins_blob=m.PINS_BLOB,run_id=123,job_id=456,artifact_id=789,artifact_name=m.ARTIFACT_PREFIX+'123',artifact_digest='sha256:'+'6'*64,artifact_size=100,attempt=1,run_number=2,status='completed',job_status='completed',conclusion='failure',job_conclusion='failure',already_received=False,fresh_reconciliation=True,sole_writer=True,automation_disabled=True,first_parent='7'*40,workflow_path=m.WORKFLOW,recovery_id=m.EPOCH,charter_commit=m.CHARTER_COMMIT,charter_blob=m.CHARTER_BLOB,charter_sha256=m.CHARTER_SHA256,lane='ci',attempt_id=m.EPOCH+'/spell-face-ci-01',prior_receipt_count=0,selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False)
m.envelope_scope_check(x,copy.deepcopy(x));print('SYNTHETIC matching failed terminal metadata PASS (not admission)')
def probe(label,key,value):
 y=copy.deepcopy(x);y[key]=value
 try:m.envelope_scope_check(y,x)
 except ValueError as e:print(label,'REJECT',e);return
 raise AssertionError(label+' accepted')
for a in [('duplicate prior receipt','prior_receipt_count',1),('wrong run number','run_number',1),('rerun attempt','attempt',2),('already received','already_received',True),('unverified reconciliation','fresh_reconciliation',False),('artifact substitution','artifact_id',790),('bad digest','artifact_digest','sha256:'+'0'*64),('owner conflict','sole_writer',False),('adverse scheduler','automation_disabled',False)]:probe(*a)
# Test the exact preserved original unpacker through the additional safe-member wrapper.
rec=root/'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114';sys.path.insert(0,str(rec));base_spec=importlib.util.spec_from_file_location('base_receiver',rec/'receive.py');base=importlib.util.module_from_spec(base_spec);base_spec.loader.exec_module(base);m._BASE=base
with tempfile.TemporaryDirectory() as d:
 d=Path(d)
 def make(path,files):
  with zipfile.ZipFile(path,'w') as z:
   for name,data in files.items():z.writestr(name,data)
 def meta(path):return {'artifact_size':path.stat().st_size,'artifact_digest':'sha256:'+hashlib.sha256(path.read_bytes()).hexdigest()}
 payload=b'original';manifest=json.dumps({'report.txt':hashlib.sha256(payload).hexdigest()}).encode();z=d/'safe.zip';make(z,{'report.txt':payload,'MANIFEST.json':manifest});m.unpack(z,d/'safe',meta(z));print('SYNTHETIC safe original zip and manifest PASS')
 z=d/'bad.zip';make(z,{'../escape':b'x','MANIFEST.json':b'{}'})
 try:m.unpack(z,d/'bad',meta(z))
 except ValueError as e:print('unsafe archive path REJECT',e)
 else:raise AssertionError('unsafe archive accepted')
