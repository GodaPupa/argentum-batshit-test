#!/usr/bin/env python3
"""Read back the one published original Manual hosted requalification artifact.

Read-only Git objects plus a final ls-remote; no fetch, artifact download,
receiver/qualifier invocation, build, source checkout, publication or admission.
The original ZIP is reconstructed unchanged in temporary scratch. Only the
immutable S3 auditor is executed, against safely staged original evidence and
audit dependencies read from immutable S3. Its exact result must equal the
original receiver result and qualification/AUDIT.json.

Required publication directory: N/RECEIVED_CI_01. Required files: ARCHIVE_PARTS,
RECEIPT, HOSTED_RECEIPT, META, EXPECTED, GITHUB_RUN, GITHUB_JOB, GITHUB_ARTIFACT, and
RECEIVING_PROVENANCE (all .json), plus the original.partNNNN.b64 files.
EXPECTED and the three full REST-shaped observations must already be pinned at
one pre-transport claim commit D under N/CI_RECEIVE_PLAN_01. Provenance follows
manual-transmission/hosted-ci-receiving-provenance/v1, including the original C
receiver and D's CURRENT/tuple. These files are outside the untouched ZIP.

CLI:
  python immutable_hosted_readback.py --repo CARRIER --receipt-commit FULL_SHA \
    --directory N/RECEIVED_CI_01 --expected-live-head FULL_SHA \
    --output-json /scratch/ci-readback.json

Exit zero requires a complete successful original CI pass readback. Failure
still writes a report retaining completed original-byte/integrity checks; it
never converts preserved failure into admission. Missing Git objects must be
explicitly hydrated by root separately, preserving this first readback result.
The helper itself must be frozen in C at N/immutable_hosted_readback.py before CI.
"""
from pathlib import Path
import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import types
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter

OLD_SOURCE='dd29030c432e91018c88e693823a7bb46684d224'
BASELINE='bc12e943a587dd3d54175dc6d616b8e6101f205d'
SOURCE=TREE=PINS_BLOB=PINS_SHA=SOURCE_FREEZE_SHA=None
SOURCE_BASIS='9ae883029afe28e1969179b00343e2ebafc836e8'
AUDIT_SHA='f48978c55cab18803d291422e48c8cc52e69c5bc8341cf5d3cba3021880ce8da'
VERIFIER_SHA='b0f77f273f2dc1abba4216b675d8b611449394915566181068873c52835d82d9'
QUALIFIER_SHA='ac04c813d78d83c0b1e7f4b1d48adac960cca1b7dcef01f62370e84e3bc812a4'
ORIGINAL_RECEIVER_SHA='00be55d69206bae346f602c3a633a2056fe77de59c3e0691e689001bc101fbd6'
CHARTER_COMMIT='cc5d7b8db123ffb3ea66f9ad01f662ad38bd88c7'
CHARTER_BLOB='eea2a48512631b07b743bf3679057b15bba458df'
CHARTER_SHA='072ac61f266723f3fc1c13f2681bba4f439cce1b0c761c63c9c5aed476d89f4e'
PROTOCOL_BLOB='a2c26c3b31834a7182bbe0b3a6ceb83922443cd4'
HISTORICAL_CHECKPOINT='62b95ee8f854cb9a29830832c287106ad8baaac4'
PRIOR_CHECKPOINT='618f562154ff10a9da082a144d43c2011703d2e0'
PRIOR_NAMESPACE='experiments/manual-transmission/autonomy/clean-room-recovery-20261124'
CLOSED_NAMESPACE=PRIOR_NAMESPACE+'/lint-followup-20261124'
NAMESPACE=CLOSED_NAMESPACE+'/host-requalification-20261124'
CLOSED_CHECKPOINT='a6dd2a6d84a9b046a7f77ac426c5dcbe9bb47b76'
S1='2059afe031fb33dbe43a4741a3ca25ed9a2fabd9'
S2_TREE='923ec79e1c867eedf35b408153bf60988fbd26b6'
RECORD='experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
POST=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01/POST_FAILURE_CORRECTION_20261228'
CONTROL_DIR=POST+'/CONTROL_V3_DRAFT'
DIRECTORY=POST+'/RECEIVED_CI_01'
PLAN_DIRECTORY=POST+'/CI_RECEIVE_PLAN_01'
REPOSITORY='GodaPupa/argentum-batshit-test'
BRANCH='manual-transmission/clean-room-recovery-20261124'
REF='refs/heads/'+BRANCH
EPOCH='manual-host-requalification-20261124-01'
OWNER='manual-host-requalification-foreground-20261124'
WORKFLOW='.github/workflows/manual-candidate02-postfailure-20261228.yml'
ARTIFACT_PREFIX='manual-candidate02-postfailure-20261228-'
READBACK_PATH=CONTROL_DIR+'/immutable_readback_v3.py'
RECEIVER_PATH=CONTROL_DIR+'/receive_v3.py'
READINESS_PATH=CONTROL_DIR+'/hosted_runtime_v3.py'
CHUNK=450000
PASS='RAW_AUDIT_PASS_READBACK_PENDING'
FAIL='FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED'
QUALIFICATION_PASS='ALL_LOCAL_GATES_PASS_ORIGINAL_RECEIVING_REQUIRED'
BASE_FREEZE_KEYS={'source','source_tree','source_basis','candidate_index','binding_count','candidate_pins_blob','receiving_ledger_sha256'}
CI_FREEZE_KEYS={'validation','validation_tree','workflow_path','workflow_blob','workflow_sha256',
                'source_freeze_sha256','run_number','control_files',
                'readiness_contract_sha256','readiness_helper_sha256'}
META_KEYS=('repository','branch','epoch','candidate_index','event','source','source_tree','validation',
           'validation_tree','workflow_blob','workflow_sha256','protocol_blob','candidate_pins_blob',
           'run_id','job_id','artifact_id','artifact_name','artifact_digest','artifact_size','attempt',
           'run_number','status','job_status','conclusion','job_conclusion','already_received',
           'fresh_reconciliation','sole_writer','automation_disabled','first_parent','workflow_path',
           'recovery_id','charter_commit','charter_blob','charter_sha256','lane','attempt_id','prior_receipt_count',
           'selected_plan','execution_environment','local_pass')
API_FILES={'run':'GITHUB_RUN.json','job':'GITHUB_JOB.json','artifact':'GITHUB_ARTIFACT.json'}
RUNTIME_COUNTER_KEYS={'readiness_started':'readiness_sequences_started',
                      'readiness_completed':'readiness_sequences_completed',
                      'qualification_started':'qualification_starts',
                      'qualification_completed':'qualification_completed'}
CORE_FILES={'ARCHIVE_PARTS.json','HOSTED_RECEIPT.json','RECEIPT.json','META.json','EXPECTED.json','RECEIVING_PROVENANCE.json',*API_FILES.values()}
AUDIT_INPUTS=(RECORD+'/audit_reports.py',RECORD+'/TEST_MATRIX.json',RECORD+'/COMPILE_WITNESSES.json',
              RECORD+'/ACCEPTED_INVENTORY.json.gz.b64',
              'experiments/manual-transmission/research/reckless-own-prior-spell-diagnostic-proposal-20261106/PROTOCOL.json',
              'experiments/manual-transmission/research/final-compatibility-inventory-r1-20261027/CLIENT64_CONTRACT.json')


def need(condition,message):
    if not condition:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def exact_int(value,expected,label):
    need(type(value) is int and value==expected,label)


def runtime_counter_observation(current,allow_pending):
    """Null means unobserved before transport, never zero and never a budget refund."""
    pending=current.get('runtime_counts_pending_original_artifact',False)
    need(type(pending) is bool,'runtime count pending marker must be boolean')
    if not allow_pending:
        need(current.get('runtime_counts_pending_original_artifact') is False,'published runtime counts must be resolved from original artifact')
    counts={}
    for key in RUNTIME_COUNTER_KEYS:
        value=current['attempts'][key]
        if value is None:
            need(allow_pending and pending is True,'unknown runtime count requires explicit pretransport pending marker: '+key)
        else:
            need(type(value) is int and value in (0,1),'strict bounded runtime count: '+key)
        counts[key]=value
    for started,completed in (('readiness_started','readiness_completed'),('qualification_started','qualification_completed')):
        if counts[started] is not None and counts[completed] is not None:
            need(counts[completed]<=counts[started],'runtime completion cannot precede start: '+completed)
    return counts


def reconcile_runtime_counters(claim,published,run):
    actual={}
    for current_key,run_key in RUNTIME_COUNTER_KEYS.items():
        value=run[run_key]
        need(type(value) is int and value in (0,1),'original runtime strict bounded counter '+run_key)
        actual[current_key]=value
        exact_int(published[current_key],value,'published count equals original HOSTED_RUN: '+current_key)
        if claim[current_key] is not None:
            exact_int(claim[current_key],value,'known pretransport count equals original HOSTED_RUN: '+current_key)
    return actual


def oid(value,label):
    need(isinstance(value,str) and re.fullmatch(r'[0-9a-f]{40}',value) is not None,'full immutable Git ID required: '+label)
    return value


def hash_string(value):return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None


def safe_name(name):
    need(isinstance(name,str) and name,'empty/non-string relative path')
    need(not any(ord(c)<32 or ord(c)==127 for c in name),'control character in relative path')
    need('\\' not in name and ':' not in name and all(part not in ('','.','..') for part in name.split('/')),'unsafe relative path')
    return name


def parse(data):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'duplicate JSON key: '+key);result[key]=value
        return result
    return json.loads(data.decode('utf-8'),object_pairs_hook=pairs,
                      parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON number')))


def manifest_map(data):
    value=parse(data);need(isinstance(value,dict),'manifest must be a mapping')
    for name,digest in value.items():safe_name(name);need(hash_string(digest),'invalid manifest digest: '+name)
    return value


def audit_counts(value):
    mutants={'M01-surge-price':5,'M02-red-payment':20,'M03-paid-guard':32,'M04-other-filter':32,
             'M05-controller-filter':32,'M06-toughness':32,'M07-granted-haste':32,'M08-duration':32,
             'M09-intrinsic-haste':32,'M10-entity-only-exclusion':10,'M11-exclude-none':10,
             'M12-followed-origin':10,'M13-missing-choice':32,'M14-copy-choice':20}
    need(isinstance(value,dict) and set(value)==set(mutants)|{'normal','restored','cards','ordinary','client'},'exact raw audit gate set')
    def rows(name,wanted):
        observed=value[name];need(isinstance(observed,dict) and set(observed)==set(wanted),'raw audit fields: '+name)
        for key,number in wanted.items():exact_int(observed[key],number,'raw audit count: '+name+'/'+key)
    for name in ('normal','restored'):rows(name,dict(rows=67,skips=0,failures=0))
    rows('cards',dict(rows=401,skips=0,failures=0))
    rows('ordinary',dict(rows=19447,skips=43,failures=0))
    for name,count in mutants.items():rows(name,dict(rows=count,executed=2,skips=count-2,failures=1))
    client=value['client'];need(isinstance(client,dict) and set(client)=={'focused','full','typecheck'},'client audit fields')
    exact_int(client['focused'],70,'focused client count')
    need(type(client['full']) is int and client['full']>=70 and client['typecheck'] is True,'full client/typecheck audit')


class Reader:
    def __init__(self,args):
        self.args=args
        self.env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1')
        self.cache={}
        self.report={'schema':'manual-transmission/immutable-ci-readback/v1',
                     'readback_program_sha256':sha(Path(__file__).read_bytes()),
                     'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                     'receipt_commit':args.receipt_commit,'directory':args.directory,
                     'expected_live_head':args.expected_live_head,'source':SOURCE,'source_tree':TREE,
                     'repository':REPOSITORY,'branch':BRANCH,'recovery_id':EPOCH,'checks':{},
                     'artifact_downloads':0,'receiver_invocations':0,'qualification_invocations':0,
                     'builds_or_tests_invoked':0,'source_verifier_invocations':0,'read_only_auditor_invocations':0,
                     'ci_activations':0,'execution_environment':'github_hosted','local_pass':False,'selected_plan':'B_HOSTED_ONCE','admitted':False,'phase2_games':0,'phase2_seeds':0}

    def git(self,*arguments):
        result=subprocess.run(['git','--no-replace-objects','--no-lazy-fetch','-C',str(self.args.repo),*arguments],
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=self.env,timeout=60)
        need(result.returncode==0,'read-only Git operation failed (exit '+str(result.returncode)+')')
        return result.stdout

    def raw(self,commit,path):
        oid(commit,'raw commit');safe_name(path)
        return self.git('show','--no-ext-diff','--no-textconv',commit+':'+path)

    def text(self,*arguments):return self.git(*arguments).decode().strip()

    def ancestor(self,parent,child,label):
        oid(parent,label+' ancestor');oid(child,label+' descendant')
        need(self.text('merge-base','--is-ancestor',parent,child)=='',label)

    def file(self,name):
        safe_name(name)
        if name not in self.cache:self.cache[name]=self.raw(self.args.receipt_commit,self.args.directory+'/'+name)
        return self.cache[name]

    def tree(self,commit,directory):
        oid(commit,'tree commit');safe_name(directory)
        result={}
        for item in self.git('ls-tree','-rz','--full-tree',commit,'--',directory).split(b'\0'):
            if not item:continue
            header,path=item.split(b'\t',1);mode,kind,blob=header.decode().split(' ');path=path.decode()
            need(path.startswith(directory+'/'),'Git subtree escaped required prefix')
            relative=safe_name(path[len(directory)+1:])
            need(relative not in result and kind=='blob' and mode in ('100644','100755'),'nonregular/duplicate publication member')
            result[relative]={'mode':mode,'blob':oid(blob,'publication blob')}
        return result

    def stage(self,name,action):
        try:
            result=action();self.report['checks'][name]={'state':'PASS'};return result
        except Exception as exc:
            self.report['checks'][name]={'state':'FAIL','error':str(exc)};return None

    def publication(self):
        need(self.text('cat-file','-t',self.args.receipt_commit)=='commit','receipt object must be a commit')
        members=self.tree(self.args.receipt_commit,self.args.directory)
        need(CORE_FILES<=set(members),'missing original receiving publication records')
        self.publication_members=members
        self.report['publication_files']=len(members)
        return True

    def source(self):
        need(self.text('rev-parse',SOURCE+'^{tree}')==TREE,'exact immutable successor tree')
        need(self.text('rev-parse',SOURCE+':'+RECORD+'/CANDIDATE_PINS.json')==PINS_BLOB,'exact successor pins blob')
        pins_bytes=self.raw(SOURCE,RECORD+'/CANDIDATE_PINS.json');need(sha(pins_bytes)==PINS_SHA,'exact successor pins bytes')
        pins=parse(pins_bytes);need(pins['candidate_index']=='02' and len(pins['bindings'])==382,'Candidate02 successor binding count')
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
        module.verify_m14_successor(module.LINT_PREDECESSOR)
        module.verify_lint_successor(module.HOST_PREDECESSOR)
        module.verify_host_successor(SOURCE_BASIS)
        module.verify_spell_face_source_draft(OLD_SOURCE)
        self.report['source_verifier_invocations']=4
        self.verifier=module;self.pins=pins;self.pins_bytes=pins_bytes;self.charter_bytes=authority;self.charter=parse(authority)
        self.report['source_bindings_verified']=382;self.report['source_pins_sha256']=PINS_SHA
        return True

    def metadata(self):
        meta=parse(self.file('META.json'));expected=parse(self.file('EXPECTED.json'))
        for name,value in [('META',meta),('EXPECTED',expected)]:
            need(isinstance(value,dict) and set(value)==set(META_KEYS),name+' exact41 metadata fields')
            for key in ('run_id','job_id','artifact_id','artifact_size'):
                need(type(value[key]) is int and value[key]>0,name+' positive integer '+key)
            exact_int(value['attempt'],1,name+' attempt');exact_int(value['run_number'],1,name+' run number')
            exact_int(value['prior_receipt_count'],0,name+' prior receipt count')
            for key in ('event','first_parent','source','source_tree','validation','validation_tree','workflow_blob','protocol_blob','candidate_pins_blob','charter_commit','charter_blob'):oid(value[key],key)
            need(re.fullmatch(r'sha256:[0-9a-f]{64}',value['artifact_digest']) is not None,name+' API artifact digest')
            for key in ('workflow_sha256','charter_sha256'):need(hash_string(value[key]),name+' SHA256 '+key)
            for key in ('fresh_reconciliation','sole_writer','automation_disabled'):need(value[key] is True,name+' fresh receiving gate '+key)
            need(value['already_received'] is False,name+' no prior original receipt')
            for key in ('status','job_status'):need(value[key]=='completed',name+' terminal '+key)
        need(meta==expected,'transport metadata differs from independently frozen expectation')
        fixed=dict(repository=REPOSITORY,branch=BRANCH,epoch=EPOCH,candidate_index='02',source=SOURCE,source_tree=TREE,
                   candidate_pins_blob=PINS_BLOB,protocol_blob=PROTOCOL_BLOB,workflow_path=WORKFLOW,
                   recovery_id=EPOCH,
                   charter_commit=CHARTER_COMMIT,charter_blob=CHARTER_BLOB,charter_sha256=CHARTER_SHA,
                   lane='ci',attempt_id=EPOCH+'/post-failure-ci-20261228-01',selected_plan='B_HOSTED_ONCE',execution_environment='github_hosted',local_pass=False)
        need(all(meta[key]==value for key,value in fixed.items()) and meta['local_pass'] is False and expected['local_pass'] is False,'exact frozen hosted-only metadata')
        need(meta['artifact_name']==ARTIFACT_PREFIX+str(meta['run_id']),'exact actual run artifact name')
        self.meta=meta;self.expected=expected
        self.report['metadata']={key:meta[key] for key in ('event','first_parent','validation','run_id','job_id','artifact_id','artifact_name','artifact_digest','artifact_size','conclusion','job_conclusion')}
        self.report['metadata_file_sha256']={name:sha(self.file(name)) for name in ['META.json','EXPECTED.json',*API_FILES.values(),'RECEIVING_PROVENANCE.json']}
        return True

    def topology(self):
        m=self.meta;first=m['first_parent'];validation=m['validation'];event=m['event'];ns=NAMESPACE+'/SPELL_FACE_SUCCESSOR_01'
        current=parse(self.raw(first,NAMESPACE+'/CURRENT.json'));q=current['post_failure_qualification_20261228']['source_freeze']
        for key in ('source','source_tree','candidate_index','candidate_pins_blob','validation','validation_tree','workflow_path','workflow_blob','workflow_sha256','run_number'):
            need(q[key]==m[key],'prospective metadata '+key)
        historical=parse(self.raw(HISTORICAL_CHECKPOINT,'experiments/manual-transmission/autonomy/CURRENT.json'))
        grant=historical['surge_bushwhacker_production_authorization']
        self.expected_envelope=dict(event=event,first_parent=first,validation=validation,source=SOURCE,qualification=q,grant=grant,
            run=str(m['run_id']),job_id=m['job_id'],attempt=1,local_execution=False,
            post_failure_qualification=dict(recovery_id=EPOCH,branch=BRANCH,attempt=1,attempt_id=EPOCH+'/post-failure-ci-20261228-01',candidate_index='02'))
        import sys
        authority_bytes=self.raw(first,CONTROL_DIR+'/authority_v3.py'); verifier_bytes=self.raw(first,CONTROL_DIR+'/verify_dispatch_v3.py')
        need(sha(authority_bytes)==q['control_files']['authority_v3.py']['sha256'] and sha(verifier_bytes)==q['control_files']['verify_dispatch_v3.py']['sha256'],'exact versioned verifier bytes')
        authority=types.ModuleType('authority_v3'); authority.__file__=str(self.args.repo/CONTROL_DIR/'authority_v3.py');sys.modules[authority.__name__]=authority
        exec(compile(authority_bytes,authority.__file__,'exec'),authority.__dict__)
        versioned=types.ModuleType('_manual_immutable_v2_verifier');versioned.__file__=str(self.args.repo/CONTROL_DIR/'verify_dispatch_v3.py');sys.modules[versioned.__name__]=versioned
        exec(compile(verifier_bytes,versioned.__file__,'exec'),versioned.__dict__)
        versioned.ROOT=self.args.repo;versioned.raw=self.raw;versioned.git=self.text
        versioned.validate_authority(versioned,self.expected_envelope)
        need(self.raw(first,ns+'/AUTHORIZATION.json')==self.charter_bytes,'immutable successor authority')
        need(self.text('rev-parse',event+':'+WORKFLOW)==q['workflow_blob'] and m['workflow_sha256']==q['workflow_sha256'],'frozen workflow identity')
        need(sha(self.raw(first,POST+'/SOURCE_FREEZE_V3.json'))==SOURCE_FREEZE_SHA,'frozen successor source record')
        receiver=self.raw(first,RECEIVER_PATH);need(sha(receiver)==q['control_files']['receive_v3.py']['sha256'] and self.text('rev-parse',first+':'+RECEIVER_PATH)==q['control_files']['receive_v3.py']['blob'],'immutable receiver')
        self.readiness_helper=self.raw(first,READINESS_PATH)
        self.readiness_contract_bytes=self.raw(first,CONTROL_DIR+'/READINESS_CONTRACT_V3.json')
        self.readiness_contract=parse(self.readiness_contract_bytes)
        need(sha(self.readiness_helper)==q['readiness_helper_sha256'] and sha(self.readiness_contract_bytes)==q['readiness_contract_sha256'],'immutable readiness procedure')
        need(self.raw(first,READBACK_PATH)==Path(__file__).read_bytes() and sha(self.raw(first,READBACK_PATH))==q['control_files']['immutable_readback_v3.py']['sha256'],'exact pre-activation readback')
        self.q=q;self.grant=grant;self.report['topology']={'source':SOURCE,'validation':validation,'carrier':first,'event':event,'local_pass':False}
        return True

    def provenance(self):
        value=parse(self.file('RECEIVING_PROVENANCE.json'))
        need(value['schema']=='manual-transmission/spell-face-receiving-provenance/v1','successor provenance schema')
        claim=value['download_reservation'];commit=oid(claim['commit'],'download claim')
        self.ancestor(self.meta['event'],commit,'download follows hosted event')
        self.ancestor(commit,self.args.receipt_commit,'download claim precedes receipt')
        need(not self.tree(commit,DIRECTORY),'original receipt absent before transport')
        records={'EXPECTED.json':value['expected']}
        need(set(value['api_observations'])==set(API_FILES),'complete provider observations')
        records.update({filename:value['api_observations'][name] for name,filename in API_FILES.items()})
        for filename,binding in records.items():
            need(set(binding)=={'commit','path','sha256'} and binding['commit']==commit and
                 binding['path']==PLAN_DIRECTORY+'/'+filename,'independent pretransport record '+filename)
            data=self.raw(commit,binding['path'])
            need(hash_string(binding['sha256']) and sha(data)==binding['sha256'] and
                 data==self.file(filename),'unchanged provider observation '+filename)
        need(claim['current_path']==NAMESPACE+'/CURRENT.json','download claim ledger path')
        ledger_bytes=self.raw(commit,claim['current_path'])
        need(sha(ledger_bytes)==claim['current_sha256'],'download claim ledger hash')
        claim_current=parse(ledger_bytes);prior=parse(self.raw(BASELINE,NAMESPACE+'/CURRENT.json'))
        for key in set(prior)-{'updated_utc'}:
            need(claim_current[key]==prior[key],'prior accounting preserved before transport '+key)
        need(claim_current['owner']==claim_current['lease']['owner']==OWNER and
             claim_current['lease']['sole_source_writer'] is True and
             claim_current['lease']['scheduled_executor_enabled'] is False and
             claim_current['lease']['writable_ref']==REF and claim_current['admitted'] is False,
             'sole writer and no admission before transport')
        successor=claim_current['post_failure_qualification_20261228']
        need(successor['state']=='ARTIFACT_DOWNLOAD_RESERVED' and successor['source_freeze']==self.q and
             successor['hosted_activations']==1 and successor['qualification_starts'] is None,
             'one new activation and pretransport freeze')
        transport=successor['receiving']
        need(transport['state']=='DOWNLOAD_RESERVED' and
             transport['source_freeze_sha256']==self.q['source_freeze_sha256'],'download reservation')
        for key,count in (('download_reservations',1),('download_invocations',0),
                          ('download_completed',0),('receiving_invocations',0)):
            exact_int(transport[key],count,'pretransport '+key)
        for key in ('run_id','job_id','artifact_id','artifact_digest','artifact_size'):
            need(transport[key]==self.meta[key] and claim[key]==self.meta[key],'reserved artifact '+key)
        self.claim_runtime_counts=runtime_counter_observation(
            {'attempts':transport['runtime_counts'],
             'runtime_counts_pending_original_artifact':transport['runtime_counts_pending_original_artifact']},True)
        receiver=value['receiver']
        need(receiver==dict(commit=self.meta['first_parent'],path=RECEIVER_PATH,
             blob=self.q['control_files']['receive_v3.py']['blob'],
             sha256=self.q['control_files']['receive_v3.py']['sha256']),'frozen receiver provenance')
        need(all(path.startswith(NAMESPACE+'/') for path in
             self.text('diff','--name-only',self.meta['event'],commit).splitlines()),'claim namespace only')
        need(all(path.startswith(NAMESPACE+'/') for path in
             self.text('diff','--name-only',commit,self.args.receipt_commit).splitlines()),'receipt namespace only')
        published=parse(self.raw(self.args.receipt_commit,NAMESPACE+'/CURRENT.json'))
        for key in set(prior)-{'updated_utc'}:
            need(published[key]==prior[key],'prior accounting preserved after receipt '+key)
        ps=published['post_failure_qualification_20261228'];pt=ps['receiving']
        need(ps['state']=='RECEIPT_PUBLISHED_READBACK_PENDING' and
             ps['source_freeze']==self.q and published['admitted'] is False and
             pt['state']=='RECEIPT_PUBLISHED' and
             pt['source_freeze_sha256']==self.q['source_freeze_sha256'],'exact published receipt freeze')
        exact_int(ps['qualification_starts'],pt['runtime_counts']['qualification_started'],'published starts')
        exact_int(ps['qualification_completions'],pt['runtime_counts']['qualification_completed'],'published completions')
        for key,count in (('download_reservations',1),('download_invocations',1),
                          ('download_completed',1),('receiving_invocations',1)):
            exact_int(pt[key],count,'published transport '+key)
        for key in ('run_id','job_id','artifact_id','artifact_digest','artifact_size'):
            need(pt[key]==self.meta[key],'published artifact '+key)
        self.published_runtime_counts=runtime_counter_observation(
            {'attempts':pt['runtime_counts'],
             'runtime_counts_pending_original_artifact':pt['runtime_counts_pending_original_artifact']},False)
        self.report['pretransport_provenance']={'claim_commit':commit,
            'expected_sha256':sha(self.file('EXPECTED.json')),
            'receiver_sha256':self.q['control_files']['receive_v3.py']['sha256'],
            'successor_download_invocations':1,'successor_receiving_invocations':1}
        return True

    def api(self):
        run=parse(self.file(API_FILES['run']));job=parse(self.file(API_FILES['job']));artifact=parse(self.file(API_FILES['artifact']));m=self.meta
        exact_int(run['id'],m['run_id'],'API actual run ID');exact_int(run['run_attempt'],1,'API run attempt');exact_int(run['run_number'],1,'API run number')
        need(run['repository']['full_name']==REPOSITORY and run['head_branch']==BRANCH and run['head_sha']==m['event'],'API run repository/branch/event')
        need(run['event']=='push' and run['path']==WORKFLOW and run['status']==m['status'] and run['conclusion']==m['conclusion'],'API actual workflow run and conclusion')
        exact_int(job['id'],m['job_id'],'API actual job ID');exact_int(job['run_id'],m['run_id'],'API job belongs to actual run')
        need(job['head_sha']==m['event'] and job['name']=='verify' and job['status']==m['job_status'] and job['conclusion']==m['job_conclusion'],'API actual verify job/event/conclusion')
        need(isinstance(job.get('labels'),list) and 'ubuntu-24.04' in job['labels'] and 'self-hosted' not in job['labels'],'API standard Ubuntu24.04 hosted runner labels')
        # Some REST versions omit these redundant fields; run_id + head_sha tie
        # the job to the exact run whose branch and sole attempt are mandatory.
        if 'run_attempt' in job:exact_int(job['run_attempt'],1,'API job attempt when supplied')
        if 'head_branch' in job:need(job['head_branch']==BRANCH,'API job branch when supplied')
        exact_int(artifact['id'],m['artifact_id'],'API actual artifact ID')
        exact_int(artifact['size_in_bytes'],m['artifact_size'],'API original artifact byte size')
        need(artifact['name']==m['artifact_name'] and artifact['digest']==m['artifact_digest'] and artifact['expired'] is False,'API original artifact name/digest/availability')
        workflow_run=artifact['workflow_run'];exact_int(workflow_run['id'],m['run_id'],'API artifact belongs to actual run')
        need(workflow_run['head_sha']==m['event'] and workflow_run['head_branch']==BRANCH,'API original artifact event/branch')
        if 'repository_id' in workflow_run:exact_int(workflow_run['repository_id'],run['repository']['id'],'API artifact repository ID')
        self.report['api_identity_verified']={'run_id':m['run_id'],'job_id':m['job_id'],'artifact_id':m['artifact_id'],
                                             'artifact_digest':m['artifact_digest'],'artifact_bytes':m['artifact_size'],
                                             'new_api_requests':0,'observation_fields_match_metadata':True,
                                             'independent_pretransport_binding_verified':self.report['checks'].get('pretransport_independent_provenance',{}).get('state')=='PASS'}
        return True

    def index(self):
        data=self.file('ARCHIVE_PARTS.json');value=parse(data)
        need(isinstance(value,dict) and set(value)=={'bytes','sha256','parts'},'exact archive part index fields')
        need(type(value['bytes']) is int and value['bytes']>0 and hash_string(value['sha256']),'archive positive size and SHA256')
        need(isinstance(value['parts'],list) and len(value['parts'])==(value['bytes']+CHUNK-1)//CHUNK,'exact original part count')
        for number,item in enumerate(value['parts']):
            need(isinstance(item,dict) and set(item)=={'file','bytes','sha256'},'exact part record fields')
            need(item['file']==f'original.part{number:04d}.b64','canonical ordered original part name')
            exact_int(item['bytes'],min(CHUNK,value['bytes']-number*CHUNK),'decoded original part size')
            need(hash_string(item['sha256']),'decoded original part SHA256')
        published={name for name in self.publication_members if re.fullmatch(r'original\.part[0-9]+\.b64',name)}
        need(published=={item['file'] for item in value['parts']},'exact published original part set')
        self.report['parts_index_sha256']=sha(data)
        return value

    def assemble(self,index,archive):
        combined=hashlib.sha256();total=0;parts=[]
        with archive.open('xb') as output:
            for item in index['parts']:
                encoded=self.raw(self.args.receipt_commit,self.args.directory+'/'+item['file']);need(encoded.endswith(b'\n'),'canonical base64 terminal newline')
                raw=base64.b64decode(encoded[:-1],validate=True)
                need(base64.b64encode(raw)+b'\n'==encoded,'canonical exact original base64')
                exact_int(len(raw),item['bytes'],'decoded part byte count');need(sha(raw)==item['sha256'],'decoded original part hash')
                output.write(raw);combined.update(raw);total+=len(raw)
                parts.append(dict(item,encoded_sha256=sha(encoded)))
        need(total==index['bytes'] and combined.hexdigest()==index['sha256'],'assembled original ZIP exact size/hash')
        need(total==self.meta['artifact_size'] and 'sha256:'+combined.hexdigest()==self.meta['artifact_digest'],'original ZIP equals independent API digest and size')
        if 'original.zip' in self.publication_members:
            extra=self.file('original.zip');need(len(extra)==total and sha(extra)==combined.hexdigest(),'published binary ZIP agrees with original parts')
        self.report['archive']={'bytes':total,'sha256':combined.hexdigest(),'repacked':False,'matches_published_metadata':True}
        self.report['parts']=parts
        return True

    def zip_stage(self,archive,destination):
        need(not destination.exists(),'fresh scratch audit evidence destination required')
        destination.mkdir()
        hashes={};sizes={};total=0;directories=0
        with zipfile.ZipFile(archive) as z:
            entries={}
            for info in z.infolist():
                name=safe_name(info.filename[:-1] if info.is_dir() else info.filename)
                need(name not in entries,'duplicate/conflicting ZIP member name')
                need(not info.flag_bits&1,'encrypted ZIP member')
                mode=stat.S_IFMT(info.external_attr>>16)
                if info.is_dir():need(mode in (0,stat.S_IFDIR) and info.file_size==0,'nonempty/non-directory ZIP directory')
                else:need(mode in (0,stat.S_IFREG),'nonregular/symlink ZIP member')
                entries[name]=info
            regular={name for name,info in entries.items() if not info.is_dir()}
            for name in entries:
                parts=name.split('/')
                need(not any('/'.join(parts[:n]) in regular for n in range(1,len(parts))),'ZIP file/directory prefix collision')
            for name,info in entries.items():
                path=destination/name
                if info.is_dir():path.mkdir(parents=True,exist_ok=True);directories+=1;continue
                path.parent.mkdir(parents=True,exist_ok=True)
                digest=hashlib.sha256();length=0
                with z.open(info) as source,path.open('xb') as out:
                    for block in iter(lambda:source.read(1024*1024),b''):
                        out.write(block);digest.update(block);length+=len(block)
                exact_int(length,info.file_size,'original ZIP member length')
                hashes[name]=digest.hexdigest();sizes[name]=length;total+=length
            need(z.testzip() is None,'original ZIP CRC failure')
        need('MANIFEST.json' in hashes,'genuine original outer manifest required')
        self.zip_hashes=hashes;self.zip_sizes=sizes;self.evidence=destination
        self.report['zip']={'files':len(hashes),'directories':directories,'uncompressed_bytes':total,
                            'crc':'PASS','safe_unique_regular_files':True,'staged_without_repacking':True}
        return True

    def manifests(self):
        declared=manifest_map((self.evidence/'MANIFEST.json').read_bytes())
        actual={path:digest for path,digest in self.zip_hashes.items() if path!='MANIFEST.json'}
        need(declared==actual,'exact original outer manifest member set and hashes')
        self.report['outer_manifest']={'sha256':self.zip_hashes['MANIFEST.json'],'files':len(actual),'exact':True}
        run=parse((self.evidence/'HOSTED_RUN.json').read_bytes());starts=run['qualification_starts']
        need(type(starts) is int and starts in (0,1),'actual bounded qualification start count')
        self.qualification_starts=starts
        if starts==0:
            need(not any(path.startswith('qualification/') for path in self.zip_hashes),'no fabricated qualification directory or inner manifest before qualification start')
            self.report['nested_manifest']={'state':'NOT_CREATED_QUALIFICATION_NOT_STARTED','qualification_starts':0}
        else:
            need('qualification/MANIFEST.json' in self.zip_hashes,'genuine inner manifest required after qualification start')
            declared=manifest_map((self.evidence/'qualification/MANIFEST.json').read_bytes())
            actual={path[len('qualification/'):]:digest for path,digest in self.zip_hashes.items() if path.startswith('qualification/') and path!='qualification/MANIFEST.json'}
            need(declared==actual,'exact original qualification manifest member set and hashes')
            self.report['nested_manifest']={'sha256':self.zip_hashes['qualification/MANIFEST.json'],'files':len(actual),'exact':True}
        return True

    def received_claim(self):
        receipt=parse(self.file('RECEIPT.json'));need(isinstance(receipt,dict),'raw original receiver receipt object');self.receipt=receipt
        self.report['original_receiver_state']=receipt.get('state')
        need(receipt['schema']=='manual-transmission/surge-original-receipt/v1','raw original receipt schema')
        need(receipt['metadata']==self.meta and receipt['original_received_once'] is True and receipt['admitted'] is False,'original CI receipt metadata/boundary')
        need(receipt['state'] in (PASS,FAIL),'recognized receiver outcome')
        if 'members' in receipt:need(receipt['members']=={n:h for n,h in self.zip_hashes.items() if n!='MANIFEST.json'},'receiver member proof equals original outer manifest')
        hosted=parse(self.file('HOSTED_RECEIPT.json'));self.hosted_receipt=hosted
        need(hosted['schema']=='manual-transmission/hosted-receiving-summary/v1' and hosted['execution_environment']=='github_hosted' and hosted['local_pass'] is False and hosted['selected_plan']=='B_HOSTED_ONCE' and hosted['admitted'] is False,'explicit hosted-only outer receipt')
        need(hosted['original_receiver_state']==receipt['state'] and hosted['original_receiver_receipt_sha256']==sha(self.file('RECEIPT.json')),'hosted summary binds raw original-function receipt')
        if receipt['state']==FAIL:
            need(isinstance(receipt.get('blocker'),str) and receipt['blocker'],'failed original retains blocker')
            self.report['original_receiver_blocker']=receipt['blocker']
            need(hosted['state']=='HOSTED_FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED','honest hosted failure state')
        else:
            need(set(receipt)=={'schema','metadata','original_received_once','admitted','members','audit','state'},'exact successful raw original receipt fields')
            need(hosted['state']=='HOSTED_RAW_AUDIT_PASS_READBACK_PENDING','honest hosted success pending readback')
            need(self.meta['conclusion']==self.meta['job_conclusion']=='success','failed provider conclusion cannot admit')
            audit_counts(receipt['audit'])
        self.report['receipt_sha256']=sha(self.file('RECEIPT.json'));self.report['hosted_receipt_sha256']=sha(self.file('HOSTED_RECEIPT.json'))
        return True

    def hosted_runtime(self):
        run=parse((self.evidence/'HOSTED_RUN.json').read_bytes());self.hosted_run=run
        self.report['runtime_counter_reconciliation']=reconcile_runtime_counters(self.claim_runtime_counts,self.published_runtime_counts,run)
        if run.get('state')=='ACTIVATION_OR_SETUP_FAILED_ORIGINAL_RUNTIME_EVIDENCE_PRESERVED':
            need(run['schema']=='manual-transmission/hosted-run/v1' and run['admitted'] is False,'original early-failure runtime schema/boundary')
            need(run['execution_environment']=='github_hosted' and run['local_pass'] is False and run['selected_plan']=='B_HOSTED_ONCE','honest hosted setup failure meaning')
            need(run['event']==self.meta['event'] and type(run['run_id']) is int and run['run_id']==self.meta['run_id'],'original setup failure actual event/run')
            for key in ('readiness_sequences_started','readiness_sequences_completed','qualification_starts','qualification_completed'):exact_int(run[key],0,'setup failure no starts/completions '+key)
            exact_int(self.qualification_starts,0,'setup failure manifest shape')
            need(not any(path.startswith('qualification/') for path in self.zip_hashes),'setup failure no fabricated qualification')
            missing=[]
            for key,value in dict(source=SOURCE,source_tree=TREE,validation=self.meta['validation'],job_id=self.meta['job_id']).items():
                if key in run:need(run[key]==value,'available setup failure binding '+key)
                else:missing.append('HOSTED_RUN.json:'+key)
            for name in ('RECOVERY_EVENT.json','READINESS_CONTRACT.json','HOSTED_READINESS.json'):
                if name not in self.zip_hashes:missing.append(name);continue
                observed=parse((self.evidence/name).read_bytes())
                if name=='RECOVERY_EVENT.json':need(observed==self.expected_envelope,'available original setup-failure envelope')
                elif name=='READINESS_CONTRACT.json':need((self.evidence/name).read_bytes()==self.readiness_contract_bytes,'available original setup-failure contract')
                else:need(observed.get('state')!='PASS','no readiness PASS on setup failure')
            outer=self.hosted_receipt['runtime']
            need(isinstance(outer,dict) and outer==dict(hosted_run=run,readiness_state='NOT_STARTED',readiness_audit=None,missing_context=missing),'honest original setup-failure receipt with exact missing context')
            need(self.receipt['state']==FAIL,'setup failure cannot admit')
            self.report['hosted_readiness']={'state':'NOT_STARTED','qualification_starts':0,'missing_context':missing,'available_context_bound_to_actual_provider':True}
            return True
        event=parse((self.evidence/'RECOVERY_EVENT.json').read_bytes())
        need(event==self.expected_envelope,'exact original exclusive hosted envelope')
        need((self.evidence/'READINESS_CONTRACT.json').read_bytes()==self.readiness_contract_bytes,'original runtime exact pre-event readiness contract')
        need(run['schema']=='manual-transmission/hosted-run/v1','original hosted runtime schema')
        need(run['execution_environment']=='github_hosted' and run['local_pass'] is False and run['selected_plan']=='B_HOSTED_ONCE','original runtime honest hosted-only meaning')
        for key,value in dict(source=SOURCE,source_tree=TREE,validation=self.meta['validation'],event=self.meta['event'],run_id=self.meta['run_id'],job_id=self.meta['job_id']).items():need(run[key]==value,'runtime actual provider/source binding '+key)
        for key in ('readiness_sequences_started','readiness_sequences_completed','qualification_starts','qualification_completed'):
            need(type(run[key]) is int and run[key] in (0,1),'bounded original runtime counter '+key)
        need(run['qualification_completed']<=run['qualification_starts'],'qualification completes only after start')
        exact_int(run['qualification_starts'],self.qualification_starts,'manifest shape matches actual invocation')
        outer=self.hosted_receipt['runtime']
        need(isinstance(outer,dict) and outer['hosted_run']==run,'hosted receiver summary exact original runtime receipt')
        if run['qualification_starts']==0:
            need(run['state']=='READINESS_FAILED_ORIGINAL_RUNTIME_EVIDENCE_PRESERVED' and self.receipt['state']==FAIL,'readiness-only failure cannot admit')
            need(outer['readiness_state']=='FAILED_OR_INCOMPLETE' and outer['readiness_audit'] is None,'readiness-only failure summary')
            need('HOSTED_READINESS.json' in self.zip_hashes,'original partial readiness receipt preserved')
            self.report['hosted_readiness']={'state':'FAILED_OR_INCOMPLETE','qualification_starts':0,'original_receipt_sha256':self.zip_hashes['HOSTED_READINESS.json']}
            return True
        need(run['readiness_sequences_started']==run['readiness_sequences_completed']==1,'single completed readiness before qualification')
        def instant(value):
            need(isinstance(value,str),'actual runtime timestamp');parsed=dt.datetime.fromisoformat(value.replace('Z','+00:00'));need(parsed.tzinfo is not None,'timezone-aware runtime timestamp');return parsed
        need(instant(run['qualification_started_utc'])>=instant(run['readiness_ended_utc']),'qualification starts after actual readiness completion')
        # This independent raw XML comparison does not trust the helper's summary.
        contract=self.readiness_contract;xml_root=self.evidence/contract['readiness_xml_directory'];observed=Counter();summary=dict(rows=0,passed=0,failures=0,errors=0,skipped=0,mockk=0,flyway=0)
        xml_files=sorted(xml_root.glob('TEST-*.xml'));need(xml_files,'actual raw readiness XML required')
        for path in xml_files:
            root=ET.parse(path).getroot()
            for row in root.iter('testcase'):
                klass=row.attrib['classname'];identity='game-server\t'+klass+'\t'+row.attrib['name'];observed[identity]+=1;summary['rows']+=1
                failed=row.find('failure') is not None;error=row.find('error') is not None;skipped=row.find('skipped') is not None
                summary['failures']+=int(failed);summary['errors']+=int(error);summary['skipped']+=int(skipped);summary['passed']+=int(not(failed or error or skipped))
                summary['mockk']+=int(klass=='com.wingedsheep.gameserver.ai.AiControllerProviderTest');summary['flyway']+=int(klass=='com.wingedsheep.gameserver.persistence.FlywayMigrationTest')
        need(dict(observed)==contract['expected_identities'] and summary==contract['expected_summary'],'independent exact20 readiness identities all executed and passed')
        module=types.ModuleType('_manual_immutable_hosted_readiness_auditor');module.__file__=str(self.args.repo/READINESS_PATH)
        previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
        try:
            exec(compile(self.readiness_helper,module.__file__,'exec'),module.__dict__)
            proof=module.audit_readiness(self.evidence,contract,event)
        finally:sys.dont_write_bytecode=previous
        need(proof['state']=='READINESS_AUDIT_PASS' and outer['readiness_state']=='READINESS_AUDIT_PASS' and outer['readiness_audit']==proof,'fresh immutable readiness audit equals original receiver proof')
        source_state=parse((self.evidence/'readiness/SOURCE_STATE.json').read_bytes())
        need(source_state['before']==source_state['after']==self.pins['bindings'],'readiness source table equals actual immutable S3 binding table')
        need(run['qualification_host_settings_sha256']==proof['host_settings_sha256'] and run['host_settings_unchanged'] is True,'same readiness and qualifier host settings')
        need({p.relative_to(self.evidence).as_posix():sha(p.read_bytes()) for p in self.evidence.rglob('*') if p.is_file()}==self.zip_hashes,'read-only readiness audit preserves every original byte')
        self.report['hosted_readiness']={'state':'PASS','summary':summary,'helper_sha256':sha(self.readiness_helper),'fresh_helper_audit':proof,'independent_raw_xml_comparison':True,'qualification_starts':1,'local_pass':False}
        if self.receipt['state']==PASS:
            need(run['state']=='HOSTED_QUALIFICATION_PASS_ORIGINAL_RECEIVING_REQUIRED' and run['qualification_completed']==1 and run['qualification_returncode']==0,'actual complete successful hosted qualification')
            need(run['source_restored'] is True and run['source_bindings_verified']==382,'actual final source restoration')
            command=parse((self.evidence/'QUALIFICATION_COMMAND.json').read_bytes())
            need(command['argv']==['python3',str(Path(command['cwd'])/CONTROL_DIR/'qualify_v3.py')] and command['returncode']==0 and command['timed_out'] is False,'actual original frozen qualifier command')
            need(instant(command['started_utc'])>=instant(run['qualification_started_utc']) and command['ended_utc']==run['qualification_ended_utc'],'actual qualifier command temporal binding')
        return True

    def frozen_evidence(self):
        prefix='qualification/frozen-source/'
        archived={name[len(prefix):] for name in self.zip_hashes if name.startswith(prefix)}
        need(archived==set(self.pins['bindings']),'exact corrected archived frozen-source paths')
        need((self.evidence/'qualification/CANDIDATE_PINS.json').read_bytes()==self.pins_bytes,'archived exact S3 source pins bytes')
        for path,pin in self.pins['bindings'].items():
            name=prefix+path
            need(self.zip_hashes[name]==pin['sha256'] and self.zip_sizes[name]==pin['bytes'],'archived immutable source binding '+path)
        outer=(self.evidence/'RECOVERY_EVENT.json').read_bytes()
        inner=(self.evidence/'qualification/RECOVERY_EVENT.json').read_bytes()
        need(outer==inner,'original workflow and qualifier envelope bytes agree')
        event=parse(outer)
        need(event==self.expected_envelope,'exact original hosted CI envelope')
        exact_int(event['attempt'],1,'original envelope attempt');exact_int(event['post_failure_qualification']['attempt'],1,'successor hosted attempt')
        exact_int(event['qualification']['binding_count'],382,'successor envelope binding count')
        need(type(event['run']) is str and event['run']==str(self.meta['run_id']),'original GitHub run string')
        result=parse((self.evidence/'qualification/RESULT.json').read_bytes())
        need(result==dict(state=QUALIFICATION_PASS,admitted=False),'original qualifier completed all gates without admitting')
        compile_first=parse((self.evidence/'qualification/COMPILE_FIRST.json').read_bytes())
        exact_int(compile_first['forms'],15,'original compile-first forms');need(compile_first['all_compiled'] is True,'original all15 compile forms')
        restoration=parse((self.evidence/'qualification/RESTORATION.json').read_bytes())
        need(restoration['exact_normal_bytes'] is True and restoration['bindings']==self.pins['bindings'],'original complete source restoration')
        need('qualification/FAILURE.txt' not in self.zip_hashes,'original qualifier failure cannot accompany pass')
        recorded=parse((self.evidence/'qualification/AUDIT.json').read_bytes());audit_counts(recorded)
        need(recorded==self.receipt['audit'],'original qualifier and receiver raw audit agree')
        self.recorded_audit=recorded
        self.report['archived_frozen_bindings_verified']=382
        self.report['original_envelope_sha256']=sha(outer)
        self.report['original_audit_sha256']=self.zip_hashes['qualification/AUDIT.json']
        return True

    def independent_audit(self,source_directory):
        need(self.qualification_starts==1,'no raw qualification audit without a real qualifier invocation')
        need(not source_directory.exists(),'fresh immutable audit staging directory')
        source_directory.mkdir();inputs={}
        for path in AUDIT_INPUTS:
            content=self.raw(SOURCE,path)
            if path in self.pins['bindings']:need(self.pins['bindings'][path]=={'sha256':sha(content),'bytes':len(content)},'immutable auditor input '+path)
            else:need(path.endswith('/reckless-own-prior-spell-diagnostic-proposal-20261106/PROTOCOL.json') and content==self.raw(SOURCE_BASIS,path),'exact unchanged additional auditor dependency')
            destination=source_directory/path;destination.parent.mkdir(parents=True,exist_ok=True);destination.write_bytes(content);inputs[path]={'sha256':sha(content),'bytes':len(content)}
        auditor_path=source_directory/RECORD/'audit_reports.py';code=auditor_path.read_bytes();need(sha(code)==AUDIT_SHA,'execute exact unchanged frozen auditor')
        module=types.ModuleType('_manual_immutable_hosted_auditor');module.__file__=str(auditor_path)
        previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True;self.report['immutable_audit_inputs']=inputs
        try:
            exec(compile(code,str(auditor_path),'exec'),module.__dict__);self.report['read_only_auditor_invocations']+=1
            adapter_path=CONTROL_DIR+'/audit_v3.py';inventory_path=CONTROL_DIR+'/INVENTORY_V3.json'
            adapter_bytes=self.raw(self.meta['first_parent'],adapter_path)
            inventory_bytes=self.raw(self.meta['first_parent'],inventory_path)
            need(sha(adapter_bytes)==self.q['control_files']['audit_v3.py']['sha256'] and
                 sha(inventory_bytes)==self.q['inventory_sha256'] and
                 sha(inventory_bytes)==self.q['control_files']['INVENTORY_V3.json']['sha256'],
                 'immutable additive adapter and inventory')
            adapter=types.ModuleType('_manual_immutable_additive_auditor')
            adapter.__file__=str(self.args.repo/adapter_path)
            exec(compile(adapter_bytes,adapter.__file__,'exec'),adapter.__dict__)
            fresh=adapter.audit_with_base(module,self.evidence/'qualification',parse(inventory_bytes));audit_counts(fresh)
            need(self.receipt['state']==PASS and fresh==self.receipt['audit']==self.recorded_audit,'fresh immutable audit equals both original successful audits')
            self.report['independent_raw_audit']={'state':'PASS','auditor_source':SOURCE,'auditor_sha256':AUDIT_SHA,'result':fresh,'local_pass':False}
        except Exception as exc:
            self.report['independent_raw_audit']={'state':'FAIL','auditor_source':SOURCE,'auditor_sha256':AUDIT_SHA,'error_type':type(exc).__name__,'error':str(exc),'local_pass':False}
            raise
        finally:
            sys.dont_write_bytecode=previous
            unchanged={p.relative_to(self.evidence).as_posix():sha(p.read_bytes()) for p in self.evidence.rglob('*') if p.is_file()}==self.zip_hashes
            self.report['original_staged_members_unchanged_after_audit']=unchanged;need(unchanged,'read-only audit preserves every original byte')
        return True

    def live(self):
        expected=oid(self.args.expected_live_head,'expected live head')
        need(self.text('cat-file','-t',expected)=='commit','expected live head must be available as immutable commit')
        self.ancestor(self.args.receipt_commit,expected,'live carrier preserves immutable receipt ancestry')
        changes=self.text('diff','--name-only',self.args.receipt_commit,expected).splitlines()
        need(all(path.startswith(NAMESPACE+'/') for path in changes),'live publication preserves frozen workflow/source and all historical namespaces')
        current=self.tree(expected,self.args.directory)
        need(all(current.get(name)==binding for name,binding in self.publication_members.items()),'every published original receiving member unchanged at expected live head')
        self.report['live_original_publication_files_verified']=len(self.publication_members)
        self.report['later_added_publication_files']=sorted(set(current)-set(self.publication_members))
        # This is deliberately the final external observation after object checks.
        lines=[line.split('\t') for line in self.git('ls-remote','--exit-code','--refs',self.args.remote,REF).decode('ascii').splitlines() if line]
        need(len(lines)==1 and len(lines[0])==2 and lines[0][1]==REF,'one exact live branch response')
        observed=lines[0][0]
        self.report['observed_live_head']=observed
        self.report['live_readback_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        need(observed==expected,'live branch differs from explicitly expected head')
        return True

    def run(self,temporary):
        publication=self.stage('immutable_publication',self.publication)
        source=self.stage('immutable_source_and_charter',self.source)
        metadata=self.stage('independent_metadata',self.metadata) if publication else None
        topology=self.stage('prospective_hosted_topology_and_new_grant',self.topology) if metadata and source else None
        provenance=self.stage('pretransport_independent_provenance',self.provenance) if topology else None
        api=self.stage('original_api_observations',self.api) if metadata else None
        index=self.stage('original_archive_part_index',self.index) if publication else None
        assembled=self.stage('original_metadata_bound_archive_bytes',lambda:self.assemble(index,temporary/'original.zip')) if metadata and index else None
        staged=self.stage('original_zip_safety_crc_and_staging',lambda:self.zip_stage(temporary/'original.zip',temporary/'original-evidence')) if assembled else None
        manifests=self.stage('genuine_original_manifests',self.manifests) if staged else None
        claim=self.stage('original_and_hosted_receiver_receipts',self.received_claim) if staged and metadata else None
        runtime=self.stage('original_hosted_runtime_and_readiness',self.hosted_runtime) if claim and manifests and topology and provenance else None
        started=bool(getattr(self,'qualification_starts',0)==1)
        frozen=self.stage('original_envelope_source_and_qualifier_result',self.frozen_evidence) if started and claim and manifests and topology and source else None
        audit=self.stage('fresh_immutable_raw_report_audit',lambda:self.independent_audit(temporary/'immutable-audit-source')) if started and manifests and topology and source and provenance and api else None
        live=self.stage('exact_live_branch_and_original_publication',self.live) if publication else None
        integrity=bool(all((publication,source,metadata,topology,provenance,api,index is not None,assembled,staged,manifests,claim,runtime,live)))
        complete=bool(integrity and started and frozen and audit and self.receipt['state']==PASS)
        failed=bool(getattr(self,'receipt',{}).get('state')==FAIL and self.report.get('original_receiver_blocker'))
        failure_preserved=bool(integrity and failed and (not started or self.report['read_only_auditor_invocations']==1))
        self.report.update(complete_readback=complete,original_ci_pass_readback_verified=complete,hosted_qualification_pass_readback_verified=complete,
            complete_failure_evidence_readback=failure_preserved,exact_original_archive_bytes_verified=bool(assembled),zip_members_and_crc_verified=bool(staged),
            independent_api_bound_archive_bytes_verified=bool(assembled and api and provenance),genuine_manifests_verified=bool(manifests),source_and_envelope_verified=bool(frozen),
            independent_raw_audit_verified=bool(audit),live_branch_verified=bool(live),receiver_failure_preserved=failed,scientific_admission=False,
            actual_qualification_starts=getattr(self,'qualification_starts',None),execution_environment='github_hosted',local_pass=False,
            state='ORIGINAL_HOSTED_PASS_READBACK_VERIFIED_ADMISSION_PENDING' if complete else
                  'ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED' if failure_preserved else
                  'ORIGINAL_BYTES_VERIFIED_RECEIVING_FAILED' if assembled and failed else 'HOSTED_READBACK_INCOMPLETE_OR_INVALID',
            finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        return 0 if complete else 1

def bind_source(args):
    """Read immutable publication pointers; authenticated independently in topology()."""
    global SOURCE,TREE,PINS_BLOB,PINS_SHA,SOURCE_FREEZE_SHA
    def raw_at(ref,path):
        return subprocess.check_output(['git','show',oid(ref,'published pointer')+':'+path],
                                       cwd=args.repo,env=dict(os.environ,GIT_NO_LAZY_FETCH='1'))
    meta=parse(raw_at(args.receipt_commit,DIRECTORY+'/META.json'))
    first=oid(meta['first_parent'],'pre-event carrier')
    q=parse(raw_at(first,NAMESPACE+'/CURRENT.json'))['post_failure_qualification_20261228']['source_freeze']
    SOURCE=oid(q['source'],'source');TREE=oid(q['source_tree'],'source tree')
    PINS_BLOB=oid(q['candidate_pins_blob'],'pins blob')
    PINS_SHA=sha(raw_at(SOURCE,RECORD+'/CANDIDATE_PINS.json'))
    SOURCE_FREEZE_SHA=q['source_freeze_sha256']
    need(hash_string(SOURCE_FREEZE_SHA),'source freeze SHA')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--receipt-commit',required=True)
    parser.add_argument('--directory',required=True)
    parser.add_argument('--expected-live-head',required=True)
    parser.add_argument('--remote',default='origin')
    parser.add_argument('--output-json',type=Path,required=True)
    args=parser.parse_args()
    args.repo=args.repo.resolve()
    need(args.repo.is_dir(),'carrier repository directory absent')
    need(args.directory==DIRECTORY,'readback limited to the frozen post-failure CI directory')
    bind_source(args)
    for label,value in [('source',SOURCE),('tree',TREE),('source basis',SOURCE_BASIS),('pins',PINS_BLOB),
                        ('charter',CHARTER_COMMIT),
                        ('receipt',args.receipt_commit),('expected live head',args.expected_live_head)]:oid(value,label)
    for value in (PINS_SHA,AUDIT_SHA,VERIFIER_SHA,QUALIFIER_SHA,ORIGINAL_RECEIVER_SHA,SOURCE_FREEZE_SHA,CHARTER_SHA):
        need(hash_string(value),'all immutable expectations must be finalized before use')
    need(args.directory==DIRECTORY,'readback limited to the frozen new-epoch original CI directory')
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',args.remote) is not None,'named read-only Git remote required')
    args.repo=args.repo.resolve();output=args.output_json.resolve()
    need(args.repo.is_dir(),'carrier repository directory absent')
    need(not output.is_relative_to(args.repo),'readback report must be outside the repository')
    need(not output.exists(),'refusing to overwrite an existing readback report')
    output.parent.mkdir(parents=True,exist_ok=True)
    reader=Reader(args)
    with tempfile.TemporaryDirectory(prefix='manual-immutable-ci-readback-',dir=output.parent) as location:
        code=reader.run(Path(location))
    with output.open('x',encoding='utf-8') as destination:
        json.dump(reader.report,destination,indent=2,sort_keys=True);destination.write('\n')
    print(json.dumps({key:reader.report[key] for key in ('state','complete_readback','original_ci_pass_readback_verified',
                                                        'exact_original_archive_bytes_verified','independent_raw_audit_verified','live_branch_verified')}))
    return code


if __name__=='__main__':raise SystemExit(main())
