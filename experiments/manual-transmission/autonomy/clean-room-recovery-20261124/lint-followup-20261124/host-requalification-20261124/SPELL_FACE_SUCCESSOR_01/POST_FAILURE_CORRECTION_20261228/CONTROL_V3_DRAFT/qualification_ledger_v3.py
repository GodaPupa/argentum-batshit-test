"""Pure prospective freeze and attempt transitions; never publish or dispatch."""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import authority_v3 as a


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', *args], cwd=repo).decode().strip()


def raw(repo, ref, path):
    return subprocess.check_output(['git', 'show', ref + ':' + path], cwd=repo)


def freeze(repo, validation):
    """Derive controls from the immutable source-child validation object."""
    repo = Path(repo).resolve()
    source = git(repo, 'show', '-s', '--format=%P', validation)
    need(git(repo, 'show', '-s', '--format=%P', source) == a.OLD_SOURCE, 'exact source successor parent')
    changes = set(git(repo, 'diff', '--name-only', source, validation).splitlines())
    need(changes == {a.WORKFLOW} | {a.CONTROL_DIR + '/' + n for n in a.CONTROL_FILES},
         'exact versioned validation paths')
    controls = {}
    for name in a.CONTROL_FILES:
        path = a.CONTROL_DIR + '/' + name
        data = raw(repo, validation, path)
        need((repo / path).is_file() and not (repo / path).is_symlink() and
             (repo / path).read_bytes() == data, 'validation/worktree control mismatch ' + name)
        controls[name] = dict(sha256=sha(data), blob=git(repo, 'rev-parse', validation + ':' + path))
    workflow = raw(repo, validation, a.WORKFLOW)
    need(workflow == raw(repo, validation, a.CONTROL_DIR + '/CI_ACTIVATION_V3.yml'),
         'exact validation workflow copy')
    frozen_bytes = (repo / a.POST / 'SOURCE_FREEZE_V3.json').read_bytes()
    frozen = json.loads(frozen_bytes)
    need(frozen['schema'] == 'manual-transmission/post-failure-source-freeze/v1' and
         set(frozen['qualification']) == a.BASE_FREEZE_KEYS, 'exact source freeze fields')
    q = copy.deepcopy(frozen['qualification'])
    need(q['source'] == source and q['source_basis'] == a.OLD_SOURCE and q['candidate_index'] == '02' and
         q['source_tree'] == git(repo, 'rev-parse', source + '^{tree}') and q['binding_count'] == 382 and
         q['candidate_pins_blob'] == git(repo, 'rev-parse', source + ':' + a.PINS_PATH) and
         q['inventory_sha256'] == controls['INVENTORY_V3.json']['sha256'] and
         q['ordinary_total'] == 19447 and q['ordinary_skips'] == 43 and q['new_identity'] == a.NEW_IDENTITY,
         'exact corrected Candidate 02 source and inventory')
    q.update(validation=validation, validation_tree=git(repo, 'rev-parse', validation + '^{tree}'),
             workflow_path=a.WORKFLOW, workflow_blob=git(repo, 'rev-parse', validation + ':' + a.WORKFLOW),
             workflow_sha256=sha(workflow), source_freeze_sha256=sha(frozen_bytes), run_number=1,
             control_files=controls, readiness_contract_sha256=controls['READINESS_CONTRACT_V3.json']['sha256'],
             readiness_helper_sha256=controls['hosted_runtime_v3.py']['sha256'])
    need(set(q) == a.BASE_FREEZE_KEYS | a.FREEZE_EXTENSION_KEYS, 'complete prospective freeze')
    return q


def reserve(repo, current, q, rehearsal, pre_dispatch, provider):
    """Return a reservation proposal; caller separately publishes it by CAS."""
    result = copy.deepcopy(current)
    before_old = copy.deepcopy(result['java_pin_qualification_01'])
    new = result['post_failure_qualification_20261228']
    need(new['state'] == 'AUTHORIZED_PREPARATION' and new['attempt_id'] == a.ATTEMPT_ID and
         new['hosted_activations_authorized'] == 1 and new['hosted_activation_reservations'] == 0 and
         new['hosted_activations'] == new['qualification_starts'] == new['qualification_completions'] == 0,
         'new separately authorized grant is unspent')
    need(before_old['state'] == 'ORIGINAL_HOSTED_FAILURE_EVIDENCE_READBACK_VERIFIED' and
         before_old['hosted_activations'] == before_old['qualification_starts'] == 1,
         'old failed attempt remains spent')
    need(result['owner'] == result['lease']['owner'] and result['lease']['sole_source_writer'] is True and
         result['lease']['scheduled_executor_enabled'] is False and result['admitted'] is False and
         result['safeguards']['phase2_games'] == result['safeguards']['phase2_seeds'] == 0,
         'sole writer and no admission')
    need(provider == {'repository': 'GodaPupa/argentum-batshit-test', 'branch': a.BRANCH,
                      'active_branch_runs': 0, 'prior_run': 50243601761, 'prior_run_attempt': 1,
                      'prior_run_conclusion': 'failure', 'new_workflow_preexisting_runs': 0,
                      'new_workflow_next_run_number': 1, 'new_allowance_used': False},
         'fresh provider reconciliation')
    need(freeze(repo, q['validation']) == q, 'independently derived validation freeze')
    need(rehearsal['state'] == 'PASS' and rehearsal['synthetic_only'] is True and
         rehearsal['formal_runs'] == 0 and rehearsal['control_sha256'] ==
         {name: q['control_files'][name]['sha256'] for name in a.CONTROL_FILES}, 'exact rehearsed controls')
    need(pre_dispatch['path'] == a.POST + '/PRE_DISPATCH.json' and
         sha((Path(repo) / pre_dispatch['path']).read_bytes()) == pre_dispatch['sha256'], 'pre-dispatch report')
    new.update(state='QUALIFICATION_RESERVED', hosted_activation_reservations=1,
               source_freeze=copy.deepcopy(q), control_rehearsal=copy.deepcopy(rehearsal),
               pre_dispatch=copy.deepcopy(pre_dispatch))
    need(result['java_pin_qualification_01'] == before_old, 'prior attempt unchanged')
    return result


def observe_activation(repo, current, event, run, job):
    """Bind one actual provider run and job to the immutable reservation."""
    result = copy.deepcopy(current)
    new = result['post_failure_qualification_20261228']
    q = new['source_freeze']
    need(new['state'] == 'QUALIFICATION_RESERVED' and new['hosted_activation_reservations'] == 1 and
         new['hosted_activations'] == 0 and new['qualification_starts'] == 0, 'unspent reservation')
    parents = git(repo, 'show', '-s', '--format=%P', event).split()
    need(len(parents) == 2 and parents[1] == q['validation'] and
         json.loads(raw(repo, parents[0], a.NAMESPACE + '/CURRENT.json')) == current,
         'immutable reservation and ordered event parents')
    need(git(repo, 'diff', '--name-only', parents[0], event) == a.WORKFLOW and
         git(repo, 'rev-parse', event + ':' + a.WORKFLOW) == q['workflow_blob'], 'exact activation workflow')
    need(type(run['id']) is int and run['id'] > 0 and run['id'] not in
         (45695073375, 47622653167, 48003110102, 50243601761) and
         type(run['run_number']) is int and run['run_number'] == 1 and
         type(run['run_attempt']) is int and run['run_attempt'] == 1 and
         run['repository']['full_name'] == 'GodaPupa/argentum-batshit-test' and
         run['head_branch'] == a.BRANCH and run['head_sha'] == event and
         run['event'] == 'push' and run['path'] == a.WORKFLOW and
         run['status'] in ('queued', 'in_progress', 'completed'), 'exact new provider run')
    need(type(job['id']) is int and job['id'] > 0 and job['run_id'] == run['id'] and
         job['head_sha'] == event and job['name'] == 'verify' and
         job['status'] in ('queued', 'in_progress', 'completed') and
         'ubuntu-24.04' in job['labels'] and 'self-hosted' not in job['labels'], 'exact hosted verify job')
    new.update(state='ACTIVATION_OBSERVED', hosted_activations=1, qualification_starts=None,
               qualification_completions=None,
               activation=dict(event=event, first_parent=parents[0], run_id=run['id'], job_id=job['id'],
                               run_number=1, attempt=1, workflow_path=a.WORKFLOW))
    return result
