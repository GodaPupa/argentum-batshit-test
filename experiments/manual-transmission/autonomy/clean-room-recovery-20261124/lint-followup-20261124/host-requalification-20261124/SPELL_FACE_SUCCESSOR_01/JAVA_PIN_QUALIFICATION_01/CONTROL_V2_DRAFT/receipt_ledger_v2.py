"""Pure, fail-closed successor receipt transitions; callers publish with Git CAS.

This module performs no download, receiving invocation, Git write, or test run.
It keeps the previous attempt counters untouched and records uncertain transport
or receiving calls as unknown until their completion is supported by evidence.
"""
import copy
import hashlib

IDENTITY=('run_id','job_id','artifact_id','artifact_digest','artifact_size')
RUNTIME=('readiness_started','readiness_completed','qualification_started','qualification_completed')


def require(ok,message):
    if not ok: raise ValueError(message)


def evolve(current,action,*,metadata=None,archive=None,receipt=None,runtime=None):
    result=copy.deepcopy(current);prior=copy.deepcopy(result['spell_face_successor']);successor=result['java_pin_qualification_01']
    require(result['admitted'] is False and result['owner']==result['lease']['owner'], 'pre-admission sole owner')
    require(result['lease']['sole_source_writer'] is True and result['lease']['scheduled_executor_enabled'] is False,'exclusive writer and disabled scheduler')
    require(type(successor['hosted_activations_authorized']) is int and type(successor['hosted_activations']) is int and
            successor['hosted_activations_authorized']==1 and successor['hosted_activations']==1,'one successor activation')
    if action=='reserve':
        require(successor['state']=='ACTIVATION_OBSERVED','actual successor activation observed before receipt')
        require('receiving' not in successor,'successor receipt already reserved')
        require(isinstance(metadata,dict) and metadata['fresh_reconciliation'] is True and metadata['sole_writer'] is True and metadata['automation_disabled'] is True,'fresh provider and ownership reconciliation')
        require(metadata['candidate_index']=='02' and type(metadata['attempt']) is int and metadata['attempt']==1 and
                type(metadata['run_number']) is int and metadata['run_number']==3 and
                metadata['attempt_id']=='manual-host-requalification-20261124-01/java-pin-ci-01',
                'exact successor attempt')
        require(metadata['repository']=='GodaPupa/argentum-batshit-test' and metadata['branch']=='manual-transmission/clean-room-recovery-20261124','exact repository and branch')
        require(metadata['already_received'] is False and type(metadata['prior_receipt_count']) is int and metadata['prior_receipt_count']==0,'no prior successor receipt')
        require(metadata['status']==metadata['job_status']=='completed','terminal provider status')
        require(all(type(metadata[k]) is int and metadata[k]>0 for k in ('run_id','job_id','artifact_id','artifact_size')),'positive provider identities')
        digest=metadata['artifact_digest'];require(isinstance(digest,str) and len(digest)==71 and digest.startswith('sha256:') and all(c in '0123456789abcdef' for c in digest[7:]),'provider artifact digest')
        activation=successor['activation'];require(all(activation[k]==metadata[k] for k in ('run_id','job_id','event')),'provider observation matches actual activation')
        require(all(successor['source_freeze'][k]==metadata[k] for k in ('source','source_tree','validation','validation_tree','candidate_index','candidate_pins_blob','workflow_blob','workflow_sha256','run_number')),'provider observation matches frozen source and workflow')
        successor['receiving']=dict(state='DOWNLOAD_RESERVED',download_reservations=1,download_invocations=0,
            download_completed=0,receiving_invocations=0,runtime_counts_pending_original_artifact=True,
            runtime_counts={k:None for k in RUNTIME},source_freeze_sha256=successor['source_freeze']['source_freeze_sha256'],
            **{k:metadata[k] for k in IDENTITY})
        successor['state']='ARTIFACT_DOWNLOAD_RESERVED'
    else:
        transport=successor['receiving']
        require(transport['source_freeze_sha256']==successor['source_freeze']['source_freeze_sha256'],'reserved source freeze unchanged')
        if action=='download_pending':
            require(transport['state']=='DOWNLOAD_RESERVED' and transport['download_invocations']==0,'single reserved transport')
            transport.update(state='DOWNLOAD_INVOCATION_PENDING',download_invocations=None)
            successor['state']='DOWNLOAD_INVOCATION_PENDING'
        elif action=='download_verified':
            require(transport['state']=='DOWNLOAD_INVOCATION_PENDING' and transport['download_invocations'] is None,'transport invocation pending')
            require(isinstance(archive,bytes),'original ZIP bytes required')
            require(len(archive)==transport['artifact_size'] and 'sha256:'+hashlib.sha256(archive).hexdigest()==transport['artifact_digest'],'original ZIP size and digest')
            transport.update(state='DOWNLOAD_VERIFIED',download_invocations=1,download_completed=1)
            successor['state']='DOWNLOAD_VERIFIED'
        elif action=='receive_pending':
            require(transport['state']=='DOWNLOAD_VERIFIED' and transport['receiving_invocations']==0,'verified original before receiver')
            transport.update(state='RECEIVING_INVOCATION_PENDING',receiving_invocations=None)
            successor['state']='RECEIVING_INVOCATION_PENDING'
        elif action=='receipt_published':
            require(transport['state']=='RECEIVING_INVOCATION_PENDING' and transport['receiving_invocations'] is None,'receiver invocation pending')
            require(isinstance(receipt,dict) and receipt.get('schema')=='manual-transmission/surge-original-receipt/v1','original receiver receipt')
            require(receipt.get('original_received_once') is True and receipt.get('admitted') is False,'original receipt pre-admission')
            require(receipt.get('state') in ('RAW_AUDIT_PASS_READBACK_PENDING','FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED'),'honest receiver outcome')
            require(all(receipt['metadata'][k]==transport[k] for k in IDENTITY),'receipt preserves original artifact identity')
            require(isinstance(runtime,dict) and set(runtime)==set(RUNTIME) and all(type(runtime[k]) is int and runtime[k] in (0,1) for k in RUNTIME),'observed original runtime counts')
            require(runtime['readiness_completed']<=runtime['readiness_started'] and runtime['qualification_completed']<=runtime['qualification_started'],'runtime completion order')
            transport.update(state='RECEIPT_PUBLISHED',receiving_invocations=1,runtime_counts=copy.deepcopy(runtime),runtime_counts_pending_original_artifact=False)
            successor.update(qualification_starts=runtime['qualification_started'],
                             qualification_completions=runtime['qualification_completed'])
            successor['state']='RECEIPT_PUBLISHED_READBACK_PENDING'
        else: raise ValueError('unknown transition')
    require(result['spell_face_successor']==prior,'historical successor ledger preserved')
    return result
