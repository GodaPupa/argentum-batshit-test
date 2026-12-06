from pathlib import Path
import ast
root=Path('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124');old=(root/'immutable_hosted_readback.py').read_text();s=old
# Prospective source and receiving identities remain visibly unset until the immutable source freeze.
values={'SOURCE':'PENDING_SOURCE','TREE':'PENDING_TREE','PINS_BLOB':'PENDING_PINS_BLOB','PINS_SHA':'PENDING_PINS_SHA','AUDIT_SHA':'PENDING_AUDIT_SHA','VERIFIER_SHA':'PENDING_VERIFIER_SHA','RECEIVER_SHA':'PENDING_RECEIVER_SHA','RECEIVER_BLOB':'PENDING_RECEIVER_BLOB','WORKFLOW_SHA':'PENDING_WORKFLOW_SHA','WORKFLOW_BLOB':'PENDING_WORKFLOW_BLOB','SOURCE_FREEZE_SHA':'PENDING_FREEZE_SHA','CHARTER_BLOB':'PENDING_AUTHORITY_BLOB','CHARTER_SHA':'PENDING_AUTHORITY_SHA'}
import re
for key,value in values.items():
 s,n=re.subn(r'^'+key+r"='[^']*'",key+"='"+value+"'",s,count=1,flags=re.M);assert n==1,key
s=s.replace("SOURCE_BASIS='82ec335573572edfd2a2e4d734d2f0d81801139f'","SOURCE_BASIS='9ae883029afe28e1969179b00343e2ebafc836e8'",1)
s=s.replace("CHARTER_COMMIT='bd1110a0fafcfe4039a432a9ad9e955166dbc523'","CHARTER_COMMIT='cc5d7b8db123ffb3ea66f9ad01f662ad38bd88c7'",1)
s=s.replace("DIRECTORY=NAMESPACE+'/RECEIVED_CI_01'","DIRECTORY=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/RECEIVED_CI_01'",1).replace("PLAN_DIRECTORY=NAMESPACE+'/CI_RECEIVE_PLAN_01'","PLAN_DIRECTORY=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/CI_RECEIVE_PLAN_01'",1)
s=s.replace("READBACK_PATH=NAMESPACE+'/immutable_hosted_readback.py'","READBACK_PATH=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/immutable_successor_readback.py'",1).replace("RECEIVER_PATH=NAMESPACE+'/receive_hosted.py'","RECEIVER_PATH=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/receive_successor.py'",1).replace("READINESS_PATH=NAMESPACE+'/hosted_runtime.py'","READINESS_PATH=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/hosted_runtime_successor.py'",1)
s=s.replace("rows('ordinary',dict(rows=19429,skips=43,failures=0))","rows('ordinary',dict(rows=19446,skips=43,failures=0))",1)
s=s.replace("for key in ('attempt','run_number'):exact_int(value[key],1,name+' '+key)","exact_int(value['attempt'],1,name+' attempt');exact_int(value['run_number'],2,name+' run number')",1)
s=s.replace("attempt_id=EPOCH+'/ci-01'","attempt_id=EPOCH+'/spell-face-ci-01'",1)
s=s.replace("exact_int(run['run_number'],1,'API run number')","exact_int(run['run_number'],2,'API run number')",1)
s=s.replace("run['source_bindings_verified']==378","run['source_bindings_verified']==381",1).replace("exact_int(event['host_requalification']['attempt'],1,'original hosted attempt')","exact_int(event['spell_face_successor']['attempt'],1,'successor hosted attempt')",1).replace("exact_int(event['qualification']['binding_count'],378,'original envelope binding count')","exact_int(event['qualification']['binding_count'],381,'successor envelope binding count')",1).replace("self.report['archived_frozen_bindings_verified']=378","self.report['archived_frozen_bindings_verified']=381",1)
a=s.index('    def source(self):');b=s.index('    def metadata(self):',a)
source='''    def source(self):
        need(self.text('rev-parse',SOURCE+'^{tree}')==TREE,'exact immutable successor tree')
        need(self.text('rev-parse',SOURCE+':'+RECORD+'/CANDIDATE_PINS.json')==PINS_BLOB,'exact successor pins blob')
        pins_bytes=self.raw(SOURCE,RECORD+'/CANDIDATE_PINS.json');need(sha(pins_bytes)==PINS_SHA,'exact successor pins bytes')
        pins=parse(pins_bytes);need(pins['candidate_index']=='02' and len(pins['bindings'])==381,'Candidate02 successor binding count')
        for path,pin in pins['bindings'].items():
            safe_name(path);content=self.raw(SOURCE,path)
            need(pin=={'sha256':sha(content),'bytes':len(content)},'immutable source binding '+path)
        for name,wanted in {'audit_reports.py':AUDIT_SHA,'verify_dispatch.py':VERIFIER_SHA,'qualify.py':QUALIFIER_SHA,'receive.py':ORIGINAL_RECEIVER_SHA}.items():
            need(sha(self.raw(SOURCE,RECORD+'/'+name))==wanted,'immutable source helper '+name)
        need(self.text('rev-parse',SOURCE+':'+RECORD+'/PROTOCOL.json')==PROTOCOL_BLOB,'frozen protocol blob')
        auth_path=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/AUTHORIZATION.json';authority=self.raw(CHARTER_COMMIT,auth_path)
        need(self.text('rev-parse',CHARTER_COMMIT+':'+auth_path)==CHARTER_BLOB and sha(authority)==CHARTER_SHA,'exact immutable successor authority')
        verifier_bytes=self.raw(SOURCE,RECORD+'/verify_dispatch.py')
        module=types.ModuleType('_manual_successor_immutable_verifier');module.__file__=str(self.args.repo/RECORD/'verify_dispatch.py')
        exec(compile(verifier_bytes,module.__file__,'exec'),module.__dict__);module.ROOT=self.args.repo
        module.verify_spell_face_source_draft(SOURCE);module.verify_host_successor(SOURCE_BASIS)
        self.verifier=module;self.pins=pins;self.pins_bytes=pins_bytes;self.charter_bytes=authority;self.charter=parse(authority)
        self.report['source_bindings_verified']=381;self.report['source_pins_sha256']=PINS_SHA
        return True

'''
s=s[:a]+source+s[b:]
a=s.index('    def topology(self):');b=s.index('    def provenance(self):',a)
topology='''    def topology(self):
        m=self.meta;first=m['first_parent'];validation=m['validation'];event=m['event'];ns=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01'
        current=parse(self.raw(first,NAMESPACE+'/CURRENT.json'));q=current['spell_face_successor']['source_freeze']
        for key in ('source','source_tree','candidate_index','candidate_pins_blob','validation','validation_tree','workflow_path','workflow_blob','workflow_sha256','run_number'):
            need(q[key]==m[key],'prospective metadata '+key)
        historical=parse(self.raw(HISTORICAL_CHECKPOINT,'experiments/manual-transmission/autonomy/CURRENT.json'))
        grant=historical['surge_bushwhacker_production_authorization']
        self.expected_envelope=dict(event=event,first_parent=first,validation=validation,source=SOURCE,qualification=q,grant=grant,
            run=str(m['run_id']),job_id=m['job_id'],attempt=1,local_execution=False,
            spell_face_successor=dict(recovery_id=EPOCH,branch=BRANCH,attempt=1,attempt_id=EPOCH+'/spell-face-ci-01',candidate_index='02'))
        self.verifier.verify_spell_face_authority_draft(self.expected_envelope)
        need(self.raw(first,ns+'/AUTHORIZATION.json')==self.charter_bytes,'immutable successor authority')
        need(self.text('rev-parse',event+':'+WORKFLOW)==WORKFLOW_BLOB and q['workflow_sha256']==WORKFLOW_SHA,'frozen workflow identity')
        need(sha(self.raw(first,ns+'/SOURCE_FREEZE_SUCCESSOR.json'))==SOURCE_FREEZE_SHA,'frozen successor source record')
        receiver=self.raw(first,RECEIVER_PATH);need(sha(receiver)==RECEIVER_SHA and self.text('rev-parse',first+':'+RECEIVER_PATH)==RECEIVER_BLOB,'immutable receiver')
        self.readiness_helper=self.raw(first,READINESS_PATH)
        self.readiness_contract_bytes=self.raw(first,ns+'/READINESS_CONTRACT_SUCCESSOR.json')
        self.readiness_contract=parse(self.readiness_contract_bytes)
        need(sha(self.readiness_helper)==q['readiness_helper_sha256'] and sha(self.readiness_contract_bytes)==q['readiness_contract_sha256'],'immutable readiness procedure')
        need(self.raw(first,READBACK_PATH)==Path(__file__).read_bytes() and sha(self.raw(first,READBACK_PATH))==q['readback_sha256'],'exact pre-activation readback')
        self.q=q;self.grant=grant;self.report['topology']={'source':SOURCE,'validation':validation,'carrier':first,'event':event,'local_pass':False}
        return True

'''
s=s[:a]+topology+s[b:]
# The transport schema is separate from historical counters and may be filled only from actual observations.
a=s.index('    def provenance(self):');b=s.index('    def api(self):',a)
provenance='''    def provenance(self):
        value=parse(self.file('RECEIVING_PROVENANCE.json'));need(value['schema']=='manual-transmission/spell-face-receiving-provenance/v1','successor provenance schema')
        claim=value['download_reservation'];commit=oid(claim['commit'],'successor download claim commit')
        self.ancestor(self.meta['event'],commit,'download claim follows hosted event');self.ancestor(commit,self.args.receipt_commit,'download claim precedes receipt')
        need(not self.tree(commit,DIRECTORY),'successor receipt absent before transport')
        records={'EXPECTED.json':value['expected']};need(set(value['api_observations'])==set(API_FILES),'complete provider observations')
        records.update({filename:value['api_observations'][name] for name,filename in API_FILES.items()})
        for filename,binding in records.items():
            need(set(binding)=={'commit','path','sha256'} and binding['commit']==commit and binding['path']==PLAN_DIRECTORY+'/'+filename,'independent pretransport record '+filename)
            data=self.raw(commit,binding['path']);need(hash_string(binding['sha256']) and sha(data)==binding['sha256'] and data==self.file(filename),'unchanged observation '+filename)
        need(claim['current_path']==NAMESPACE+'/CURRENT.json','download claim ledger path')
        ledger_bytes=self.raw(commit,claim['current_path']);need(sha(ledger_bytes)==claim['current_sha256'],'download claim ledger hash')
        claim_current=parse(ledger_bytes);prior=parse(self.raw('8ba711c0395fedc59be5aff50c6034b3314a665c',NAMESPACE+'/CURRENT.json'))
        need(claim_current['attempts']==prior['attempts'] and claim_current['artifact_recovery_01']==prior['artifact_recovery_01'],'historical counters and unknown receiving unchanged')
        need(claim_current['owner']==claim_current['lease']['owner']==OWNER and claim_current['lease']['sole_source_writer'] is True and claim_current['lease']['scheduled_executor_enabled'] is False and claim_current['lease']['writable_ref']==REF,'sole writer pretransport')
        successor=claim_current['spell_face_successor'];need(successor['source_freeze']==self.q and claim_current['admitted'] is False,'pretransport freeze and admission boundary')
        transport=successor['receiving'];need(transport['state']=='DOWNLOAD_RESERVED','durable successor download reservation')
        for key,value in (('download_reservations',1),('download_invocations',0),('download_completed',0),('receiving_invocations',0)):
            exact_int(transport[key],value,'pretransport '+key)
        for key in ('run_id','job_id','artifact_id','artifact_digest','artifact_size'):
            need(transport[key]==self.meta[key] and claim[key]==self.meta[key],'exact reserved provider artifact '+key)
        self.claim_runtime_counts=runtime_counter_observation({'attempts':transport['runtime_counts'],'runtime_counts_pending_original_artifact':transport['runtime_counts_pending_original_artifact']},allow_pending=True)
        receiver=value['receiver'];need(receiver==dict(commit=self.meta['first_parent'],path=RECEIVER_PATH,blob=RECEIVER_BLOB,sha256=RECEIVER_SHA),'exact frozen receiver provenance')
        changes=self.text('diff','--name-only',self.meta['event'],commit).splitlines();need(all(path.startswith(NAMESPACE+'/') for path in changes),'pretransport namespace only')
        changes=self.text('diff','--name-only',commit,self.args.receipt_commit).splitlines();need(all(path.startswith(NAMESPACE+'/') for path in changes),'receipt namespace only')
        published=parse(self.raw(self.args.receipt_commit,NAMESPACE+'/CURRENT.json'));need(published['attempts']==prior['attempts'] and published['artifact_recovery_01']==prior['artifact_recovery_01'],'historical counters remain preserved after receipt')
        ps=published['spell_face_successor'];pt=ps['receiving'];need(ps['source_freeze']==self.q and published['admitted'] is False,'published exact freeze and pre-admission')
        for key,value in (('download_reservations',1),('download_invocations',1),('download_completed',1),('receiving_invocations',1)):
            exact_int(pt[key],value,'published successor transport '+key)
        for key in ('run_id','job_id','artifact_id','artifact_digest','artifact_size'):need(pt[key]==self.meta[key],'published artifact identity '+key)
        self.published_runtime_counts=runtime_counter_observation({'attempts':pt['runtime_counts'],'runtime_counts_pending_original_artifact':pt['runtime_counts_pending_original_artifact']},allow_pending=False)
        self.report['pretransport_provenance']={'claim_commit':commit,'expected_sha256':sha(self.file('EXPECTED.json')),'receiver_sha256':RECEIVER_SHA,'successor_download_invocations':1,'successor_receiving_invocations':1}
        return True

'''
s=s[:a]+provenance+s[b:]
s=s.replace('Immutable original hosted','DRAFT immutable successor hosted',1)
ast.parse(s);out=root/'SPELL_FACE_SUCCESSOR_01'/'immutable_successor_readback_DRAFT.py';out.write_text(s);print('Draft successor immutable readback parses; original ZIP, manifest, provider and raw-audit methods retained')
