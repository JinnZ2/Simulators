"""CC0. Serialization and result-shape validation only; no instrument logic."""
from pathlib import Path
import json

FIELDS = (
    'channel_identifier', 'measured_value', 'physical_units', 'uncertainty',
    'measurement_resolution', 'applicable_scope', 'observation_boundary',
    'assumptions', 'evidence_references', 'validity_status', 'outcome_status',
    'unresolved_variables', 'expiry_condition', 'evidence_classification',
)
VALIDITY = {'VALID_WITHIN_SCOPE', 'INVALID', 'PARTIAL', 'NOT_ASSESSED'}
EXECUTION = {'NOT_EXECUTED', 'EXECUTED', 'PARTIALLY_EXECUTED', 'BLOCKED'}
EVIDENCE = {'OBSERVED', 'DERIVED', 'PROPOSED', 'VOID'}


def channel(identifier, measured_value, *, physical_units=None, uncertainty=None,
            measurement_resolution=None, applicable_scope=None,
            observation_boundary=None, assumptions=None, evidence_references=None,
            validity_status='NOT_ASSESSED', outcome_status='VOID',
            unresolved_variables=None, expiry_condition=None,
            evidence_classification='VOID'):
    """Serialize caller-declared channel metadata; defaults establish no evidence."""
    return dict(zip(FIELDS, (
        identifier, measured_value, physical_units, uncertainty,
        measurement_resolution, applicable_scope, observation_boundary,
        assumptions, evidence_references, validity_status, outcome_status,
        unresolved_variables, expiry_condition, evidence_classification,
    )))


def validate_result(result):
    """Validate shape/status/null invariants, not scientific truth or a score."""
    if not isinstance(result, dict) or result.get('execution_status') not in EXECUTION:
        raise ValueError('missing or invalid execution_status')
    identifier = result.get('instrument_identifier')
    count = {'SIM-MG-001': 9, 'SIM-MG-002': 14, 'SIM-MG-003': 5}.get(identifier)
    if count is None:
        raise ValueError('unknown instrument_identifier')
    prefix = identifier.replace('SIM-', '').replace('MG-', 'MG')
    required = {prefix+'-C%02d' % i for i in range(1, count+1)}
    if set(result.get('channels', {})) != required:
        raise ValueError('missing or unexpected channel identifiers')
    for name, record in result['channels'].items():
        if not isinstance(record, dict) or not set(FIELDS) <= set(record):
            raise ValueError(name+': incomplete channel envelope')
        if record['channel_identifier'] != name:
            raise ValueError(name+': identifier mismatch')
        if record['validity_status'] not in VALIDITY:
            raise ValueError(name+': invalid validity status')
        if record['evidence_classification'] not in EVIDENCE:
            raise ValueError(name+': invalid evidence classification')
        if record['outcome_status'] == 'VOID' and record['measured_value'] is not None:
            raise ValueError(name+': VOID must have null measured_value')
    json.dumps(result, allow_nan=False)
    return True


def read_json(path):
    def invalid(value):
        raise ValueError('nonfinite JSON constant: '+value)
    return json.loads(Path(path).read_text(encoding='utf-8'), parse_constant=invalid)


def write_json(path, data):
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                 indent=2, allow_nan=False)+'\n', encoding='utf-8')
