from pathlib import Path
root=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124');old=(root/'receive_hosted.py').read_text();s=old
# Immutable source and authorization values are filled only after the source freeze.
s=s.replace("SOURCE = '9ae883029afe28e1969179b00343e2ebafc836e8'","SOURCE = 'PENDING_SUCCESSOR_SOURCE'",1)
s=s.replace("SOURCE_TREE = 'e6ec12d9a5b3c2d8ee344fe7a3ff403d2ef2256f'","SOURCE_TREE = 'PENDING_SUCCESSOR_TREE'",1)
s=s.replace("PINS_BLOB = '8fa371d1a97c910ef0e7f4b0cba08c6a75e276bf'","PINS_BLOB = 'PENDING_SUCCESSOR_PINS'",1)
s=s.replace("CHARTER_COMMIT = 'bd1110a0fafcfe4039a432a9ad9e955166dbc523'","CHARTER_COMMIT = 'cc5d7b8db123ffb3ea66f9ad01f662ad38bd88c7'",1)
s=s.replace("CHARTER_BLOB = '2b2a03f45c8d2b490720ce2c7ccb375b5157bcd5'","CHARTER_BLOB = 'PENDING_AUTHORITY_BLOB'",1)
s=s.replace("CHARTER_SHA256 = '5b4e30d8594b6c1e4a6d8f2ec2f4a0bdb0a6dba7e314e8deddffcad66b06f701'","CHARTER_SHA256 = 'PENDING_AUTHORITY_SHA256'",1)
s=s.replace("RECEIVER_PATH = NAMESPACE + '/receive_hosted.py'","RECEIVER_PATH = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/receive_successor.py'",1)
s=s.replace("READBACK_PATH = NAMESPACE + '/immutable_hosted_readback.py'","READBACK_PATH = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/immutable_successor_readback.py'",1)
s=s.replace("READINESS_PATH = NAMESPACE + '/hosted_runtime.py'","READINESS_PATH = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/hosted_runtime_successor.py'",1)
for name,old_hash in [('receive.py','00be55d69206bae346f602c3a633a2056fe77de59c3e0691e689001bc101fbd6'),('audit_reports.py','aed497bac5eafd80fc141557768c7697472324d5da087cf1fe3fb66741075e81'),('verify_dispatch.py','4a3570993ba9328dac7e3db94ac7daa12a24d547dd88a8ffb2246671bc7fbd1c'),('CANDIDATE_PINS.json','831ec02ecfa47d59b7504950ee0334fcc99da46a5e09f2bde669b90fa20a6374')]:
 assert s.count(old_hash)==1;s=s.replace(old_hash,'PENDING_SHA256_'+name,1)
a=s.index('def configure(source_root):');b=s.index('\ndef envelope_scope_check(',a)
configure='''def configure(source_root):
    """Bind frozen source and retain the original receiver/auditor byte contracts."""
    global _ROOT, _BASE, _VERIFIER, _CONTEXT, _PINS
    for name,value in [('SOURCE',SOURCE),('SOURCE_TREE',SOURCE_TREE),('AUTHORITY_COMMIT',CHARTER_COMMIT),('AUTHORITY_BLOB',CHARTER_BLOB),('PINS_BLOB',PINS_BLOB)]:
        object_id(value,name)
    for name,value in [('authority',CHARTER_SHA256),*SOURCE_HASHES.items()]:
        require(isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None,'unfinalized SHA256 '+name)
    _ROOT=Path(source_root).resolve();_BASE=None;_VERIFIER=None;_CONTEXT=None
    require(git('rev-parse',SOURCE+'^{tree}')==SOURCE_TREE,'pinned successor source tree')
    require(git('rev-parse',SOURCE+':'+RECORD+'/CANDIDATE_PINS.json')==PINS_BLOB,'pinned successor pins blob')
    files={}
    for name,expected in SOURCE_HASHES.items():
        data=raw(SOURCE,RECORD+'/'+name)
        require(sha(data)==expected and (_ROOT/RECORD/name).read_bytes()==data,'exact immutable receiving dependency '+name)
        files[name]=data
    _PINS=json.loads(files['CANDIDATE_PINS.json'])
    require(len(_PINS['bindings'])==381,'exact successor binding count')
    for path,pin in _PINS['bindings'].items():
        contents=(_ROOT/path).read_bytes()
        require(len(contents)==pin['bytes'] and sha(contents)==pin['sha256'],'receiving source restored and bound '+path)
    audit=load_pinned_module('_manual_spell_face_audit',files['audit_reports.py'],_ROOT/RECORD/'audit_reports.py')
    missing=object();previous=sys.modules.get('audit_reports',missing);sys.modules['audit_reports']=audit
    try:
        _BASE=load_pinned_module('_manual_frozen_original_receiver',files['receive.py'],_ROOT/RECORD/'receive.py')
    finally:
        if previous is missing: del sys.modules['audit_reports']
        else: sys.modules['audit_reports']=previous
    _VERIFIER=load_pinned_module('_manual_spell_face_source_verifier',files['verify_dispatch.py'],_ROOT/RECORD/'verify_dispatch.py')
    _VERIFIER.verify_spell_face_source_draft(SOURCE)
'''
s=s[:a]+configure+s[b:]
s=s.replace("require(actual['attempt']==actual['run_number']==1,'attempt/run number cap')","require(actual['attempt']==1 and actual['run_number']==2,'successor attempt and workflow run number')",1)
s=s.replace("require(actual['attempt_id'] == EPOCH + '/ci-01', 'clean-room CI attempt identity')","require(actual['attempt_id'] == EPOCH + '/spell-face-ci-01', 'successor CI attempt identity')",1)
a=s.index('def verify_expected_topology(expected):');b=s.index('\ndef envelope_check(',a)
topology='''def verify_expected_topology(expected):
    """Use the independently observed provider identity and exact reserved successor."""
    global _READINESS_MODULE,_READINESS_CONTRACT
    require(_BASE is not None and _VERIFIER is not None,'receiver dependencies not configured')
    first,validation,event=(expected[k] for k in ('first_parent','validation','event'))
    current=json.loads(raw(first,NAMESPACE+'/CURRENT.json'));q=current['spell_face_successor']['source_freeze']
    for key in ('source','source_tree','candidate_index','candidate_pins_blob','validation','validation_tree','workflow_path','workflow_blob','workflow_sha256','run_number'):
        require(q[key]==expected[key],'carrier equals independent provider expectation '+key)
    authority_path=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/AUTHORIZATION.json'
    authority=raw(CHARTER_COMMIT,authority_path)
    require(git('rev-parse',CHARTER_COMMIT+':'+authority_path)==CHARTER_BLOB and sha(authority)==CHARTER_SHA256,'immutable successor authority identity')
    historical=json.loads(raw(HISTORICAL_CHECKPOINT,'experiments/manual-transmission/autonomy/CURRENT.json'))
    grant=historical['surge_bushwhacker_production_authorization']
    envelope=dict(event=event,first_parent=first,validation=validation,source=SOURCE,qualification=q,grant=grant,
                  run=str(expected['run_id']),job_id=expected['job_id'],attempt=1,local_execution=False,
                  spell_face_successor=dict(recovery_id=EPOCH,branch=BRANCH,attempt=1,attempt_id=EPOCH+'/spell-face-ci-01',candidate_index='02'))
    _VERIFIER.verify_spell_face_authority_draft(envelope)
    receiver=raw(first,RECEIVER_PATH)
    require(receiver==Path(__file__).read_bytes() and sha(receiver)==q['receiver_sha256'],'exact pre-activation receiver')
    helper=raw(first,READINESS_PATH)
    require(sha(helper)==q['readiness_helper_sha256'],'exact readiness helper')
    _READINESS_MODULE=load_pinned_module('_manual_immutable_successor_readiness',helper,_ROOT/READINESS_PATH)
    contract=raw(first,NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/READINESS_CONTRACT_SUCCESSOR.json')
    require(sha(contract)==q['readiness_contract_sha256'],'exact successor readiness contract')
    _READINESS_CONTRACT=json.loads(contract)
    return envelope
'''
s=s[:a]+topology+s[b:]
s=s.replace("hosted['source_bindings_verified']==378","hosted['source_bindings_verified']==381",1)
s=s.replace('Original-artifact receiver for the authorized single hosted Manual grant.','DRAFT successor original-artifact receiver; pending pins prevent use.',1)
p=root/'SPELL_FACE_SUCCESSOR_01'/'receive_successor_DRAFT.py';p.write_text(s)
import ast;ast.parse(s);print('Draft receiver parses; original archive safety, independent raw audit and preservation code retained')
