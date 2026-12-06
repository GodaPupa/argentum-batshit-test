import copy,importlib.util,json,types
from pathlib import Path
p=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/immutable_successor_readback_DRAFT.py');s=importlib.util.spec_from_file_location('rb',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);event='e'*40;meta=dict(run_id=111,job_id=222,artifact_id=333,event=event,status='completed',job_status='completed',conclusion='failure',job_conclusion='failure',artifact_size=99,artifact_name='synthetic',artifact_digest='sha256:'+'a'*64);run=dict(id=111,run_attempt=1,run_number=2,repository={'full_name':m.REPOSITORY,'id':3},head_branch=m.BRANCH,head_sha=event,event='push',path=m.WORKFLOW,status='completed',conclusion='failure');job=dict(id=222,run_id=111,head_sha=event,name='verify',status='completed',conclusion='failure',labels=['ubuntu-24.04']);artifact=dict(id=333,size_in_bytes=99,name='synthetic',digest=meta['artifact_digest'],expired=False,workflow_run=dict(id=111,head_sha=event,head_branch=m.BRANCH,repository_id=3));values={'GITHUB_RUN.json':run,'GITHUB_JOB.json':job,'GITHUB_ARTIFACT.json':artifact};args=types.SimpleNamespace(repo=Path.cwd(),receipt_commit='0'*40,directory=m.DIRECTORY,expected_live_head='0'*40);reader=m.Reader(args);reader.meta=meta;reader.file=lambda k:json.dumps(values[k]).encode();assert reader.api();print('SYNTHETIC matching provider run/job/artifact PASS; no real artifact')
def probe(label,which,key,value):
 saved=copy.deepcopy(values[which]);values[which][key]=value
 try:reader.api()
 except (ValueError,KeyError) as e:print(label,'REJECT',str(e))
 else:raise AssertionError(label+' accepted')
 finally:values[which]=saved
probe('wrong run number','GITHUB_RUN.json','run_number',1)
probe('rerun attempt','GITHUB_RUN.json','run_attempt',2)
probe('wrong event','GITHUB_RUN.json','head_sha','f'*40)
probe('wrong job','GITHUB_JOB.json','id',223)
probe('self hosted runner','GITHUB_JOB.json','labels',['ubuntu-24.04','self-hosted'])
probe('wrong artifact digest','GITHUB_ARTIFACT.json','digest','sha256:'+'b'*64)
probe('expired artifact','GITHUB_ARTIFACT.json','expired',True)
