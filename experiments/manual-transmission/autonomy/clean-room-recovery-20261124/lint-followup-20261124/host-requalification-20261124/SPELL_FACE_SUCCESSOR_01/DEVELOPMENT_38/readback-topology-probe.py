exec(open('/workspace/scratch/eb9839d43aec/successor_authority_published_probe.py').read())
import importlib.util,types,hashlib
from pathlib import Path
p=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124/SPELL_FACE_SUCCESSOR_01/immutable_successor_readback_DRAFT.py');spec=importlib.util.spec_from_file_location('rb',p);r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
readback=p.read_bytes();q['readback_sha256']=hashlib.sha256(readback).hexdigest();mapping[(first,ns+'/immutable_successor_readback.py')]=readback;current['spell_face_successor']['source_freeze']=q;mapping[(first,m.HOST_NAMESPACE+'/CURRENT.json')]=json.dumps(current).encode();r.SOURCE=source;r.TREE=q['source_tree'];r.PINS_BLOB=q['candidate_pins_blob'];r.WORKFLOW_SHA=q['workflow_sha256'];r.WORKFLOW_BLOB=q['workflow_blob'];r.SOURCE_FREEZE_SHA=q['source_freeze_sha256'];r.RECEIVER_SHA=q['receiver_sha256'];r.RECEIVER_BLOB=q['receiver_blob']
meta={k:q[k] for k in ('source','source_tree','candidate_index','candidate_pins_blob','validation','validation_tree','workflow_path','workflow_blob','workflow_sha256','run_number')};meta.update(event=event,first_parent=first,job_id=123,run_id=456);args=types.SimpleNamespace(repo=Path.cwd(),receipt_commit='0'*40,directory=r.DIRECTORY,expected_live_head='0'*40);reader=r.Reader(args);reader.meta=meta;reader.verifier=m;reader.charter_bytes=auth;reader.raw=fake_raw;reader.text=lambda *a:fake_git(*a);assert reader.topology();print('SYNTHETIC independent readback topology PASS; no hosted run or artifact')
for key,value in [('source','bad'),('workflow_sha256','bad'),('run_number',3)]:
 old=reader.meta[key];reader.meta[key]=value
 try:reader.topology()
 except ValueError as e:print('changed topology '+key,'REJECT',str(e))
 else:raise AssertionError(key+' accepted')
 finally:reader.meta[key]=old
