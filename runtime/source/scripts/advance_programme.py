#!/usr/bin/env python3
"""Regenerate or verify the private FFBBP task register without network access.

The P0 register and source map are fixed. Every modified inherited path retains its prior bytes separately.
A successful return code verifies traceability. It confers no release right.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
POLICY = "PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE"
CHANGES = {'ffbbp/__init__.py': {'current_sha256': 'c59c2a6b967483440de314847c89ef3ee7b77f4cc1271bd16bae9410f738da23',
                       'previous_sha256': '85b9510f8b1bdb25494fb83542fce08d38f913760c7038905fb0f91799f270c6',
                       'reason': 'Install complete resources and defer heavy imports until command dispatch.',
                       'tasks': ['B067']},
 'ffbbp/cli.py': {'current_sha256': '04b093ea916b3ff29401334147775b77dc72baf4c33f9abd89975ce853265a32',
                  'previous_sha256': 'de857bdb5ba2ffb244792e3975593a8dc9cf09ada8f39e4541f323963535a70d',
                  'reason': 'Install complete resources and defer heavy imports until command dispatch.',
                  'tasks': ['B067']},
 'ffbbp/continuous_influence_smc.py': {'current_sha256': '05e2acc072fb0fb6d2b063e694bafe2a2ee89a26db2a8520e7967634ee36c37b',
                                       'previous_sha256': 'c3fed07e750714ee97673d686891a9d9b54072ceec12de3147700973516dd419',
                                       'reason': 'Reuse rejection probabilities for identical sites within one '
                                                 'transition.',
                                       'tasks': ['B016', 'B019', 'B027']},
 'ffbbp/privacy.py': {'current_sha256': '11e09cda78be31c623ba1fa31c6bcf1cd2b829cc529ab17482eb84cecff7ce8b',
                      'previous_sha256': '6e7e52a3647443c1d12f69d02dbb78fb7a56d8e43e4359b2538eb06177d77238',
                      'reason': 'Bound encrypted integer scores using the common quantizer.',
                      'tasks': ['B060']},
 'ffbbp/r04_video_pipeline.py': {'current_sha256': '155df6aa59fbdeddf141d76536c76b6343e51e5c00e2d5bc1a58a17a25fc2891',
                                 'previous_sha256': '9f3868ba03682689a10825e674d8c515108942f5356095627f9fa9a099dd1a71',
                                 'reason': 'Pin the ordered R04 protocol independently and require full reference '
                                           'lengths.',
                                 'tasks': ['B035', 'B053']},
 'ffbbp/r90_native_owner.py': {'current_sha256': '172a6469cef1bc061da2db7167683bf1c0ae0c609eb9044c6f7555958538b8fb',
                               'previous_sha256': '5e635fb1e292288603df75b4ae08f51b3cc43b2f490b5479d5d5b47957d11cf3',
                               'reason': 'Verify consistent snapshots and preserve the original receipt on exact '
                                         'retries at capacity.',
                               'tasks': ['B004', 'B007', 'B050']},
 'ffbbp/r92_synthetic_service_v1.py': {'current_sha256': 'd58a7cf9871f4e508d45c12dca7264dd3c8b98610f1d6b2a2f8d4755848c4b98',
                                       'previous_sha256': '26252f649f8817e6ee38aa38ef7d474d02985674bf75e760df2b8b865ec6fa93',
                                       'reason': 'Verify consistent snapshots and preserve the original receipt on '
                                                 'exact retries at capacity.',
                                       'tasks': ['B004', 'B007', 'B050']},
 'ffbbp/u06b_native_adapters.py': {'current_sha256': 'dc1e7333deb5f4c22894e053ad436ba968326a00ab12fbfc8ec082a23b33ce18',
                                   'previous_sha256': 'b9d99201dd465bde45493e0affdf62aa932a1e53ce25ccc93d4f132b34672b8e',
                                   'reason': 'Refuse unavailable native dependencies explicitly.',
                                   'tasks': ['B025', 'B026']},
 'ffbbp/u06c_proposals.py': {'current_sha256': '852cacf97f4090692d223844d2639fb9bc7b1230798bebea6e1582104283a3f5',
                             'previous_sha256': '500f6bc3d976edfb0d0cad93a2fd3f8f5c1d6988bfd8360b08215be93fe40f9e',
                             'reason': 'Refuse unavailable native dependencies explicitly.',
                             'tasks': ['B025', 'B026']},
 'ffbbp/u07_joint_reference.py': {'current_sha256': '8e48ecdef54a08087b773d6ef2ccf6c88e2c64c7dbfe670575933c7699b1ce39',
                                  'previous_sha256': '3e8f72a3640a06d160e6cfa882ba2624c086d1f71547432c877a70986c7aa894',
                                  'reason': 'Return a split interval or explicit unavailability for positive-axis '
                                            'events.',
                                  'tasks': ['B028', 'B024']},
 'ffbbp/u08_co_journal.py': {'current_sha256': 'c0545d3e0439c3eb19955c04dc136cf808511cbc70227c97677e57ad3211ea47',
                             'previous_sha256': '023a9e119ec40b42d03645615343570b58e3e7c1dd343d21999dd412ba8f86bd',
                             'reason': 'Publish verified journals atomically and serve coherent verified views.',
                             'tasks': ['B007', 'B050']},
 'ffbbp/u08_co_wsgi.py': {'current_sha256': '8cb93ffad43895b2278997069ba6b73ed05001cce0575cccc70fef8e659b6b2a',
                          'previous_sha256': '23c7aea238688fce00b247508829c6af5ab2b021de97bc60ce3edc749e0e0ede',
                          'reason': 'Publish verified journals atomically and serve coherent verified views.',
                          'tasks': ['B007', 'B050']},
 'pyproject.toml': {'current_sha256': '2d341124975d2edc06efef3f1fe4900e019478a607823c46aa2da036cca3532d',
                    'previous_sha256': 'c75f6dd42db4d1a4c7f6baf82c5d793dd126c9dea43b13bb6731a381915a16c6',
                    'reason': 'Install complete resources and defer heavy imports until command dispatch.',
                    'tasks': ['B067']},
 'scripts/r04_campaign.py': {'current_sha256': '5d1880b6404d0e426887b03e9cdc062d76dc9e5ff7673a36e6562bb078858adc',
                             'previous_sha256': '6fd1e0e2eda606a336dc471f6d251edfd8c3432cfc10d5b4998bf0b9ddc60baf',
                             'reason': 'Pin the ordered R04 protocol independently and require full reference lengths.',
                             'tasks': ['B035', 'B053']},
 'scripts/u08_co_cli.py': {'current_sha256': 'a538b7379f0e9752868c5d62349b3b2ef51bec68e381ca44d3b020d09d3d4166',
                           'previous_sha256': 'e06b851709e25bdf4ee3a1369e22910861cc920a98bf9506b6ecf187b8edb4b7',
                           'reason': 'Publish verified journals atomically and serve coherent verified views.',
                           'tasks': ['B007', 'B050']},
 'tests/test_u07_count_operator.py': {'current_sha256': '4b1f3c62d0913eb50bd1a74a791b687819377bcfff577b73c86da9cff8f2ac5c',
                                      'previous_sha256': '26df36becef9596f7111bea1b0bb5845f11c41101384c44a969428f0d8d23667',
                                      'reason': 'Return a split interval or explicit unavailability for positive-axis '
                                                'events.',
                                      'tasks': ['B028', 'B024']}}
PINS = {
    "source/release/FULL_BACKLOG_CANONICAL.json": "6766bd1b3507e4e67e5ce59b28f0f0233e8a9ae134e64b50ef04a74e1f0a00a9",
    "source/release/P0_ACCEPTANCE_REGISTER.json": "070199b46845ee62d44b6e630b17b2a490a065bf06c0e0767dacafa0aab5f0f1",
    "records/programme_20261109.csv": "f48e34403df64605219de86309a291c0ebefcb5e6782cb9f04d0a64ac76e08b9",
    "records/programme_20261125.json": "a55e12467598cc212ef27216df4a708192975c9ae93ced434b80ed479fbdc79c",
    "records/programme_r93.json": "003bfec5ce666f38cdf83fd4d9ef79ab015198248f677cbdf4112a628ed6a091",
}
IDS = [f'B{i:03}' for i in range(1,69)] + [f'F{i:03}' for i in range(1,7)]
# Primary reason each exit is still open. The additional paths below supplement
# the *entire* historical path list. They are code or protocol references, never
# independent attestations.
ASSESSMENT = """B001|REVIEW|The selected R93 source map is reproducible. Freeze rights and final candidate provenance for every included component.|release/CURRENT_BRANCH_DISPOSITION.json release/R01_BRANCH_DISPOSITIONS.json @records/programme_r93.json
B002|EXTERNAL|The retained checkpoint lock identifies bytes. Obtain publisher lineage, training exposure, permissions and partition decisions by role.|release/R02_DETECTOR_LOCK.json @records/privacy_r97_requirements.json
B003|SOURCE|The native locks describe selected environments. Prove cold installation and ABI parity for every declared worker and accelerator.|release/U08B_NATIVE_GRAPH_LOCK.json release/U08_NATIVE_SOURCE_LOCKS.json
B004|SOURCE|R90 models availability at three fixed epochs. Reconcile sensor clocks and selection across all real acquisition profiles.|ffbbp/r90_native_contract.json
B005|SOURCE|Six registered profiles have separate owners. Resolve clocks and joint measures before sharing evidence across them.|release/P1_C1_CAPABILITY_MATRIX_R91_V2.json ffbbp/p1p2_r80_contract.py
B006|SOURCE|The evidence graph and local revision protocol constrain duplicate factors. Verify all derived transformations and retry paths under one source graph.|docs/D24BH_SOURCE_FACTOR_SUBDAG_MATH_AND_LIMITS.md ffbbp/advance_runtime.py
B007|EXTENSION|Atomic publication, coherent reads and verified retries protect the scoped journals. Qualify delayed events and recovery for the remaining posterior families.|ffbbp/advance_runtime.py @records/runtime_demo.json
B008|SOURCE|The local broker and R92 enforce typed roles. Establish host isolation and independent access tests for every worker.|ffbbp/u08b_profile_broker.py ffbbp/r92_synthetic_service_v1.py
B009|SOURCE|Discrete and continuous shared clock owners cover selected cases. Bind real calibration, out-of-order limits and refusals to each profile.|ffbbp/p1_d24bb_clock_owner.py ffbbp/p1_d24bc_continuous_owner.py
B010|SOURCE|Alternative generators exist. Independently administer held-out generator seeds and exclude truth from every inference route.|ffbbp_research_reference/n29_independent_generator.py
B011|SOURCE|Finite Janossy and Gaussian references supply constrained comparisons. Verify normalization and void probabilities across the complete admitted sensor set.|ffbbp/gaussian_multisensor_reference.py
B012|SOURCE|Gaussian trajectory and event code is present. Audit clutter, misses, simultaneous sensors and smoothing at the promised lag and scale.|ffbbp/gaussian_multisensor_pmbm.py
B013|SOURCE|The correlated residual law is a specific family. Establish joint nuisance calibration or explicitly reject every unsupported dependence structure.|ffbbp/p1p2_r74_contract.py
B014|SOURCE|Finite extent and multi-return references are present. Check full normalization and void mass on the intended real sensor model.|ffbbp/finite_extent_reference.py
B015|SOURCE|Assignment and smoothing components exist. Propagate truncation loss into branch and global guarantees under the frozen compute limit.|ffbbp/certificates.py
B016|SOURCE|The U05 population kernel provides a finite transition law. Verify birth, death and split-merge behavior across the advertised domain.|ffbbp/u05_joint.py
B017|SOURCE|Continuous responses and discrete groups are distinct. Verify gauge, background convention and posterior recovery at the selected scale.|ffbbp/continuous_influence.py
B018|EXTENSION|A discrete small-world comparison is available for the temporal extension. Extend independent parity to continuous responses and all joint marginals.|ffbbp_research_reference/u05_joint_reference.py ffbbp/advance_dynamic.py @records/dynamic.json
B019|EXTENSION|The new filter compares corrected proposals against finite path sums. Demonstrate scaling and rejuvenation across changing populations.|ffbbp/advance_dynamic.py @records/dynamic.json
B020|EXTENSION|Path-dependent measurements preserve history in the bounded experiment. Audit association, group and trajectory uncertainty in the full smoother.|ffbbp/advance_dynamic.py @records/dynamic.json
B021|SOURCE|Exposure, missingness and conditional multinomial marks have explicit laws. Validate acquisition units and marked-event calibration independently.|ffbbp/u07_count_laws.py ffbbp_research_reference/u07_independent_oracle.py
B022|EXTENSION|Scalar negative-binomial and two-cell Cox enclosures are available. General space-time integration and mesh error remain open.|ffbbp/u07_count_laws.py ffbbp/advance_bounds.py ffbbp/advance_bounds_pair.py @records/bounds.json
B023|SOURCE|The linear Gaussian reference carries a known operator. Demonstrate full-covariance evidence and unit calibration for the actual device.|ffbbp_research_reference/w4_operator_family.py
B024|EXTENSION|Quadratic Student-t cases have selected scalar and paired enclosures. Extend error and refusal coverage beyond those frozen cases.|ffbbp/u07_operator_laws.py ffbbp/advance_bounds.py @records/runtime_demo.json
B025|EXTENSION|The temporal residual is coupled to a path. The GP path validates the training role before dependency refusal. Qualify backend, objective and production range.|ffbbp/u06_exact_gp_contract.py ffbbp/u06b_native_adapters.py @parent/ffbbp/u06b_native_adapters.py ffbbp/advance_dynamic.py
B026|EXTENSION|Graph proposals compete with bootstrap at matched logical work. Revisions bind all sampler settings. Both native paths refuse missing dependencies. PyG memory, reset and support qualification remain open.|ffbbp/u06b_native_adapters.py @parent/ffbbp/u06b_native_adapters.py ffbbp/u06c_proposals.py @parent/ffbbp/u06c_proposals.py ffbbp/u06_graph_proposal_contract.py ffbbp/u08b_native_graph.py ffbbp/advance_dynamic.py
B027|EXTENSION|Common-law proposal tests exercise corrected weights. Qualify ancestry and rejuvenation under the entire joint target and workload.|ffbbp/u06c_filter.py ffbbp/advance_dynamic.py @records/dynamic.json
B028|EXTENSION|All 11 U07 cases have selected enclosures. V2 returns split intervals or unavailability for sign probabilities. B15 failed. Both B16 integrations on the frozen three-scan target met the numerical limits conditionally. General upstream TV, discretisation, formal implementation proof and external review remain open.|ffbbp/advance_bounds.py ffbbp/advance_bounds_pair.py ffbbp/advance_hermite.py ffbbp/advance_precision.py scripts/advance_precision.py @records/precision.json @records/precision_b15.json @records/precision_contract.json @records/precision_mpfr.json @records/precision_decimal.json @records/bounds.json @records/hermite.json @records/runtime_demo.json @records/programme_parent.json
B029|EXTENSION|The temporal kernel has a finite synthetic implementation. Verify actual geometry, positive semidefiniteness and conditioning across calibrated inputs.|ffbbp/advance_dynamic.py ffbbp/u06_exact_gp_contract.py
B030|EXTENSION|Six finite rivals have explicit prior masses. Obtain prospective priors and verify adequacy of the bank against the scientific domain.|ffbbp/advance_science.py ffbbp/advance_science_design.py @records/science_design.json @records/science_receipt.json @records/science_r83_fixture.json
B031|EXTENSION|Finite controls distinguish aliases from distinguishable observational laws. Qualify near-equivalence, abstention and reporting for the intended sources.|ffbbp/advance_science.py
B032|EXTENSION|The finite checker tests observation and next-block behavior. Independent Lean correspondence for the actual controlled model remains open.|ffbbp/finite_quotient.py ffbbp/advance_science.py
B033|SOURCE|The quotient and bridge distinguish actions. Bind each field-removal and sensor intervention to a verified changed-world law. Causal interpretation remains excluded.|ffbbp/finite_quotient.py
B034|EXTENSION|Exact comparisons now separate base rates, observation availability, marks and prior shift. Verify joint predictive comparability across every admitted experiment.|ffbbp/advance_science.py
B035|EXTERNAL|The RF-DETR Small core has a source and checkpoint lock. Obtain training exposure, rights and independent preprocessing and interface parity.|docs/R02_DETECTOR_CORE_SCOPE.md release/R02_DETECTOR_LOCK.json @records/privacy_r97_requirements.json
B036|INTERFACE|The synthetic interface was exercised. MMDetection qualification is absent. Prove native data and mask pipeline parity with the exact installed ABI and rights.|release/P0_ACCEPTANCE_REGISTER.json ffbbp/advance_conformance.py @records/conformance.json
B037|INTERFACE|The synthetic interface was exercised. Verify FastReID crops, colour handling, features and dependence on detector evidence using a licensed native checkpoint.|release/P0_ACCEPTANCE_REGISTER.json ffbbp/advance_conformance.py @records/conformance.json
B038|INTERFACE|The synthetic interface was exercised. Verify MMPose empty-input, joint visibility and covariance behavior against the native skeleton convention.|release/P0_ACCEPTANCE_REGISTER.json ffbbp/advance_conformance.py @records/conformance.json
B039|EXTERNAL|Development video provides an input route. Obtain independent pose and time metrology and propagate calibration uncertainty into the likelihood.|docs/R04_NATIVE_DEVELOPMENT_VIDEO_AND_LIMITS.md @records/programme_20261125.json
B040|SOURCE|The native ByteTrack contract is retained. Qualify reset, score handling and immutable inputs on the final worker and platform.|ffbbp/u08c_bytetrack.py release/U08C_BYTETRACK_NATIVE_LOCK.json
B041|INTERFACE|The synthetic interface was exercised. BoT-SORT requires native camera compensation, optional ReID parity, source permissions and measured isolated cost.|release/P0_ACCEPTANCE_REGISTER.json ffbbp/advance_conformance.py @records/conformance.json
B042|INTERFACE|The synthetic interface was exercised. OC-SORT needs an independent native every-frame test with empty detections, source immutability and sequence reset.|release/P0_ACCEPTANCE_REGISTER.json ffbbp/advance_conformance.py @records/conformance.json
B043|SOURCE|TrackEval has a source lock and development runner. Require hermetic native metric parity and separate label custody on the final study.|ffbbp/u08_native_eval.py release/U08_TRACKEVAL_SOURCE_LOCK.json
B044|EXTERNAL|Obtain raw JRDB scene permission and physical separation of observations, labels and source partitions.|release/P0_ACCEPTANCE_REGISTER.json
B045|EXTERNAL|Group evaluation needs independent raw-scene labels and unbiased partition and lineage metrics after B044.|release/P0_ACCEPTANCE_REGISTER.json
B046|EXTERNAL|The MOT intake is source-specific. Admit each additional domain with its own roles, time and space conventions and alignment evidence.|ffbbp/r01_mot_intake_bridge.py release/R04_DEVELOPMENT_VIDEO_PROTOCOL.json
B047|SOURCE|The supervisor has typed local work controls. Generalize grants and prevent budget authority from promoting scientific conclusions.|ffbbp/p1_c4_supervisor.py
B048|EXTERNAL|The local host policy and cgroup adapter need measured CPU, memory, GPU, deadline and concurrency enforcement on a delegated host.|ffbbp/p1_c4b_cgroup.py @records/privacy_r97_requirements.json
B049|EXTERNAL|Worker supervision is available. Verify cancellation, hard termination, source identity and failure recovery under independent host administration.|ffbbp/p1_c4b_supervisor.py @records/privacy_r97_requirements.json
B050|EXTENSION|The C/O journal has a bounded replay route. Test multi-worker restart, fault recovery and full posterior identity across every owner.|ffbbp/advance_runtime.py @records/runtime_demo.json
B051|SOURCE|The broker routes declared profiles. Evaluate resource-matched adaptive decisions, task utility and out-of-distribution refusal in each domain.|ffbbp/u08b_profile_broker.py
B052|EXTERNAL|Synthetic generators are available. Independent operators must freeze unseen alternatives, blind seeds and record the study before outcomes.|ffbbp_research_reference/n29_independent_generator.py @records/privacy_r97_requirements.json
B053|EXTERNAL|The video pipeline is development evidence. Require untouched licensed tracking scenes, isolated scoring and a matched compute protocol.|ffbbp/r04_video_pipeline.py @records/privacy_r97_requirements.json
B054|EXTERNAL|Use protected independent groups, memberships and lineage truth. Predeclare split and merge scores, nulls and calibration.|ffbbp/u05_joint.py @records/privacy_r97_requirements.json
B055|EXTERNAL|A finite control study cannot replace untouched world families. Freeze discrimination power, comparator bank and abstention criteria prospectively.|ffbbp/advance_science.py @records/privacy_r97_requirements.json
B056|EXTERNAL|The synthetic C/O reference needs a separate external study with calibrated exposure, operator and independent data.|ffbbp/u07_joint_reference.py @records/privacy_r97_requirements.json
B057|EXTENSION|Synthetic score checks specify a bounded design. Real coverage, calibration and false-alarm guarantees still depend on four separate studies.|ffbbp/advance_science.py
B058|EXTERNAL|Obtain delegated-host fault injection and stress receipts for concurrent budgets, stale results and unsupported workload refusal.|docs/P1_C4B_CGROUP_V2_HOST_BUDGETS_AND_QUALIFICATION.md @records/privacy_r97_requirements.json
B059|EXTERNAL|Offline signatures and return prechecks exist. Require independent administrators, tenant isolation, anti-rollback and off-host custody evidence.|ffbbp/r93_external_custody_v1.py ffbbp/advance_privacy_r97.py @records/privacy_audit.json
B060|EXTENSION|Finite capped counts have an output-specific privacy protocol. Resolve shortlist leakage, CKKS and independent cryptographic review separately.|ffbbp/advance_privacy.py @records/privacy_audit.json
B061|EXTERNAL|The replay environment and selected worker locks are recorded. Review transitive rights, binary provenance and final environment separately.|release/U08_NATIVE_SOURCE_LOCKS.json release/R02_DETECTOR_LOCK.json @records/environment.json @requirements-replay.txt
B062|REVIEW|The supplement distinguishes the historical B15 failure from the conditional B16 success on the same target. Complete the claim-by-claim mapping for the final paper.|@docs/supplement.tex @records/programme_parent.json @records/precision.json
B063|REVIEW|Selected new derivations are documented. Supply complete H/G/C/O algorithms, figures and finite-group proof at final source pins.|@docs/supplement.tex
B064|REVIEW|Supplement rows derive from local receipts. Regenerate the full result set from independently sealed study evidence including failures.|@records/precision.json @records/runtime_demo.json @records/privacy_audit.json @docs/supplement_tables.tex
B065|REVIEW|The 16-section historical manuscript and nine appendices differ from the planned 31-section edition. Complete primary references and editorial checks.|@records/programme_parent.json @docs/supplement.tex
B066|REVIEW|The historical paper and supplement have modular and one-file checks. The final edition still requires its canonical LuaLaTeX and Biber workflow.|@records/programme_parent.json @docs/supplement_standalone.tex
B067|REVIEW|An offline wheel smoke test covers the local research profile. Qualify the final dependencies and worker environments independently.|release/U08_NATIVE_SOURCE_LOCKS.json scripts/check_wheel.py wheel_build.py @requirements-replay.txt
B068|REVIEW|All tasks remain open under the P0 acceptance register. Independent evidence and final archive confirmation must precede any release.|release/P0_ACCEPTANCE_REGISTER.json @source/scripts/advance_programme.py
F001|REVIEW|The R93 ancestry is hash-checked. Retain the distinct research additions and require third-party reconstruction of the final scope.|release/CURRENT_BRANCH_DISPOSITION.json @records/programme_r93.json
F002|EXTENSION|Verified scalar journal replay is a specific contract. Compare every coordinate and prepared-state field for the full integrated posterior independently.|ffbbp/advance_runtime.py @records/runtime_demo.json
F003|REVIEW|Across 8,028 identities, development runs recorded 7,922 passes, 71 failures, 24 errors and 11 skips. Resolve discrepancies and rerun the entire final candidate independently.|@records/programme_20261125.json @records/regression.csv @records/regression.json @records/legacy109.json @records/portability.json @docs/regression.md @regression/verify.py @regression/run.py @regression/receipts.zip
F004|EXTERNAL|The R97 intake precheck cannot supply independent enrollment. Obtain externally anchored roles, clocks, decisions and authenticated anti-rollback records.|ffbbp/advance_privacy_r97.py @records/privacy_r97_requirements.json
F005|EXTENSION|This checker enforces the full task and dependency structure. All independent acceptances and explicit profile decisions are still required.|release/P0_ACCEPTANCE_REGISTER.json @source/scripts/advance_programme.py
F006|EXTERNAL|Static custody records leave critical source-body reviews, raw-scene coverage and measurement quality unresolved.|@records/programme_20261125.json @records/privacy_r97_requirements.json"""


def require(test, reason):
    if not test:
        raise ValueError(reason)


def read(root, rel):
    p = root / rel
    require(p.is_file() and p.resolve() == p and p.is_relative_to(root), 'missing or unsafe path ' + rel)
    return p.read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)+'\n').encode()


def check_changes(root, source):
    for rel, pin in CHANGES.items():
        require(source.get(rel) == pin['previous_sha256'], 'R93 binding ' + rel)
        require(sha(read(root, 'parent/'+rel)) == pin['previous_sha256'], 'wrong retained file ' + rel)
        require(sha(read(root, 'source/'+rel)) == pin['current_sha256'], 'wrong current file ' + rel)


def history(root):
    pins = {}
    for rel, expected in PINS.items():
        data = read(root, rel)
        require(sha(data) == expected, 'wrong pinned input ' + rel)
        pins[rel] = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig')))) if rel.endswith('.csv') else json.loads(data)
    plan, register, baseline, overlay, source = pins.values()
    require(len(source) == 2918, 'R93 path count')
    check_changes(root, source)
    for rel, digest in source.items():
        if rel not in CHANGES:
            require(sha(read(root, 'source/'+rel)) == digest, 'R93 mismatch ' + rel)
    require(set(register['tasks']) == set(IDS) and len(register['profiles']) == 13, 'P0 coverage')
    require(all(v['status'] == 'OPEN_UNQUALIFIED' for v in register['tasks'].values()), 'P0 status changed')
    require([r['id'] for r in baseline] == IDS and [r['id'] for r in overlay['requirements']] == IDS,
            'historical identity mismatch')
    return plan, register, baseline, overlay


def resolve_paths(row, new):
    files = ['source/' + s.split(' [')[0] for s in row['source_paths'].split('; ') if s]
    files += [s[1:] if s.startswith('@') else 'source/'+s for s in new.split()]
    references = {
        'B006': ['source/ffbbp/advance_dynamic.py', 'tests/test_incremental.py'],
        'B018': ['source/ffbbp/advance_batch.py', 'tests/test_batch.py'],
        'B019': ['source/ffbbp/advance_selection.py', 'source/scripts/advance_selection_study.py', 'records/selection.json'],
        'B026': ['source/ffbbp/advance_dynamic.py', 'tests/test_dynamic_memory.py'],
        'B028': ['source/ffbbp/advance_adaptive.py', 'records/adaptive.json'],
        'B050': ['source/ffbbp/advance_runtime.py', 'tests/test_contention.py'],
        'B051': ['source/ffbbp/advance_selection.py', 'tests/test_selection.py'],
        'B067': ['qualify.py', 'regression/r3/plan.json', 'regression/r3/compatibility.py',
                 'regression/r3/numerical.py', 'records/r3_results.json', 'records/wheel-smoke.json'],
    }
    files.extend(references.get(row['id'], ()))
    for path, replacement in CHANGES.items():
        if row['id'] in replacement['tasks']:
            files.extend(('source/'+path,'parent/'+path))
    return list(dict.fromkeys(files))


def row_data(plan, baseline, overlay):
    tasks = plan['tasks'] + plan['supplementary_tasks']
    graph = plan['dependency_graphs']['integrated_proposed']
    order = plan['dependency_graphs']['integrated_topological_order']
    require(len(order) == len(set(order)) == 74 and set(order) == set(IDS), 'task order')
    entries = [line.split('|') for line in ASSESSMENT.splitlines()]
    require([r[0] for r in entries] == IDS, 'current assessments missing or duplicated')
    require([t['id'] for t in tasks] == IDS and set(graph) == set(IDS), 'task mismatch')
    ancestors = {}
    for k in order:
        require(all(q in ancestors for q in graph[k]), 'cycle or invalid dependency')
        ancestors[k] = set(graph[k]).union(*(ancestors[q] for q in graph[k]))
    require(ancestors['B068'] == set(IDS)-{'B068'}, 'release bypass')
    rows = []
    for t, old, note, (k, kind, current, paths) in zip(tasks, baseline, overlay['requirements'], entries, strict=True):
        p = t['proposed_execution']
        o = t['original_requirement']
        before = o['requires'] if o else []
        extra = p['additional_dependencies']
        gates = [o['architecture_gate']] if o else t['architecture_gates']
        maths = (o or t)['mathematical_obligations']
        exit_text = o['exit_condition'] if o else '; '.join(p['acceptance_tests_and_oracles'])
        fields = {'id':k, 'title':t['title'], 'original_exit':exit_text, 'gate':'; '.join(gates),
                  'math':'; '.join(maths), 'original_dependencies':'; '.join(before),
                  'additional_dependencies':'; '.join(extra),
                  'required_evidence':'; '.join(p['completion_evidence_required'])}
        require(all(old[a] == v for a,v in fields.items()), 'crosswalk mismatch ' + k)
        require(set(graph[k]) == set(before + extra), 'dependency mismatch ' + k)
        require(note['baseline_status_2026_11_09'] == old['status'] and not note['full_acceptance_granted_here'],
                'overlay status mismatch ' + k)
        require([s['id'] for s in p['subtasks']] == [f'{k}.{i}' for i in range(1,6)], 'step IDs ' + k)
        require([s['sequence'] for s in p['subtasks']] == list(range(1,6)), 'step sequence ' + k)
        rows.append(dict(id=k, title=t['title'], status='OPEN_UNQUALIFIED',
            evidence_type=kind, current_scope_and_gap=current,
            evidence_paths=resolve_paths(old,paths), historical_status=old['status'],
            november_note=note['documentary_update'], november_source_ids=note['later_evidence_refs'],
            architecture=t['architecture_requirement_ids'], gates=gates, math=maths,
            original_exit=exit_text, original_dependencies=before, additional_dependencies=extra,
            topological_index=order.index(k)+1, incomplete_ancestors=len(ancestors[k]),
            work_packages=old['work_packages'], owner=old['owner_role'],
            required_evidence=p['completion_evidence_required'], subtasks=p['subtasks'],
            external_inputs=p['prerequisites']['external_inputs'],
            authority=p['acceptance_authority_role'], acceptance_tests=p['acceptance_tests_and_oracles'],
            failure_checks=p['negative_and_failure_checks'], independent_acceptance=False))
    for label, expected in [('architecture',{f'A{i:03}' for i in range(1,60)}),
                            ('math',{f'M{i:02}' for i in range(1,15)}),('gates',{f'E{i}' for i in range(10)})]:
        require({v for r in rows for v in r[label]} == expected, 'obligation coverage ' + label)
    return rows


def csv_report(rows):
    out = io.StringIO(newline='')
    fields = ('id title status evidence_type current_scope_and_gap original_exit evidence_paths '
              'required_evidence original_dependencies additional_dependencies topological_index '
              'incomplete_ancestors architecture gates math owner authority historical_status november_note').split()
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k:' | '.join(row[k]) if isinstance(row[k],list) else row[k] for k in fields})
    return out.getvalue().encode('utf-8-sig')


def compile_register(root):
    plan, register, baseline, overlay = history(root)
    rows = row_data(plan,baseline,overlay)
    assets = sorted({f for r in rows for f in r['evidence_paths']} | {
        'records/science_design.json', 'records/science_receipt.json', 'source/scripts/advance_programme_paper.py',
        'docs/supplement.pdf', 'records/programme_supplement.json', 'source/scripts/advance_programme_supplement.py', *PINS})
    current = {'schema':'FFBBP_RESEARCH_EXIT_REVIEW_1', 'policy':POLICY, 'as_of':'2026-12-12',
               'meaning':'Source and gap review. Paths are references only. Every exit remains unqualified.',
               'parent_inputs':PINS, 'r93_changes':[dict(path='source/'+k,parent='parent/'+k,**v) for k,v in CHANGES.items()], 'references_sha256':{f:sha(read(root,f)) for f in assets},
               'profiles':register['profiles'], 'gates':register['architecture_gates'],
               'math':register['mathematical_obligations'], 'task_count':len(rows),
               'subtask_count':sum(len(r['subtasks']) for r in rows), 'independent_acceptances':0,
               'remaining':IDS, 'tasks':rows}
    return {'records/programme.json':encode(current), 'records/programme.csv':csv_report(rows)}


def run(root=ROOT, build=False):
    root = root.resolve()
    expected = compile_register(root)
    if build:
        for name, content in expected.items():
            dest = root/name
            require(dest.resolve() == dest, 'unsafe output')
            dest.write_bytes(content)
    for name, data in expected.items():
        require(read(root,name) == data, 'register or linked evidence changed ' + name)
    return {'tasks':74, 'subtasks':370, 'profiles':13, 'inherited_paths':2918, 'in_place_unchanged':2918-len(CHANGES), 'parent_files_stored_separately':len(CHANGES),
            'independent_acceptances':0, 'policy':POLICY, 'validation':'TRACEABILITY_ONLY'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build',action='store_true',help='Regenerate both outputs after reviewing the candidate')
    parser.add_argument('--require-release',action='store_true',help='Always returns 2 on this research branch')
    args=parser.parse_args()
    try:
        print(json.dumps(run(build=args.build),sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as error:
        print(f'Refused {error}',file=sys.stderr)
        raise SystemExit(1)
    if args.require_release:
        raise SystemExit(2)
