"""
modules/analysis.py
Reference-range comparison engine.
Strict rule: Compare measured values ONLY against the reference range printed
on that specific report. Outputs exactly four possible states:
- Below range
- Within range
- Above range
- Unable to determine
"""

import re
from .extraction import parse_reference_range

STATUS_BELOW = 'Below range'
STATUS_WITHIN = 'Within range'
STATUS_ABOVE = 'Above range'
STATUS_UNKNOWN = 'Unable to determine'


def _parse_numeric_value(val_str):
    if val_str is None:
        return None, None
    s = str(val_str).strip()
    m = re.match(r'^([<>≤≥]=?)?\s*(\d+(?:\.\d+)?)$', s)
    if not m:
        return None, None
    qualifier = m.group(1) or ''
    num = float(m.group(2))
    return qualifier, num


def compare_item_to_reference(item):
    """
    Compare a single extracted test item against its own report-stated reference range.
    Mutates nothing; returns a new enriched dict.
    """
    enriched = dict(item)
    ref_raw = (enriched.get('ref_range_raw') or '').strip()
    parsed = parse_reference_range(ref_raw)
    enriched['ref_type'] = parsed['type']
    enriched['ref_low'] = parsed['low']
    enriched['ref_high'] = parsed['high']
    if parsed['raw']:
        enriched['ref_range_raw'] = parsed['raw']

    qualifier, num_val = _parse_numeric_value(enriched.get('value'))
    enriched['numeric_value'] = num_val

    status = STATUS_UNKNOWN
    status_reason = 'Report reference range is missing or not in a comparable format.'

    if parsed['type'] == 'qualitative':
        measured = str(enriched.get('value') or '').strip().lower().strip(' .:')
        expected = parsed['raw'].strip().lower().strip(' .:')
        if not measured:
            status = STATUS_UNKNOWN
            status_reason = 'Measured qualitative value could not be read.'
        elif measured == expected:
            status = STATUS_WITHIN
            status_reason = f'Matches report-stated reference result ({parsed["raw"]}).'
        elif expected in ('negative', 'non-reactive', 'non reactive', 'absent', 'not detected', 'nil') and measured in (
            'positive', 'reactive', 'present', 'detected', 'weakly positive'
        ):
            status = STATUS_ABOVE
            status_reason = f'Reported as "{enriched.get("value")}", while report reference states "{parsed["raw"]}". Discuss with your doctor.'
        elif expected == 'normal' and measured == 'abnormal':
            status = STATUS_ABOVE
            status_reason = 'Reported as Abnormal compared to report reference "Normal".'
        else:
            status = STATUS_UNKNOWN
            status_reason = f'Qualitative value "{enriched.get("value")}" could not be automatically matched to "{parsed["raw"]}".'

    elif num_val is not None and parsed['type'] in ('between', 'lt', 'lte', 'gt', 'gte'):
        if qualifier:
            # Handle reported values like "< 5.0" or "> 100"
            if parsed['type'] == 'lt' and qualifier in ('<', '<=', '≤') and num_val <= parsed['high']:
                status = STATUS_WITHIN
                status_reason = f'Reported value {enriched.get("value")} satisfies report range {parsed["raw"]}.'
            elif parsed['type'] == 'lte' and qualifier in ('<', '<=', '≤') and num_val <= parsed['high']:
                status = STATUS_WITHIN
                status_reason = f'Reported value {enriched.get("value")} satisfies report range {parsed["raw"]}.'
            elif parsed['type'] == 'gt' and qualifier in ('>', '>=', '≥') and num_val >= parsed['low']:
                status = STATUS_WITHIN
                status_reason = f'Reported value {enriched.get("value")} satisfies report range {parsed["raw"]}.'
            elif parsed['type'] == 'gte' and qualifier in ('>', '>=', '≥') and num_val >= parsed['low']:
                status = STATUS_WITHIN
                status_reason = f'Reported value {enriched.get("value")} satisfies report range {parsed["raw"]}.'
            else:
                status = STATUS_UNKNOWN
                status_reason = f'Inequality value ({enriched.get("value")}) cannot be strictly placed against {parsed["raw"]}. Verify with clinician.'
        else:
            rt = parsed['type']
            low = parsed['low']
            high = parsed['high']

            if rt == 'between':
                if num_val < low:
                    status = STATUS_BELOW
                    status_reason = f'{num_val:g} is below the report-stated range {parsed["raw"]}.'
                elif num_val > high:
                    status = STATUS_ABOVE
                    status_reason = f'{num_val:g} is above the report-stated range {parsed["raw"]}.'
                else:
                    status = STATUS_WITHIN
                    status_reason = f'{num_val:g} falls within the report-stated range {parsed["raw"]}.'
            elif rt == 'lt':
                if num_val < high:
                    status = STATUS_WITHIN
                    status_reason = f'{num_val:g} is below the upper threshold ({parsed["raw"]}).'
                else:
                    status = STATUS_ABOVE
                    status_reason = f'{num_val:g} is at or above the report-stated cutoff ({parsed["raw"]}).'
            elif rt == 'lte':
                if num_val <= high:
                    status = STATUS_WITHIN
                    status_reason = f'{num_val:g} is within the report-stated cutoff ({parsed["raw"]}).'
                else:
                    status = STATUS_ABOVE
                    status_reason = f'{num_val:g} exceeds the report-stated cutoff ({parsed["raw"]}).'
            elif rt == 'gt':
                if num_val > low:
                    status = STATUS_WITHIN
                    status_reason = f'{num_val:g} is above the minimum threshold ({parsed["raw"]}).'
                else:
                    status = STATUS_BELOW
                    status_reason = f'{num_val:g} is at or below the report-stated minimum ({parsed["raw"]}).'
            elif rt == 'gte':
                if num_val >= low:
                    status = STATUS_WITHIN
                    status_reason = f'{num_val:g} meets the report-stated minimum ({parsed["raw"]}).'
                else:
                    status = STATUS_BELOW
                    status_reason = f'{num_val:g} is below the report-stated minimum ({parsed["raw"]}).'
    elif not ref_raw:
        status = STATUS_UNKNOWN
        status_reason = 'No reference range was found on this report for comparison. Do not assume a range — consult your doctor.'

    enriched['status'] = status
    enriched['status_reason'] = status_reason
    return enriched


def analyze_extracted_results(items):
    """
    Compare all extracted items and produce a summary breakdown.
    Returns (analyzed_items: list, summary: dict).
    """
    analyzed = [compare_item_to_reference(item) for item in items]
    summary = {
        'total_tests': len(analyzed),
        'within_range': sum(1 for x in analyzed if x['status'] == STATUS_WITHIN),
        'above_range': sum(1 for x in analyzed if x['status'] == STATUS_ABOVE),
        'below_range': sum(1 for x in analyzed if x['status'] == STATUS_BELOW),
        'unable_to_determine': sum(1 for x in analyzed if x['status'] == STATUS_UNKNOWN),
        'needs_review': sum(1 for x in analyzed if x.get('needs_review')),
    }
    return analyzed, summary
