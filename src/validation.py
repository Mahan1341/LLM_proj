import json
from pathlib import Path
from jsonschema import Draft202012Validator
from .paper_loader import ROOT

VERDICTS = {'warranted','overclaimed','contradicted','insufficient'}
TAGS = {'numerical_inconsistency','unsupported_generalization','evidence_missing_or_incomplete','comparison_not_supported','mismatched_experimental_conditions','other'}

def validate_schema(obj, name):
    schema=json.loads((ROOT/'schemas'/f'{name}.schema.json').read_text(encoding='utf-8-sig'))
    Draft202012Validator(schema).validate(obj)

def validate_prediction(obj, instance_id, blocks):
    validate_schema(obj,'prediction')
    if obj['instance_id'] != instance_id: raise ValueError('instance_id mismatch')
    allowed={b['bid'] for b in blocks}
    unknown=set(obj['predicted_eids'])-allowed
    if unknown: raise ValueError(f'Invalid or unseen evidence: {sorted(unknown)}')
    if obj['verdict']!='insufficient' and not obj['predicted_eids']:
        raise ValueError('Non-insufficient verdict requires evidence')
    return obj
