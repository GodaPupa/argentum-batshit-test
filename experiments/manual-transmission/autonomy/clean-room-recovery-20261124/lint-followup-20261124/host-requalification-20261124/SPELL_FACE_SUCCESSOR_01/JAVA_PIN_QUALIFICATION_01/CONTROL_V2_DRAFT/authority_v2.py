"""DRAFT: prospective Candidate 02 run authority. Not dispatchable or frozen.

The old authority is preserved as historical evidence. This version checks a
separate one-shot reservation and retains the frozen source's historical proofs.
"""
import json
import os
import re
import importlib.util
import sys
from pathlib import Path

BASELINE = '14da81ff55446df291394d97cfb480383fd7c4e4'
AUTH_COMMIT = 'bbce6ce70c85681af786c8c9810b91e79b99058c'
SOURCE = 'dd29030c432e91018c88e693823a7bb46684d224'
SOURCE_TREE = '7bc43997be4b9c6facc0a584525cc3b0b0991384'
PINS_BLOB = '1110093bc3b41c301f1e157ac3e0d81bf18e2597'
CONTROL_DIR = ('experiments/manual-transmission/autonomy/clean-room-recovery-20261124/'
               'lint-followup-20261124/host-requalification-20261124/'
               'SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/CONTROL_V2_DRAFT')
EXPECTED_ID = 'manual-host-requalification-20261124-01/java-pin-ci-01'
EXPECTED_WORKFLOW = '.github/workflows/manual-host-requalification-surge-bushwhacker-20261124.yml'
FROZEN_BASE_KEYS = {'source', 'source_tree', 'source_basis', 'candidate_index', 'binding_count',
                    'candidate_pins_blob', 'receiving_ledger_sha256'}
CONTROL_FILES = ('authority_v2.py', 'verify_dispatch_v2.py', 'qualify_v2.py',
                 'hosted_runtime_v2.py', 'receive_v2.py', 'immutable_readback_v2.py',
                 'qualification_ledger_v2.py', 'receipt_ledger_v2.py',
                 'READINESS_CONTRACT_V2.json', 'CI_ACTIVATION_V2.yml')


def validate_authority(v, envelope):
    """Prove an actually reserved event, separately from the consumed old run.

    ``v`` is the versioned verifier containing the unchanged source/history
    checks. Its git, raw, digest and check functions also support synthetic
    testing; hosted execution must use real git and real provider observations.
    """
    check, raw, git, digest = v.check, v.raw, v.git, v.digest
    scope = dict(recovery_id=v.HOST_EPOCH, branch=v.CLEAN_BRANCH, attempt=1,
                 attempt_id=EXPECTED_ID, candidate_index='02')
    check(envelope.get('java_pin_qualification') == scope and
          type(envelope['java_pin_qualification']['attempt']) is int, 'v2 exclusive attempt identity')
    check(not ({'clean_room', 'lint_followup', 'host_requalification', 'spell_face_successor'}
               & set(envelope)), 'v2 exclusive authority')
    first, source, validation, event = (envelope[k] for k in ('first_parent', 'source', 'validation', 'event'))
    check(all(isinstance(x, str) and re.fullmatch(r'[0-9a-f]{40}', x) is not None
              for x in (first, source, validation, event)), 'v2 exact immutable Git identities')
    q = envelope['qualification']
    current = json.loads(raw(first, v.HOST_NAMESPACE + '/CURRENT.json'))
    historical = json.loads(raw(BASELINE, v.HOST_NAMESPACE + '/CURRENT.json'))
    check(set(current) == set(historical), 'v2 historical ledger schema')
    for key in set(historical) - {'java_pin_qualification_01', 'updated_utc'}:
        check(current[key] == historical[key], 'v2 exact historical ledger ' + key)
    check(current['recovery_id'] == v.HOST_EPOCH and current['branch'] == v.CLEAN_BRANCH,
          'v2 ledger identity')
    for key in ('owner', 'lease', 'attempts', 'prior_consumed_attempts', 'artifact_recovery_01',
                'safeguards', 'spell_face_successor', 'java_preflight_01'):
        check(current[key] == historical[key], 'v2 preserved historical ledger ' + key)
    check(current['owner'] == current['lease']['owner'] == v.HOST_OWNER and
          current['lease']['sole_source_writer'] is True and
          current['lease']['scheduled_executor_enabled'] is False and
          current['lease']['writable_ref'] == 'refs/heads/' + v.CLEAN_BRANCH,
          'v2 sole foreground owner and disabled scheduler')
    check(current['safeguards']['phase2_games'] == current['safeguards']['phase2_seeds'] == 0 and
          current['admitted'] is False, 'v2 no gameplay or admission')
    legacy_path = v.HOST_NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/AUTHORIZATION.json'
    legacy = raw('cc5d7b8db123ffb3ea66f9ad01f662ad38bd88c7', legacy_path)
    check(raw(first, legacy_path) == raw(source, legacy_path) == legacy, 'v2 immutable historical grant')
    legacy_grant = json.loads(legacy)
    check(legacy_grant['recovery_id'] == v.HOST_EPOCH and
          legacy_grant['source_predecessor'] == '9ae883029afe28e1969179b00343e2ebafc836e8' and
          legacy_grant['counters'] == dict(formal_qualification_authorized=1,
                                           formal_qualification_started=0, hosted_activations=0),
          'v2 historical grant identity')
    grant_path = v.HOST_NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/JAVA_PIN_QUALIFICATION_01/AUTHORIZATION.json'
    grant_bytes = raw(AUTH_COMMIT, grant_path)
    check(raw(first, grant_path) == grant_bytes, 'v2 immutable new grant')
    grant = json.loads(grant_bytes)
    check(grant['additional_hosted_activations_authorized'] == 1 and grant['hosted_activations'] == 0
          and grant['qualification_starts'] == 0 and grant['frozen_source'] == SOURCE
          and grant['setup_preflight_run'] == 48003110102 and
          grant['required_setup_java'] == '21.0.13+9.0.LTS', 'v2 explicit single-run grant')
    check(all(type(grant[k]) is int for k in ('additional_hosted_activations_authorized',
          'hosted_activations', 'qualification_starts', 'setup_preflight_run')) and
          grant['repository'] == 'GodaPupa/argentum-batshit-test' and grant['branch'] == v.CLEAN_BRANCH and
          grant['prior_checkpoint'] == '980206615eb6ff7c6188a27fcbbcbbdbeb7f29f0' and
          grant['automatic_rerun'] is False and grant['phase2_allowed'] is False and
          grant['candidate03_allowed'] is False and grant['mandatory_gates_unchanged'] is True,
          'v2 exact grant scope')
    new = current['java_pin_qualification_01']
    prior_new = historical['java_pin_qualification_01']
    check(set(new) == set(prior_new) | {'hosted_activation_reservations', 'attempt_id',
          'source_freeze', 'control_v2_rehearsal'}, 'v2 exact successor reservation fields')
    for key in set(prior_new) - {'state', 'positive_entrypoint_acceptance', 'next'}:
        check(new[key] == prior_new[key], 'v2 preserved successor record ' + key)
    check(new['state'] == 'QUALIFICATION_RESERVED' and new['hosted_activations_authorized'] == 1
          and new['hosted_activation_reservations'] == 1 and new['hosted_activations'] == 0
          and new['qualification_starts'] == 0 and new['attempt_id'] == EXPECTED_ID
          and new['prior_attempt_preserved'] is True, 'v2 unspent sole reservation')
    check(all(type(new[k]) is int for k in ('hosted_activations_authorized',
          'hosted_activation_reservations', 'hosted_activations', 'qualification_starts')),
          'v2 strict reservation counter types')
    check(new['source_freeze'] == q, 'v2 exact reserved freeze')
    check(source == q['source'] == SOURCE and q['source_tree'] == SOURCE_TREE and
          q['source_basis'] == '9ae883029afe28e1969179b00343e2ebafc836e8' and
          q['candidate_index'] == '02' and q['binding_count'] == 381 and
          q['candidate_pins_blob'] == PINS_BLOB, 'v2 immutable Candidate 02 source')
    check(q['validation'] == validation and q['workflow_path'] == EXPECTED_WORKFLOW,
          'v2 validation and workflow identity')
    check(git('merge-base', '--is-ancestor', source, first) == '', 'v2 source lineage')
    allowed_external = {EXPECTED_WORKFLOW, '.github/workflows/manual-candidate02-java-preflight-20261207.yml'}
    intervening = set(git('diff', '--name-only', source, first).splitlines())
    check(all(p.startswith(v.HOST_NAMESPACE + '/') or p in allowed_external for p in intervening),
          'v2 bounded operational carrier changes')
    for path in allowed_external:
        check(raw(first, path) == raw(BASELINE, path), 'v2 preserved previously published workflow ' + path)
    check(git('show', '-s', '--format=%P', event).split() == [first, validation], 'v2 ordered event parents')
    check(git('show', '-s', '--format=%P', validation) == source, 'v2 validation parent')
    validation_changes = set(git('diff', '--name-only', source, validation).splitlines())
    expected_validation_changes = {EXPECTED_WORKFLOW} | {CONTROL_DIR + '/' + n for n in CONTROL_FILES}
    check(validation_changes == expected_validation_changes, 'v2 exact validation control delta')
    check(git('diff', '--name-only', first, event) == EXPECTED_WORKFLOW, 'v2 workflow-only event')
    check(git('rev-parse', source + '^{tree}') == SOURCE_TREE and
          git('rev-parse', validation + '^{tree}') == q['validation_tree'] and
          git('rev-parse', source + ':' + v.RECORD + '/CANDIDATE_PINS.json') == PINS_BLOB,
          'v2 immutable trees and candidate pins')
    workflow = raw(first, CONTROL_DIR + '/CI_ACTIVATION_V2.yml')
    check(raw(event, EXPECTED_WORKFLOW) == raw(validation, EXPECTED_WORKFLOW) == workflow and
          git('rev-parse', event + ':' + EXPECTED_WORKFLOW) == q['workflow_blob'] and
          digest(workflow) == q['workflow_sha256'], 'v2 exact workflow bytes')
    freeze_path = v.HOST_NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/SOURCE_FREEZE_SUCCESSOR.json'
    freeze = raw(first, freeze_path)
    check(freeze == raw(BASELINE, freeze_path) and digest(freeze) == q['source_freeze_sha256'] ==
          '26defdac2a605204bd091e9a26b2962cf7c4392b6bf651bc29702ad60fd1c185',
          'v2 exact historical source freeze')
    frozen = json.loads(freeze)['qualification']
    check(set(frozen) == FROZEN_BASE_KEYS and all(q[k] == val for k, val in frozen.items()),
          'v2 all historical base freeze fields')
    old_ledger = raw(source, v.HOST_NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/successor_receipt_ledger_DRAFT.py')
    check(digest(old_ledger) == q['receiving_ledger_sha256'], 'v2 preserved historical receipt ledger bytes')
    check(set(q) == FROZEN_BASE_KEYS | {'validation', 'validation_tree', 'workflow_path', 'workflow_blob',
          'workflow_sha256', 'source_freeze_sha256', 'run_number', 'control_files',
          'readiness_contract_sha256', 'readiness_helper_sha256'}, 'v2 exact freeze fields')
    check(set(q['control_files']) == set(CONTROL_FILES), 'v2 exact versioned controls')
    rehearsal = new['control_v2_rehearsal']
    check(rehearsal['state'] == 'PASS' and rehearsal['synthetic_only'] is True and
          type(rehearsal['formal_runs']) is int and rehearsal['formal_runs'] == 0 and
          rehearsal['control_sha256'] == {n: q['control_files'][n]['sha256'] for n in CONTROL_FILES},
          'v2 exact rehearsed control bytes')
    for name in CONTROL_FILES:
        path = CONTROL_DIR + '/' + name
        entry = q['control_files'][name]
        check(set(entry) == {'sha256', 'blob'} and digest(raw(first, path)) == entry['sha256'] and
              raw(first, path) == raw(validation, path) and git('rev-parse', first + ':' + path) == entry['blob'],
              'v2 exact control bytes ' + name)
    check(q['readiness_contract_sha256'] == q['control_files']['READINESS_CONTRACT_V2.json']['sha256'] and
          q['readiness_helper_sha256'] == q['control_files']['hosted_runtime_v2.py']['sha256'],
          'v2 exact readiness freeze')
    check(type(q['run_number']) is int and q['run_number'] == 3 and
          type(envelope['job_id']) is int and envelope['job_id'] > 0 and
          isinstance(envelope['run'], str) and re.fullmatch(r'[1-9][0-9]*', envelope['run']) is not None and
          type(envelope['attempt']) is int and envelope['attempt'] == 1, 'v2 provider run and attempt identity')
    v.verify_spell_face_source_draft(source)
    v.verify_host_successor('9ae883029afe28e1969179b00343e2ebafc836e8')
    return current


def validate_runtime_environment(v, envelope):
    """Bind the actual runner environment before the frozen readiness audit."""
    q = envelope['qualification']
    expected = dict(GITHUB_ACTIONS='true', GITHUB_REPOSITORY='GodaPupa/argentum-batshit-test',
                    GITHUB_REF='refs/heads/' + v.CLEAN_BRANCH, GITHUB_EVENT_NAME='push',
                    GITHUB_SHA=envelope['event'], GITHUB_RUN_ID=envelope['run'], GITHUB_RUN_ATTEMPT='1',
                    GITHUB_RUN_NUMBER=str(q['run_number']), GITHUB_JOB='verify')
    v.check(all(os.environ.get(k) == val for k, val in expected.items()), 'v2 actual hosted environment')
    v.check(v.git('rev-parse', 'HEAD') == envelope['validation'], 'v2 exact validation checkout')


def validate_readiness(v, envelope):
    """Run the complete original readiness audit with v2-bound inputs."""
    validate_runtime_environment(v, envelope)
    first, q = envelope['first_parent'], envelope['qualification']
    runtime = Path(os.environ['RUNNER_TEMP']) / 'manual-host-requalification-runtime'
    helper = Path(os.environ['RUNNER_TEMP']) / 'manual-host-requalification-tools' / 'hosted_runtime.py'
    helper_bytes = v.raw(first, CONTROL_DIR + '/hosted_runtime_v2.py')
    v.check(helper.is_file() and not helper.is_symlink() and helper.read_bytes() == helper_bytes and
            v.digest(helper_bytes) == q['readiness_helper_sha256'], 'v2 exact readiness helper')
    contract = v.raw(first, CONTROL_DIR + '/READINESS_CONTRACT_V2.json')
    v.check((runtime / 'READINESS_CONTRACT.json').read_bytes() == contract and
            v.digest(contract) == q['readiness_contract_sha256'], 'v2 exact readiness contract')
    v.check(json.loads((runtime / 'RECOVERY_EVENT.json').read_bytes()) == envelope,
            'v2 exact runtime envelope')
    jobs = json.loads((runtime / 'GITHUB_JOB_DISCOVERY.json').read_bytes())
    matching = [j for j in jobs['jobs'] if j['name'] == 'verify' and
                j['run_id'] == int(envelope['run']) and j['head_sha'] == envelope['event'] and
                j['id'] == envelope['job_id'] and j['status'] == 'in_progress']
    v.check(jobs['total_count'] == 1 and len(matching) == 1, 'v2 original provider job discovery')
    spec = importlib.util.spec_from_file_location('_manual_v2_readiness', helper)
    v.check(spec is not None and spec.loader is not None, 'v2 readiness auditor import')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = module.audit_readiness(runtime, json.loads(contract), envelope)
    v.check(isinstance(result, dict) and result.get('state') == 'READINESS_AUDIT_PASS',
            'v2 hosted readiness passed')
