"""Pure, fail-closed result acquisition and receipt transitions for V3."""
import copy
import hashlib
import re
import authority_v3 as a

IDENTITY = ('run_id', 'job_id', 'artifact_id', 'artifact_digest', 'artifact_size')
RUNTIME = ('readiness_started', 'readiness_completed', 'qualification_started', 'qualification_completed')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def evolve(current, action, *, metadata=None, archive=None, receipt=None, runtime=None, readback=None):
    result = copy.deepcopy(current)
    prior = copy.deepcopy(result['java_pin_qualification_01'])
    new = result['post_failure_qualification_20261228']
    require(result['admitted'] is False and result['owner'] == result['lease']['owner'] and
            result['lease']['sole_source_writer'] is True and
            result['lease']['scheduled_executor_enabled'] is False, 'sole pre-admission writer')
    require(prior['state'] == 'ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED' and
            prior['hosted_activations'] == prior['qualification_starts'] == 1, 'prior failure remains spent')
    require(new['attempt_id'] == a.ATTEMPT_ID and new['hosted_activations_authorized'] == 1 and
            new['hosted_activation_reservations'] == new['hosted_activations'] == 1,
            'one separate observed activation')
    if action == 'reserve':
        require(new['state'] == 'ACTIVATION_OBSERVED' and 'receiving' not in new,
                'observed activation and no previous receipt reservation')
        require(isinstance(metadata, dict) and metadata.get('fresh_reconciliation') is True and
                metadata.get('sole_writer') is True and metadata.get('automation_disabled') is True and
                metadata.get('already_received') is False and metadata.get('prior_receipt_count') == 0,
                'fresh exclusive pretransport reconciliation')
        require(metadata['repository'] == 'GodaPupa/argentum-batshit-test' and metadata['branch'] == a.BRANCH and
                metadata['attempt_id'] == a.ATTEMPT_ID and metadata['candidate_index'] == '02' and
                type(metadata['attempt']) is int and metadata['attempt'] == 1 and
                type(metadata['run_number']) is int and metadata['run_number'] == 1 and
                metadata['status'] == metadata['job_status'] == 'completed', 'exact terminal attempt')
        require(all(type(metadata[k]) is int and metadata[k] > 0
                    for k in ('run_id', 'job_id', 'artifact_id', 'artifact_size')) and
                re.fullmatch(r'sha256:[0-9a-f]{64}', metadata['artifact_digest']) is not None,
                'provider artifact identity')
        activation = new['activation']
        require(all(activation[k] == metadata[k] for k in ('run_id', 'job_id', 'event')) and
                all(new['source_freeze'][k] == metadata[k] for k in
                    ('source', 'source_tree', 'candidate_index', 'candidate_pins_blob', 'validation',
                     'validation_tree', 'workflow_blob', 'workflow_sha256', 'run_number')),
                'provider matches activation and frozen source')
        new['receiving'] = dict(state='DOWNLOAD_RESERVED', download_reservations=1, download_invocations=0,
                                download_completed=0, receiving_invocations=0,
                                runtime_counts_pending_original_artifact=True,
                                runtime_counts={k: None for k in RUNTIME},
                                source_freeze_sha256=new['source_freeze']['source_freeze_sha256'],
                                **{k: metadata[k] for k in IDENTITY})
        new['state'] = 'ARTIFACT_DOWNLOAD_RESERVED'
    else:
        transport = new['receiving']
        require(transport['source_freeze_sha256'] == new['source_freeze']['source_freeze_sha256'],
                'receiving freeze unchanged')
        if action == 'download_pending':
            require(transport['state'] == 'DOWNLOAD_RESERVED' and transport['download_invocations'] == 0,
                    'one reserved download')
            transport.update(state='DOWNLOAD_INVOCATION_PENDING', download_invocations=None)
            new['state'] = 'DOWNLOAD_INVOCATION_PENDING'
        elif action == 'download_verified':
            require(transport['state'] == 'DOWNLOAD_INVOCATION_PENDING' and
                    transport['download_invocations'] is None and isinstance(archive, bytes), 'pending original bytes')
            require(len(archive) == transport['artifact_size'] and
                    'sha256:' + hashlib.sha256(archive).hexdigest() == transport['artifact_digest'],
                    'exact original ZIP bytes')
            transport.update(state='DOWNLOAD_VERIFIED', download_invocations=1, download_completed=1)
            new['state'] = 'DOWNLOAD_VERIFIED'
        elif action == 'receive_pending':
            require(transport['state'] == 'DOWNLOAD_VERIFIED' and transport['receiving_invocations'] == 0,
                    'verified archive before one receiver invocation')
            transport.update(state='RECEIVING_INVOCATION_PENDING', receiving_invocations=None)
            new['state'] = 'RECEIVING_INVOCATION_PENDING'
        elif action == 'receipt_published':
            require(transport['state'] == 'RECEIVING_INVOCATION_PENDING' and
                    transport['receiving_invocations'] is None and isinstance(receipt, dict), 'pending receiver')
            require(receipt.get('schema') == 'manual-transmission/surge-original-receipt/v1' and
                    receipt.get('original_received_once') is True and receipt.get('admitted') is False and
                    receipt.get('state') in ('RAW_AUDIT_PASS_READBACK_PENDING',
                                             'FAILED_OR_INCOMPLETE_ORIGINAL_PRESERVED') and
                    all(receipt['metadata'][k] == transport[k] for k in IDENTITY), 'honest exact original receipt')
            require(isinstance(runtime, dict) and set(runtime) == set(RUNTIME) and
                    all(type(runtime[k]) is int and runtime[k] in (0, 1) for k in RUNTIME) and
                    runtime['readiness_completed'] <= runtime['readiness_started'] and
                    runtime['qualification_completed'] <= runtime['qualification_started'], 'bounded original runtime')
            transport.update(state='RECEIPT_PUBLISHED', receiving_invocations=1,
                             runtime_counts=copy.deepcopy(runtime), runtime_counts_pending_original_artifact=False)
            new.update(state='RECEIPT_PUBLISHED_READBACK_PENDING',
                       qualification_starts=runtime['qualification_started'],
                       qualification_completions=runtime['qualification_completed'])
        elif action == 'readback_published':
            require(new['state'] == 'RECEIPT_PUBLISHED_READBACK_PENDING' and isinstance(readback, dict),
                    'published receipt before independent readback')
            success = readback.get('original_ci_pass_readback_verified') is True
            failure = readback.get('complete_failure_evidence_readback') is True
            require(success != failure and readback.get('scientific_admission') is False,
                    'one honest independent outcome before admission')
            new['state'] = ('ORIGINAL_HOSTED_PASS_READBACK_VERIFIED_ADMISSION_PENDING' if success else
                            'ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED')
            new['independent_readback'] = copy.deepcopy(readback)
        else:
            raise ValueError('unknown receipt transition')
    require(result['java_pin_qualification_01'] == prior, 'prior attempt and receipt unchanged')
    return result
