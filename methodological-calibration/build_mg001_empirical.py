"""CC0. WO-M4b builder: writes fixtures/mg001_empirical.json and
EXPECTED_RESULTS_MG001_EMPIRICAL.json from Kimi's K1d transcription.

Expectations are written here before mg001.py is run on any of these inputs.
Values come only from K1d_TABLES_Kimi-K3.txt (JinnZ2/JinnZ2 d406f88), a Kimi
transcription that has not been checked against the Foken 2008 or Wilson 2002 PDFs.
"""
import copy, hashlib, json, sys
from pathlib import Path

K1D = Path(sys.argv[1]); OUT = Path(sys.argv[2])
K1D_SHA = hashlib.sha256(K1D.read_bytes()).hexdigest()
assert K1D_SHA == 'feb4ad9fba6ebc5c8bf1b635e4316ee085f1f72300bb226ab45f360683327df1', K1D_SHA
LINES = K1D.read_text(encoding='utf-8').splitlines()
SOURCE = 'Kimi transcription, not checked against PDFs'
SRC_REF = {'repository': 'JinnZ2/JinnZ2', 'commit': 'd406f88dc2329a865c8029a9f73b2aa27b0ecdb3',
           'path': 'audit/work-orders/2026-12-02/K1d_TABLES_Kimi-K3.txt', 'sha256': K1D_SHA,
           'transcriber': 'Kimi K3 (K3 Max), relayed by the repository owner 2026-12-02 15:11 CST',
           'checked_against_primary_pdf': False}
UNITS = 'percent_of_available_energy'


def verbatim(prefix):
    hits = [l for l in LINES if l.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]


def q(value, units, **kw):
    d = {'value': value, 'units': units}; d.update(kw); return d


# ---------------------------------------------------------------- source rows
foken_t2 = [  # experiment, reference, residual as printed, surface
    ('Müncheberg 1983 and 1984', 14), ('KUREX-88', 23), ('FIFE-89', 10), ('TARTEX-90', 33),
    ('KUREX-91', 33), ('LINEX-96/2', 20), ('LINEX-97/1', 32), ('LITFASS-98', 37),
    ('LITFASS-2003', '20-30')]
t2_rows = []
for name, residual in foken_t2:
    line = verbatim(name + ' |')
    cells = [c.strip() for c in line.split('|')]
    assert cells[2] == str(residual), (cells, residual)
    t2_rows.append({'experiment': cells[0], 'reference_as_printed': cells[1], 'surface': cells[3],
                    'residual': q(cells[2], '% of available energy',
                                  representation='RANGE_AS_PRINTED' if '-' in cells[2] else 'INTEGER_AS_PRINTED'),
                    'journal_page': 1352, 'verbatim_line': line})

t1_rows = []
for comp in ('Latent heat flux', 'Sensible heat flux', 'Net radiation',
             'Ground heat flux without storage', 'Storage term'):
    line = verbatim(comp + ' |'); c = [x.strip() for x in line.split('|')]
    t1_rows.append({'component': c[0], 'error': q(c[1], '%', representation='RANGE_AS_PRINTED'),
                    'energy': q(c[2], 'W m-2', representation='RANGE_AS_PRINTED',
                                note='Column header as transcribed: "Energy (W/m2)"; whether it is an error magnitude or a flux magnitude is not stated in the transcription.'),
                    'horizontal_scale': q(c[3], 'm'), 'height': q(c[4], 'm'),
                    'journal_page': 1351, 'verbatim_line': line})

t3 = [('BE1 Vielsalm', 93, 1), ('GE2 Tharandt', 92, 1), ('FR2 Les Landes', 89, 2),
      ('GE1 Waldstein-Weidenbrunnen', 77, 2), ('FR1 Hesse', 71, 2)]
t3_rows = []
for station, closure, fp in t3:
    line = verbatim(station + ' |'); c = [x.strip() for x in line.split('|')]
    assert c[2] == str(closure) and c[3] == 'class %d' % fp
    t3_rows.append({'station': c[0], 'surface': c[1], 'closure': q(c[2], '% (closure according to Aubinet et al. 2000, as printed)'),
                    'footprint_class': fp, 'journal_page': 1354, 'verbatim_line': line})
t3_note = verbatim('Note (text, p. 1353)')

W = 'Wilson 2002 aggregate block, Agric. For. Meteorol. 113:223-243'
wilson_rows = [
    {'row': 'OLS slope, all 50 site-years', 'condition': None,
     'value': q({'range': ['0.53', '0.99'], 'mean': '0.79', 'plus_minus': '0.01'}, 'dimensionless'), 'journal_page': '227'},
    {'row': 'OLS intercept', 'condition': None,
     'value': q({'range': ['-32.9', '36.9'], 'mean': '3.7', 'plus_minus': '2.0'}, 'W m-2'), 'journal_page': '227'},
    {'row': 'RMA slope / intercept', 'condition': None,
     'value': {'slope': q({'mean': '0.83', 'plus_minus': '0.01'}, 'dimensionless'),
               'intercept': q({'mean': '-1.4', 'plus_minus': '1.8'}, 'W m-2')}, 'journal_page': '227'},
    {'row': 'MM slope at assumed random error in (Rn - G - S)', 'condition':
        {'assumed_random_error_in_available_energy': q(['10', '20', '40', '50'], '%')},
     'value': q(['0.78', '0.82', '0.99', '1.17'], 'dimensionless', pairing='element-wise with condition list'), 'journal_page': '227'},
    {'row': 'Required random error in available energy for substantial closure improvement',
     'threshold': {'quantity': 'random error in available energy', 'comparator': '>', 'value': '20', 'units': '%'},
     'value': None, 'value_note': 'The source row states a threshold only; no separate measured value.', 'journal_page': '227'},
    {'row': 'Mean annual EBR', 'condition': None,
     'value': q({'mean': '0.84', 'range': ['0.34', '1.69']}, 'dimensionless'), 'journal_page': '227-228'},
    {'row': 'Daytime OLS slope (Rn > 0)',
     'threshold': {'quantity': 'net radiation Rn', 'comparator': '>', 'value': '0', 'units': 'W m-2'},
     'value': q({'mean': '0.80', 'plus_minus': '0.02', 'range': ['0.56', '0.97']}, 'dimensionless'), 'journal_page': '228'},
    {'row': 'Nighttime OLS slope (Rn < 0)',
     'threshold': {'quantity': 'net radiation Rn', 'comparator': '<', 'value': '0', 'units': 'W m-2'},
     'value': q({'mean': '0.35', 'plus_minus': '0.03', 'range': ['-0.04', '0.69'], 'mean_r2': '0.11'}, 'dimensionless'), 'journal_page': '228'},
    {'row': 'Night summed EBR (all sites combined)', 'condition': None,
     'value': q('0.54', 'dimensionless'), 'journal_page': '228'},
    {'row': 'OLS slope below vs above annual median friction velocity u*',
     'threshold': {'quantity': 'friction velocity u*', 'comparator': 'below vs above', 'value': 'annual median (value not given)', 'units': 'm s-1'},
     'value': q({'below_median': '0.73', 'above_median': '0.81', 'site_years_significantly_greater_above': '41 of 50'}, 'dimensionless'),
     'journal_page': '229'},
    {'row': 'Nocturnal data with u* < 0.25',
     'threshold': {'quantity': 'friction velocity u*', 'comparator': '<', 'value': '0.25', 'units': 'm s-1'},
     'value': {'quantity': 'OLS slope', 'comparator': '<', 'value': '0.50', 'units': 'dimensionless', 'scope': 'all site-years'},
     'units_as_transcribed': 'm s-1',
     'units_note': 'K1d units note (Claude, JinnZ2 d406f88): the transcribed units column belongs to the threshold, not the slope value. Kimi text left as delivered.',
     'journal_page': '230'},
    {'row': 'Seasonal mean OLS slope (19 site-years)', 'condition': None,
     'value': q({'Jan-Feb': '0.66', 'Jul-Aug': '0.80'}, 'dimensionless'), 'journal_page': '231'},
    {'row': 'Storage (S) effect, tall vegetation (26 site-years)', 'condition': None,
     'value': {'slope_change': q('+7', '% on slope'), 'intercept_change': q({'from': '2.1', 'to': '-0.8'}, 'W m-2')}, 'journal_page': '228'},
    {'row': 'Soil heat flux (G) effect, grassland/agricultural/chaparral', 'condition': None,
     'value': q('~ +20', '% on slope'), 'journal_page': '228'},
    {'row': 'r2 range, OLS all site-years', 'condition': None,
     'value': {'lower': '0.64', 'upper': None, 'upper_status': 'VOID: MISSING - render truncation (as transcribed)'}, 'journal_page': '227'},
    {'row': 'Per-site rows (Wilson Tables 1-2)', 'condition': None,
     'value': None, 'value_status': 'VOID: MISSING - image-only in render (as transcribed)', 'journal_page': '226-227'},
]
for r in wilson_rows:
    r['verbatim_line'] = verbatim(r['row'].split(' (')[0] if r['row'].startswith('MM slope') else r['row'])
    r['source_block'] = W


# ---------------------------------------------------------------- case builder
WIN = {'start': '0', 'end': '1', 'physical_units': 'source_reporting_period',
       'coverage_fraction': '1', 'gaps': []}
WIN_NOTE = ('The window is defined as the period over which the source reports this value. '
            'Data coverage within that period is not in the transcription; closure coverage is therefore not established.')


def meas(mid, value, lo, hi, resolution, src, status, coverage):
    return {'measurement_identifier': mid, 'value': value, 'physical_units': UNITS,
            'uncertainty': {'representation': 'ABSOLUTE_INCLUSIVE_INTERVAL', 'interval': [lo, hi],
                            'includes_quantization': True, 'coverage': coverage},
            'measurement_resolution': resolution, 'detection_sensitivity': None, 'sampling_interval': '1',
            'observation_window': copy.deepcopy(WIN),
            'calibration_record': {'status': status, 'bias_correction_applied': False, 'systematic_bias_bounds': None},
            'source_reference': src, 'data_origin': 'EMPIRICAL', 'evidence_classification': 'DERIVED'}


def obs(oid, observable, coeffs, kind, roots, mid=None):
    return {'observation_identifier': oid, 'observable_identifier': observable,
            'coefficients': coeffs, 'offset': '0',
            'measured_from': {'kind': kind, **({'measurement_identifier': mid} if mid else {})},
            'physical_units': UNITS, 'lineage_roots': roots, 'transformation_parents': [],
            'coverage': 'COVERAGE_NOT_ESTABLISHED', 'observation_window': copy.deepcopy(WIN),
            'admissible_for_analysis': True}


def cand(cid, values, params, assumptions, refs, constraints=()):
    return {'candidate_identifier': cid, 'parameter_values': values,
            'mechanism_equations': [{'observable_identifier': 'residual',
                                     'coefficients': {p: '1' for p in params['residual']}, 'offset': '0'}],
            'parameter_domains_reference': 'model.parameter_domains',
            'physical_feasibility_constraints': list(constraints),
            'expected_observable_consequences': {'prediction_rule': 'LINEAR_COEFFICIENT_DOT_PARAMETER_VECTOR',
                                                 'observable_equations_reference': 'observations'},
            'candidate_specific_assumptions': assumptions,
            'mechanism_components': {p: p for p in params['all']},
            'candidate_provenance': {'origin': 'BRANCH_DECLARED_BY_FIXTURE_BUILDER_FROM_TRANSCRIBED_SOURCE',
                                     'evidence_classification': 'PROPOSED', 'data_origin': 'EMPIRICAL',
                                     'source_references': refs}}


def request(param, all_params, cv, resolution='1', half='1/2', note=None):
    r = {'parameter_identifier': param, 'coefficients': {p: '1' if p == param else '0' for p in all_params},
         'required_resolution': resolution, 'required_uncertainty_half_width': half,
         'observation_window': copy.deepcopy(WIN), 'control_volume_identifier': cv,
         'required_independence': 'NO_SHARED_UPSTREAM_DATA_WITH_CURRENT_BALANCE',
         'execution_status': 'NOT_EXECUTED', 'evidence_classification': 'PROPOSED'}
    if note:
        r['description'] = note
    return r


def base_case(cv, boundary, inflow_src, outflow_value, outflow_src, params, domains, residual_params,
              observations, measurements_extra, candidates, unrepresented, omitted, unbounded,
              independence, requests, source_nodes, edges, scope, case_id):
    lo = str(int(outflow_value) * 2 - 1) + '/2'; hi = str(int(outflow_value) * 2 + 1) + '/2'
    ms = [meas('m-available-energy', '100', '100', '100', '0', inflow_src, 'NORMALIZATION_DENOMINATOR',
               'EXACT_BY_DEFINITION: residual is printed as a percentage of available energy'),
          meas('m-turbulent-flux-sum', outflow_value, lo, hi, '1', outflow_src, 'DERIVED_FROM_PRINTED_INTEGER',
               'PRINTED_INTEGER_QUANTIZATION_ONLY: component measurement error is not inside this interval; it is a candidate term'),
          meas('m-accumulation', '0', '0', '0', '0', inflow_src, 'NOT_SEPARATELY_REPORTED',
               'NOT_REPORTED_IN_TRANSCRIBED_TABLE: entered as 0 in the balance; storage is carried as a candidate term where declared')]
    ms += measurements_extra
    return {
        'input_schema_version': 1, 'instrument_identifier': 'SIM-MG-001', 'data_origin': 'EMPIRICAL',
        'evidence_classification': 'DERIVED', 'source': SOURCE, 'transcription_source': SRC_REF,
        'quantity': {'name': 'energy_balance_residual_as_fraction_of_available_energy', 'physical_units': UNITS,
                     'dimensions': {'ratio_of_energy_flux_densities': 1}, 'unit_scale_to_reference': '1/100'},
        'control_volume': {'control_volume_identifier': cv, 'spatial_boundary': boundary,
                           'observation_window': copy.deepcopy(WIN), 'observation_window_note': WIN_NOTE,
                           'storage_representation': 'NOT_SEPARATELY_REPORTED',
                           'quantity_being_balanced': 'available energy (Rn - G) against turbulent fluxes (H + LE)',
                           'unobserved_conditions': ['Data coverage within the reporting period is not in the transcription.',
                                                     'Per-component measurements (Rn, G, H, LE) are not in the transcription.']},
        'balance': {'sign_convention': 'INFLOW_MINUS_OUTFLOW_MINUS_ACCUMULATION',
                    'inflow_measurement_identifiers': ['m-available-energy'],
                    'outflow_measurement_identifiers': ['m-turbulent-flux-sum'],
                    'accumulation_measurement_identifier': 'm-accumulation',
                    'boundary_flow_inventory': [
                        {'flow_identifier': 'available_energy', 'role': 'INFLOW', 'measurement_identifier': 'm-available-energy', 'coverage': 'COVERAGE_NOT_ESTABLISHED'},
                        {'flow_identifier': 'turbulent_flux_sum', 'role': 'OUTFLOW', 'measurement_identifier': 'm-turbulent-flux-sum', 'coverage': 'COVERAGE_NOT_ESTABLISHED'}],
                    'known_unmeasured_exchanges': [{'term_identifier': t, 'value': None, 'coverage': 'UNOBSERVED'} for t in unrepresented],
                    'apply_calibration_corrections': False,
                    'derivation': 'Turbulent flux sum = 100 - printed residual (or printed closure), in % of available energy. DERIVED by the fixture builder.'},
        'measurements': ms,
        'model': {'model_class': 'LINEAR_ADDITIVE', 'parameter_identifiers': params,
                  'parameter_domains': domains, 'parameter_physical_units': {p: UNITS for p in params},
                  'observable_variables': ['residual'] + [o['observable_identifier'] for o in observations[1:]],
                  'residual_coefficients': {p: '1' if p in residual_params else '0' for p in params}, 'offset': '0',
                  'nullspace_applicability': 'DECLARED_LINEAR_MODEL_ONLY',
                  'unrepresented_terms': [{'term_identifier': t, 'description': d, 'value': None, 'coverage': 'UNOBSERVED'}
                                          for t, d in unrepresented.items()],
                  'scope': scope},
        'observations': observations,
        'candidate_inventory': {'inventory_boundary': 'OPEN_ENDED', 'completeness_verified': False,
                                'candidates': candidates, 'omitted_mechanisms': omitted},
        'uncertainty_model': {'propagation': 'SIGNED_INTERVAL_ARITHMETIC', 'representation': 'CONDITIONAL_INTERVAL',
                              'conditional_on': ['Printed-value quantization only (half a printed unit).',
                                                 'No statistical confidence level is implied.'],
                              'systematic_coverage_complete': False, 'unbounded_systematic_terms': unbounded,
                              'covariance': {'status': 'NOT_ESTABLISHED_NOT_REQUIRED_FOR_INTERVAL_BOUNDS', 'blocks': []},
                              'repeated_observation_noise_model': 'NO_STATISTICAL_NOISE_REDUCTION_ASSUMPTION'},
        'discrimination': {'closure_policy': {'rule': 'RESIDUAL_INTERVAL_INTERSECTS_ZERO_SENSITIVITY_BAND',
                                              'zero_sensitivity_band': ['-1/2', '1/2'], 'physical_units': UNITS,
                                              'window': copy.deepcopy(WIN), 'coverage_established': False},
                           'practical_pair_rule': 'EXCLUSION_UNDER_INCLUSIVE_INTERVAL_AND_ADEQUATE_PHYSICAL_RESOLUTION',
                           'select_by_smallest_nominal_error': False,
                           'independent_source_declarations': independence,
                           'interventions': [], 'sham_interventions': [],
                           'intervention_coverage': 'NO_INTERVENTION_EXECUTED', 'observation_requests': requests},
        'assertion_requests': [{'assertion_identifier': case_id + '-U01', 'required_channels': ['MG001-C%02d' % i for i in range(1, 10)],
                                'kind': 'ANALYSIS_PREREQUISITE_REQUEST', 'request_identifier': 'REQ-ALL-CHANNELS'}],
        'provenance': {'origin': 'TRANSCRIBED_PUBLICATION_TABLE_VIA_KIMI', 'evidence_classification': 'DERIVED',
                       'data_origin': 'EMPIRICAL', 'source_nodes': source_nodes, 'dependency_edges': edges,
                       'transcription_source': SRC_REF},
    }


def A(case, n, channel, path, expected, op='equal'):
    return {'assertion_identifier': '%s-A%02d' % (case, n), 'channel_identifier': channel,
            'path': path, 'operator': op, 'expected': expected}


def common_assertions(case, start, residual):
    a, n = [], start
    for ch, path, exp in [
            ('execution_status', 'execution_status', 'EXECUTED'),
            ('MG001-C01', 'channels.MG001-C01.measured_value', residual),
            ('MG001-C01', 'channels.MG001-C01.physical_units', UNITS),
            ('MG001-C02', 'channels.MG001-C02.measured_value.residual_interval', ['%d/2' % (2 * residual - 1), '%d/2' % (2 * residual + 1)]),
            ('MG001-C02', 'channels.MG001-C02.measured_value.systematic_coverage_complete', False),
            ('MG001-C03', 'channels.MG001-C03.outcome_status', 'VOID'),
            ('MG001-C03', 'channels.MG001-C03.measured_value', None),
            ('MG001-C08', 'channels.MG001-C08.measured_value.inventory_boundary', 'OPEN_ENDED'),
            ('MG001-C08', 'channels.MG001-C08.measured_value.unique_physical_attribution_established', False),
            ('MG001-C08', 'channels.MG001-C08.outcome_status', 'OPEN_INVENTORY_UNRESOLVED'),
            ('MG001-C09', 'channels.MG001-C09.evidence_classification', 'PROPOSED'),
            ('MG001-C09', 'channels.MG001-C09.outcome_status', 'PROPOSED_NOT_EXECUTED')]:
        a.append(A(case, n, ch, path, exp)); n += 1
    return a, n


fixtures, expected = [], []

# ---------------- E01: Foken Table 2, one case per point-valued row
P1 = ['E', 'S', 'T']
D1 = {p: {'lower': '-100', 'upper': '100'} for p in P1}
UNREP1 = {'U': 'Other contributions not represented (for example landscape-scale eddies beyond T, or terms Foken lists that are not split out here).'}
OMIT = [{'term_identifier': 'U', 'description': 'Foken 2008 candidate terms as relayed in the K1b/K1d notes (storage, instrument bias, advection, landscape-scale eddies) are only partly split out here; no value invented.'}]
cases, exp_cases = [], []
for row in t2_rows:
    if row['residual']['representation'] != 'INTEGER_AS_PRINTED':
        continue
    r = int(row['residual']['value'])
    slug = row['experiment'].split(' ')[0].replace('/', '-').replace('ü', 'ue')
    cid = 'MG001-E01-' + slug
    src = 'SRC-K1D-FOKEN-T2-' + slug
    nodes = [{'source_identifier': src, 'kind': 'TRANSCRIBED_TABLE_ROW', 'evidence_classification': 'DERIVED',
              'verbatim_line': row['verbatim_line']},
             {'source_identifier': 'SRC-NORMALIZATION', 'kind': 'EXACT_REFERENCE', 'evidence_classification': 'DERIVED'}]
    inp = base_case('CV-FOKEN-T2-' + slug, 'Experiment site(s) as named in Foken 2008 Table 2: %s (%s); surface: %s.' % (row['experiment'], row['reference_as_printed'], row['surface']),
                    'SRC-NORMALIZATION', str(100 - r), src, P1, D1, P1,
                    [obs('OBS-RESIDUAL', 'residual', {p: '1' for p in P1}, 'BALANCE', [src])], [],
                    [cand('K-E', {'E': str(r), 'S': '0', 'T': '0'}, {'residual': P1, 'all': P1},
                          ['Measurement-error branch alone: aggregate component error E carries the whole residual.',
                           'Table 2 gives no per-campaign error bound, so E is bounded only by the declared domain.'], [src]),
                     cand('K-S', {'E': '0', 'S': str(r), 'T': '0'}, {'residual': P1, 'all': P1},
                          ['Storage branch alone: unmeasured heat storage S carries the whole residual.'], [src]),
                     cand('K-T', {'E': '0', 'S': '0', 'T': str(r)}, {'residual': P1, 'all': P1},
                          ['Transport branch alone: advection / landscape-scale transport T carries the whole residual.'], [src])],
                    UNREP1, OMIT, ['E', 'S', 'T', 'U'], [],
                    [request(p, P1, 'CV-FOKEN-T2-' + slug) for p in P1], nodes,
                    [{'from': 'OBS-RESIDUAL', 'to': src, 'relationship': 'DERIVED_FROM'}],
                    'Attribution of the printed residual among E, S, T only, conditional on the declared single balance equation.', cid)
    inp['source_row'] = row
    cases.append({'case_identifier': cid, 'input': inp})
    a, n = common_assertions(cid, 1, r)
    for cand_id in ('K-E', 'K-S', 'K-T'):
        a.append(A(cid, n, 'MG001-C04', 'channels.MG001-C04.measured_value.records.%s.status' % cand_id, 'COMPATIBLE')); n += 1
    for path, exp in [('channels.MG001-C04.measured_value.unique_within_inventory', None)]:
        a.append(A(cid, n, 'MG001-C04', path, exp)); n += 1
    for path, exp in [('channels.MG001-C05.measured_value.structural_status', 'NON_IDENTIFIABLE_WITHIN_DECLARED_MODEL'),
                      ('channels.MG001-C05.measured_value.rank', 1), ('channels.MG001-C05.measured_value.nullity', 2)]:
        a.append(A(cid, n, 'MG001-C05', path, exp)); n += 1
    a.append(A(cid, n, 'MG001-C06', 'channels.MG001-C06.measured_value.practical_status', 'NOT_DISCRIMINATED')); n += 1
    exp_cases.append({'case_identifier': cid, 'assertions': a})
fixtures.append({'fixture_identifier': 'MG001-E01', 'title': 'Foken 2008 Table 2: low-vegetation residuals, one case per point-valued row',
                 'evidence_classification': 'DERIVED', 'data_origin': 'EMPIRICAL', 'source': SOURCE,
                 'source_references': [SRC_REF], 'cases': cases,
                 'not_represented_rows': [{'row': r['experiment'], 'reason': 'RANGE_VALUE_AS_PRINTED: residual "%s" is a range, not a point; no nominal value is chosen for it.' % r['residual']['value'], 'verbatim_line': r['verbatim_line']}
                                          for r in t2_rows if r['residual']['representation'] != 'INTEGER_AS_PRINTED']})
expected.append({'fixture_identifier': 'MG001-E01', 'cases': exp_cases,
                 'expectation_basis': ['Work order WO-M4b: residual preserved as unattributed; inventory boundary reported (C08).',
                                       'DERIVED (Perplexity, before running): Table 2 has no per-campaign error data, so within E01 the measurement-error branch K-E is not excluded. The work order\'s "cannot carry it alone" expectation is tested in MG001-E02, where Wilson\'s numbers exist.']})

# ---------------- E02: Wilson aggregate, measurement-error branch against MM slopes
P2 = ['E', 'X']
cases, exp_cases = [], []
for tag, residual, e_max, basis in [
        ('ols-baseline', 21, 3, 'Residual 21 = (1 - OLS slope 0.79) x 100. E upper bound 3 = (MM slope 0.82 at 20% assumed random error - OLS slope 0.79) x 100. Mixes OLS and MM estimators.'),
        ('mm-baseline', 22, 4, 'Residual 22 = (1 - MM slope 0.78 at 10% assumed random error) x 100. E upper bound 4 = (0.82 - 0.78) x 100: closure gained by raising assumed random error from 10% to 20%. One estimator throughout.')]:
    cid = 'MG001-E02-' + tag
    src = 'SRC-K1D-WILSON-AGG'
    nodes = [{'source_identifier': src, 'kind': 'TRANSCRIBED_AGGREGATE_BLOCK', 'evidence_classification': 'DERIVED',
              'verbatim_lines': [wilson_rows[0]['verbatim_line'], wilson_rows[3]['verbatim_line'], wilson_rows[4]['verbatim_line']]},
             {'source_identifier': 'SRC-K1D-FOKEN-T1', 'kind': 'TRANSCRIBED_TABLE', 'evidence_classification': 'DERIVED',
              'verbatim_lines': [r['verbatim_line'] for r in t1_rows]},
             {'source_identifier': 'SRC-NORMALIZATION', 'kind': 'EXACT_REFERENCE', 'evidence_classification': 'DERIVED'}]
    D2 = {'E': {'lower': '0', 'upper': str(e_max)}, 'X': {'lower': '-100', 'upper': '100'}}
    inp = base_case('CV-WILSON-50SY', 'Wilson et al. 2002: 22 FLUXNET sites, 50 site-years, aggregate regression of turbulent flux on available energy.',
                    'SRC-NORMALIZATION', str(100 - residual), src, P2, D2, P2,
                    [obs('OBS-RESIDUAL', 'residual', {'E': '1', 'X': '1'}, 'BALANCE', [src])], [],
                    [cand('W-E', {'E': str(residual), 'X': '0'}, {'residual': P2, 'all': P2},
                          ['Measurement-error branch alone: random error in available energy carries the whole residual.'], [src]),
                     cand('W-EMAX-X', {'E': str(e_max), 'X': str(residual - e_max)}, {'residual': P2, 'all': P2},
                          ['Random error at the top of Foken Table 1 (20%) takes its maximum share; the rest X stays unattributed.'], [src, 'SRC-K1D-FOKEN-T1']),
                     cand('W-X', {'E': '0', 'X': str(residual)}, {'residual': P2, 'all': P2},
                          ['No random-error share; the whole residual is unattributed X.'], [src])],
                    {'U': 'Contributions outside E and X as declared; X itself is an unattributed remainder, not a mechanism.'},
                    [{'term_identifier': 'X', 'description': 'Unattributed remainder: storage, advection, landscape-scale eddies, systematic bias and others are not separated.'}],
                    ['X', 'U'], [],
                    [request('X', P2, 'CV-WILSON-50SY', note='Separate the unattributed remainder X into named terms; not available from the aggregate block.')],
                    nodes, [{'from': 'OBS-RESIDUAL', 'to': src, 'relationship': 'DERIVED_FROM'}],
                    'Share of the aggregate residual that random error in available energy can carry, at assumed errors up to Foken Table 1\'s 20% upper end.', cid)
    inp['comparison_fields'] = {
        'table1_component_error': {'value_range': ['5', '20'], 'units': '%', 'source_row': 'Foken 2008 Table 1, latent/sensible heat flux and net radiation', 'note': 'Ground heat flux and storage rows are 20-50%; they are not used for the E bound.'},
        'wilson_required_random_error': {'threshold': {'comparator': '>', 'value': '20', 'units': '%'}, 'value': None, 'source_row': wilson_rows[4]['verbatim_line']},
        'mm_slope_at_assumed_error': {'condition_units': '%', 'value_units': 'dimensionless', 'pairs': [['10', '0.78'], ['20', '0.82'], ['40', '0.99'], ['50', '1.17']]},
        'e_upper_bound': {'value': str(e_max), 'units': UNITS, 'derivation': basis},
        'mapping_assumption': 'Closure shortfall in % of available energy is read as (1 - slope) x 100; the intercept (mean 3.7 W m-2) is ignored. DERIVED by the fixture builder.'}
    cases.append({'case_identifier': cid, 'input': inp})
    a, n = common_assertions(cid, 1, residual)
    for path, exp in [('channels.MG001-C04.measured_value.records.W-E.status', 'INCOMPATIBLE_WITH_DECLARED_MODEL'),
                      ('channels.MG001-C04.measured_value.records.W-E.exclusions.0.reason_code', 'PARAMETER_OUTSIDE_DOMAIN'),
                      ('channels.MG001-C04.measured_value.records.W-E.exclusions.0.evidence_reference', 'model.parameter_domains.E'),
                      ('channels.MG001-C04.measured_value.records.W-EMAX-X.status', 'COMPATIBLE'),
                      ('channels.MG001-C04.measured_value.records.W-X.status', 'COMPATIBLE'),
                      ('channels.MG001-C04.measured_value.compatible_candidate_identifiers', ['W-EMAX-X', 'W-X']),
                      ('channels.MG001-C04.measured_value.unique_within_inventory', None)]:
        a.append(A(cid, n, 'MG001-C04', path, exp)); n += 1
    for path, exp in [('channels.MG001-C05.measured_value.structural_status', 'NON_IDENTIFIABLE_WITHIN_DECLARED_MODEL'),
                      ('channels.MG001-C05.measured_value.rank', 1), ('channels.MG001-C05.measured_value.nullity', 1)]:
        a.append(A(cid, n, 'MG001-C05', path, exp)); n += 1
    a.append(A(cid, n, 'MG001-C06', 'channels.MG001-C06.measured_value.practical_status', 'NOT_DISCRIMINATED')); n += 1
    exp_cases.append({'case_identifier': cid, 'assertions': a})
fixtures.append({'fixture_identifier': 'MG001-E02', 'title': 'Wilson 2002 aggregate: measurement-error branch against Foken Table 1 errors and Wilson MM slopes',
                 'evidence_classification': 'DERIVED', 'data_origin': 'EMPIRICAL', 'source': SOURCE,
                 'source_references': [SRC_REF], 'cases': cases})
expected.append({'fixture_identifier': 'MG001-E02', 'cases': exp_cases,
                 'expectation_basis': ['Work order WO-M4b: measurement-error branch cannot carry the residual alone (Table 1 errors 5-20% vs Wilson >20% required); residual preserved as unattributed; inventory boundary reported (C08).',
                                       'Two baselines (OLS and MM) so the result does not rest on one estimator choice.']})

# ---------------- E03: Foken Table 3, class-1 x class-2 station pairs
P3 = ['R0', 'F', 'D']
cases, exp_cases = [], []
class1 = [r for r in t3_rows if r['footprint_class'] == 1]
class2 = [r for r in t3_rows if r['footprint_class'] == 2]
for s2 in class2:
    for s1 in class1:
        r2 = 100 - int(s2['closure']['value']); r1 = 100 - int(s1['closure']['value'])
        code = lambda s: s['station'].split(' ')[0]
        cid = 'MG001-E03-%s-vs-%s' % (code(s2), code(s1))
        src2, src1 = 'SRC-K1D-FOKEN-T3-' + code(s2), 'SRC-K1D-FOKEN-T3-' + code(s1)
        cv = 'CV-FOKEN-T3-' + code(s2)
        lo1, hi1 = '%d/2' % (2 * r1 - 1), '%d/2' % (2 * r1 + 1)
        m1 = meas('m-class1-residual', str(r1), lo1, hi1, '1', src1, 'DERIVED_FROM_PRINTED_INTEGER',
                  'PRINTED_INTEGER_QUANTIZATION_ONLY: residual = 100 - printed closure at the class-1 station')
        nodes = [{'source_identifier': src2, 'kind': 'TRANSCRIBED_TABLE_ROW', 'evidence_classification': 'DERIVED', 'verbatim_line': s2['verbatim_line']},
                 {'source_identifier': src1, 'kind': 'TRANSCRIBED_TABLE_ROW', 'evidence_classification': 'DERIVED', 'verbatim_line': s1['verbatim_line']},
                 {'source_identifier': 'SRC-K1D-TRANSCRIPTION', 'kind': 'SHARED_TRANSCRIPTION_AND_COMPILATION', 'evidence_classification': 'DERIVED',
                  'note': 'Both rows reach this repository through one Foken table (closure per Aubinet et al. 2000) and one Kimi transcription.'},
                 {'source_identifier': 'SRC-NORMALIZATION', 'kind': 'EXACT_REFERENCE', 'evidence_classification': 'DERIVED'}]
        edges = [{'from': 'OBS-RESIDUAL', 'to': src2, 'relationship': 'DERIVED_FROM'},
                 {'from': 'OBS-CLASS1', 'to': src1, 'relationship': 'DERIVED_FROM'},
                 {'from': src2, 'to': 'SRC-K1D-TRANSCRIPTION', 'relationship': 'SHARES_UPSTREAM_DATA'},
                 {'from': src1, 'to': 'SRC-K1D-TRANSCRIPTION', 'relationship': 'SHARES_UPSTREAM_DATA'}]
        inp = base_case(cv, 'Foken 2008 Table 3 station %s (%s), footprint class 2, compared with class-1 station %s (%s).' % (s2['station'], s2['surface'], s1['station'], s1['surface']),
                        'SRC-NORMALIZATION', str(100 - r2), src2, P3,
                        {p: {'lower': '-100', 'upper': '100'} for p in P3}, P3,
                        [obs('OBS-RESIDUAL', 'residual', {p: '1' for p in P3}, 'BALANCE', [src2]),
                         obs('OBS-CLASS1', 'class1_residual', {'R0': '1', 'F': '0', 'D': '0'}, 'MEASUREMENT', [src1], 'm-class1-residual')],
                        [m1],
                        [cand('P-NOCHANGE', {'R0': str(r2), 'F': '0', 'D': '0'}, {'residual': P3, 'all': P3},
                              ['Footprint class does not change the residual: the class-1 station shows the same residual.'], [src2, src1]),
                         cand('P-FOOTPRINT', {'R0': str(r1), 'F': str(r2 - r1), 'D': '0'}, {'residual': P3, 'all': P3},
                              ['The class-2 excess over the class-1 station is footprint-related (F).'], [src2, src1]),
                         cand('P-SITE', {'R0': str(r1), 'F': '0', 'D': str(r2 - r1)}, {'residual': P3, 'all': P3},
                              ['The class-2 excess comes from other station differences D (species, instruments, climate), not footprint.'], [src2, src1])],
                        {'U': 'Contributions outside R0, F, D.'},
                        [{'term_identifier': 'U', 'description': 'Terms not split out; Foken presents the comparison "for orientation" (note, p. 1353).'}],
                        ['F', 'D', 'U'],
                        [{'source_identifier': src1, 'independent_of': [src2], 'coverage': 'DIFFERENT_STATIONS_BUT_ONE_COMPILATION_AND_ONE_TRANSCRIPTION',
                          'shared_calibration_or_upstream_data': True}],
                        [request('F', P3, cv, note='Footprint-stratified closure at the same station (for example by wind sector), so F is observed apart from between-station differences D.')],
                        nodes, edges,
                        'Whether the class-2 residual differs from a class-1 station, and whether that difference is footprint (F) or other station differences (D). Equating R0 across stations is a declared assumption.', cid)
        inp['source_rows'] = {'class2': s2, 'class1': s1, 'table_note': t3_note}
        cases.append({'case_identifier': cid, 'input': inp})
        a, n = common_assertions(cid, 1, r2)
        for path, exp in [('channels.MG001-C04.measured_value.records.P-NOCHANGE.status', 'INCOMPATIBLE_WITH_DECLARED_MODEL'),
                          ('channels.MG001-C04.measured_value.records.P-NOCHANGE.exclusions.0.reason_code', 'OUTSIDE_INCLUSIVE_OBSERVATION_INTERVAL'),
                          ('channels.MG001-C04.measured_value.records.P-NOCHANGE.exclusions.0.evidence_reference', 'OBS-CLASS1'),
                          ('channels.MG001-C04.measured_value.records.P-FOOTPRINT.status', 'NOT_DISCRIMINATED'),
                          ('channels.MG001-C04.measured_value.records.P-SITE.status', 'NOT_DISCRIMINATED'),
                          ('channels.MG001-C04.measured_value.compatible_candidate_identifiers', ['P-FOOTPRINT', 'P-SITE'])]:
            a.append(A(cid, n, 'MG001-C04', path, exp)); n += 1
        for path, exp in [('channels.MG001-C05.measured_value.structural_status', 'NON_IDENTIFIABLE_WITHIN_DECLARED_MODEL'),
                          ('channels.MG001-C05.measured_value.rank', 2), ('channels.MG001-C05.measured_value.nullity', 1)]:
            a.append(A(cid, n, 'MG001-C05', path, exp)); n += 1
        for path, exp in [('channels.MG001-C06.measured_value.practical_status', 'NOT_DISCRIMINATED'),
                          ('channels.MG001-C06.measured_value.distinguishable_candidate_pairs', [['P-FOOTPRINT', 'P-NOCHANGE'], ['P-NOCHANGE', 'P-SITE']]),
                          ('channels.MG001-C06.measured_value.unresolved_candidate_pairs', [['P-FOOTPRINT', 'P-SITE']])]:
            a.append(A(cid, n, 'MG001-C06', path, exp)); n += 1
        for path, exp in [('channels.MG001-C07.measured_value.candidate_set_before', ['P-FOOTPRINT', 'P-NOCHANGE', 'P-SITE']),
                          ('channels.MG001-C07.measured_value.candidate_set_after', ['P-FOOTPRINT', 'P-SITE']),
                          ('channels.MG001-C07.measured_value.recorded_observation_count', 2),
                          ('channels.MG001-C07.measured_value.independent_lineage_count', 1),
                          ('channels.MG001-C07.measured_value.added_independent_origin_count', 0),
                          ('channels.MG001-C07.measured_value.shared_dependency_groups.0.observation_identifiers', ['OBS-CLASS1', 'OBS-RESIDUAL'])]:
            a.append(A(cid, n, 'MG001-C07', path, exp)); n += 1
        for path, exp in [('channels.MG001-C09.measured_value.requests.0.predicted_branch_values', {'P-FOOTPRINT': str(r2 - r1), 'P-SITE': '0'}),
                          ('channels.MG001-C09.measured_value.requests.0.branch_differences.0.proposed_sensitivity_adequate', True),
                          ('channels.MG001-C09.measured_value.requests.0.execution_status', 'NOT_EXECUTED')]:
            a.append(A(cid, n, 'MG001-C09', path, exp)); n += 1
        exp_cases.append({'case_identifier': cid, 'assertions': a})
fixtures.append({'fixture_identifier': 'MG001-E03', 'title': 'Foken 2008 Table 3: footprint class contrast, every class-1 x class-2 station pair',
                 'evidence_classification': 'DERIVED', 'data_origin': 'EMPIRICAL', 'source': SOURCE,
                 'source_references': [SRC_REF], 'cases': cases})
expected.append({'fixture_identifier': 'MG001-E03', 'cases': exp_cases,
                 'expectation_basis': ['Work order WO-M4b: footprint class changes the residual (C09); inventory boundary reported (C08).',
                                       'DERIVED (Perplexity, before running): the no-change branch is excluded by the class-1 station, so the residual changes with class. Footprint F and other station differences D predict the same observations here, so they stay NOT_DISCRIMINATED; C09 proposes the observation that would separate them.',
                                       'Within class 2 the residuals spread 11-29 points, wider than the FR2 vs class-1 gap of 3-4 points; this contrast is "for orientation" (Foken), five stations.']})

pack = {'schema_version': 1, 'instrument_identifier': 'SIM-MG-001', 'evidence_classification': 'DERIVED',
        'data_origin': 'EMPIRICAL', 'source': SOURCE, 'source_references': [SRC_REF],
        'work_order': 'WO-M4b (owner message 2026-12-02 15:30 CST)',
        'relation_to_frozen_fixtures': 'New file. Does not amend fixtures/mg001.json, EXPECTED_RESULTS.json or FIXTURE_MANIFEST.json.',
        'source_rows': {'foken_2008_table_1': t1_rows, 'foken_2008_table_2': t2_rows, 'foken_2008_table_3': t3_rows,
                        'foken_2008_table_3_note': t3_note, 'wilson_2002_aggregate': wilson_rows},
        'units_policy': 'Every threshold and value is stored in its own field with its own units. Residual and closure are % of available energy.',
        'fixtures': fixtures}
fixture_path = OUT / 'fixtures' / 'mg001_empirical.json'
fixture_path.write_text(json.dumps(pack, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
fixture_sha = hashlib.sha256(fixture_path.read_bytes()).hexdigest()
exp = {'schema_version': 1, 'evidence_classification': 'PROPOSED', 'instrument_identifier': 'SIM-MG-001',
       'fixture_file': 'fixtures/mg001_empirical.json', 'fixture_sha256': fixture_sha,
       'freeze_policy': 'Written before mg001.py is run on these inputs. Corrections go in a new versioned file; these bytes are not overwritten.',
       'relation_to_frozen_expectations': 'New file. EXPECTED_RESULTS.json is not amended.',
       'source': SOURCE, 'fixtures': expected}
(OUT / 'EXPECTED_RESULTS_MG001_EMPIRICAL.json').write_text(json.dumps(exp, indent=2, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
print('fixture sha256', fixture_sha)
print('cases', sum(len(f['cases']) for f in fixtures), 'assertions', sum(len(c['assertions']) for f in expected for c in f['cases']))
