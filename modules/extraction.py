"""
modules/extraction.py
Structured extraction of laboratory test rows from extracted report text.
Strict safety rule from SIH 2026 concept document:
- Keep each value linked to its original report page / line text.
- NEVER guess missing units or reference ranges.
- Mark uncertain or incomplete rows with needs_review = True.
"""

import re

# Common non-test header/footer lines to skip
SKIP_KEYWORDS = (
    'patient name', 'patient id', 'referred by', 'collected on', 'reported on',
    'received on', 'age / gender', 'age/sex', 'age:', 'sex:', 'gender:', 'dob:',
    'sample type', 'specimen', 'lab no', 'accession', 'registration', 'bill no',
    'invoice', 'hospital', 'clinic', 'laboratory', 'pathology', 'address', 'phone',
    'email', 'website', 'page ', 'end of report', 'authorized signatory', 'disclaimer',
    'dr.', 'doctor', 'consultant', 'pathologist', 'biochemist', 'test name', 'parameter',
    'investigation', 'biological reference', 'reference range', 'ref. range', 'method:',
    'sample id', 'order id', 'uhid', 'printed on', 'note:', 'comment:', 'clinical correlation',
    'report status', 'final report', 'interpretation', 'nabl', 'iso ', 'copyright',
    'all values', 'educational', 'sample lab', 'report date', 'collection date',
)

UNIT_PATTERN = (
    r'(?:mg/dL|g/dL|gm/dL|g/L|mg/L|mcg/dL|ug/dL|µg/dL|μg/dL|ng/mL|ng/dL|pg/mL|'
    r'mIU/L|mIU/mL|uIU/mL|µIU/mL|μIU/mL|IU/L|U/L|U/mL|IU/mL|mmol/L|µmol/L|μmol/L|'
    r'mEq/L|mOsm/kg|cells/cumm|cells/µL|cells/uL|million/cumm|mill/cumm|x10\^?\d+/L|'
    r'x10\^?\d+/µL|x10\^?\d+/uL|lakhs?/cumm|thousand/cumm|THOU/uL|MILL/uL|'
    r'fL|fl|pg|%|mm/hr|mm/1st hr|sec|seconds|ratio|index|mL/min/1\.73m2|mL/min|'
    r'gm%|g%|mg%|/cumm|/uL|/µL|/HPF|/hpf)'
)

QUALITATIVE_VALUES = {
    'negative', 'positive', 'non-reactive', 'non reactive', 'reactive',
    'normal', 'abnormal', 'absent', 'present', 'detected', 'not detected',
    'trace', 'nil', 'clear', 'turbid', 'pale yellow', 'yellow', 'amber',
    'weakly positive', 'borderline', 'indeterminate', 'equivocal',
}

RANGE_REGEX = re.compile(
    r'(?P<range>'
    r'(?:[<>≤≥]=?\s*\d+(?:\.\d+)?)'
    r'|(?:\d+(?:\.\d+)?\s*(?:-|–|—|to)\s*\d+(?:\.\d+)?)'
    r'|(?:\b(?:Negative|Non-Reactive|Non Reactive|Normal|Absent|Not Detected|Nil)\b)'
    r')',
    re.IGNORECASE,
)

NUMBER_REGEX = re.compile(r'^[<>≤≥]?\s*\d+(?:\.\d+)?$')
FLAG_REGEX = re.compile(r'\b(HIGH|LOW|H|L|CRITICAL|ABNORMAL|NORMAL|BORDERLINE)\b', re.IGNORECASE)
UNIT_RE = re.compile(r'^(?P<unit>' + UNIT_PATTERN + r')$', re.IGNORECASE)
UNIT_INLINE_RE = re.compile(r'(?P<unit>' + UNIT_PATTERN + r')', re.IGNORECASE)

# Single-line lab row regex:
# e.g. "Hemoglobin   13.5   g/dL   12.0 - 16.0"
# e.g. "Fasting Blood Sugar  150 mg/dL  70-100  HIGH"
SINGLE_LINE_NUM_RE = re.compile(
    r'^(?P<name>[A-Za-z][A-Za-z0-9\s\(\)\/\-\.,%&\+]+?)\s{2,}'
    r'(?P<flag_pre>(?:H|L|HIGH|LOW)\s+)?'
    r'(?P<value>[<>≤≥]?\s*\d+(?:\.\d+)?)'
    r'(?:\s+(?P<unit>' + UNIT_PATTERN + r'))?'
    r'(?:\s+(?P<rest>.*))?$',
    re.IGNORECASE,
)

# Looser single-space numeric pattern (for PDFs where columns collapse to single spaces)
SINGLE_SPACE_NUM_RE = re.compile(
    r'^(?P<name>[A-Za-z][A-Za-z0-9\(\)\/\-\.,& ]{1,50}?)\s+'
    r'(?P<value>[<>≤≥]?\d+(?:\.\d+)?)'
    r'(?:\s*(?P<unit>' + UNIT_PATTERN + r'))?'
    r'\s+(?P<range>(?:[<>≤≥]=?\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:-|–|—|to)\s*\d+(?:\.\d+)?))'
    r'(?:\s+(?P<rest>.*))?$',
    re.IGNORECASE,
)

# Qualitative single-line row
QUAL_LINE_RE = re.compile(
    r'^(?P<name>[A-Za-z][A-Za-z0-9\s\(\)\/\-\.,&]+?)\s{2,}'
    r'(?P<value>Negative|Positive|Non-Reactive|Non Reactive|Reactive|Normal|Abnormal|Absent|Present|Detected|Not Detected|Trace|Nil|Clear|Turbid)'
    r'(?:\s+(?P<rest>.*))?$',
    re.IGNORECASE,
)


def parse_reference_range(range_text):
    """
    Parse a report-stated reference range string into structured bounds.
    Returns dict: {'type': 'between'|'lt'|'lte'|'gt'|'gte'|'qualitative'|'unknown', 'low': float|None, 'high': float|None, 'raw': str}
    """
    if not range_text:
        return {'type': 'unknown', 'low': None, 'high': None, 'raw': ''}

    raw = re.sub(r'\s+', ' ', str(range_text)).strip()

    # Numeric interval: 12 - 16, 12.0–16.0, 70 to 100
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)', raw, re.IGNORECASE)
    if m:
        low = float(m.group(1))
        high = float(m.group(2))
        if low <= high:
            return {'type': 'between', 'low': low, 'high': high, 'raw': f'{m.group(1)}–{m.group(2)}'}

    # Upper bound: < 200, <= 150, ≤ 5.6
    m = re.search(r'([<≤])(=?)\s*(\d+(?:\.\d+)?)', raw)
    if m:
        op = 'lte' if (m.group(1) == '≤' or m.group(2) == '=') else 'lt'
        val = float(m.group(3))
        symbol = '≤' if op == 'lte' else '<'
        return {'type': op, 'low': None, 'high': val, 'raw': f'{symbol} {m.group(3)}'}

    # Lower bound: > 40, >= 60, ≥ 45
    m = re.search(r'([>≥])(=?)\s*(\d+(?:\.\d+)?)', raw)
    if m:
        op = 'gte' if (m.group(1) == '≥' or m.group(2) == '=') else 'gt'
        val = float(m.group(3))
        symbol = '≥' if op == 'gte' else '>'
        return {'type': op, 'low': val, 'high': None, 'raw': f'{symbol} {m.group(3)}'}

    # Qualitative expected value
    low_raw = raw.lower().strip(' .:')
    if low_raw in QUALITATIVE_VALUES:
        return {'type': 'qualitative', 'low': None, 'high': None, 'raw': raw.strip(' .:')}

    return {'type': 'unknown', 'low': None, 'high': None, 'raw': raw}


def _clean_test_name(name):
    name = re.sub(r'^[\-\*\•\d\.\)\s]+', '', name).strip()
    name = re.sub(r'\s+', ' ', name).strip(' :|-–—')
    return name


def _is_skip_line(line):
    low = line.lower().strip()
    if len(low) < 3:
        return True
    if re.match(r'^[\-=_\*\.\s]+$', low):
        return True
    for kw in SKIP_KEYWORDS:
        if low.startswith(kw) or (kw in low and len(low) < 120 and ':' in low and kw in low.split(':', 1)[0]):
            return True
    # Skip standalone section headers like "COMPLETE BLOOD COUNT (CBC)"
    if re.match(r'^[A-Z0-9\s\(\)&/\-]+$', line.strip()) and not re.search(r'\d', line):
        # Allow known short uppercase lab parameter acronyms (e.g., TSH, SGPT (ALT), SGOT (AST), ESR, CRP, HbA1c, RBC, WBC)
        if len(line.strip()) > 14 and not re.search(r'\b(TSH|ALT|AST|SGPT|SGOT|ALP|BUN|HDL|LDL|VLDL|ESR|CRP|RBC|WBC|PCV|MCV|MCH|MCHC|EGFR)\b', line):
            return True
        if line.strip() in ('HIGH', 'LOW', 'NORMAL', 'ABNORMAL', 'CRITICAL', 'BORDERLINE', 'RESULT', 'UNIT', 'FLAG', 'TEST', 'VALUE', 'RANGE'):
            return True
        # Long single-line uppercase title without parentheses abbreviation
        if len(line.strip().split()) >= 3 and not re.search(r'\((ALT|AST|PCV|TLC|HB|TSH|BUN|ALP)\)', line):
            return True
    return False


def _extract_flag(text):
    if not text:
        return ''
    m = re.search(r'\b(CRITICAL|HIGH|LOW|ABNORMAL|BORDERLINE)\b', text, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m2 = re.search(r'(?:^|\s)([HL])(?:\s|$)', text.strip())
    if m2:
        return 'HIGH' if m2.group(1) == 'H' else 'LOW'
    return ''


def _build_item(name, value, unit, ref_range_raw, report_flag, page_num, source_line, confidence):
    clean_name = _clean_test_name(name)
    parsed_range = parse_reference_range(ref_range_raw)
    unit_clean = (unit or '').strip()
    value_clean = str(value).strip()

    numeric_value = None
    m_num = re.search(r'^\s*(\d+(?:\.\d+)?)\s*$', value_clean)
    if m_num:
        numeric_value = float(m_num.group(1))

    is_qualitative = value_clean.lower() in QUALITATIVE_VALUES

    review_reasons = []
    if not ref_range_raw:
        review_reasons.append('Missing reference range on report')
    if not unit_clean and not is_qualitative and numeric_value is not None:
        review_reasons.append('Unit not stated on report line')
    if numeric_value is None and not is_qualitative:
        review_reasons.append('Value format needs manual confirmation')
    if confidence < 0.8:
        review_reasons.append('Uncertain line layout — please verify against original report')

    return {
        'test_name': clean_name,
        'value': value_clean,
        'numeric_value': numeric_value,
        'is_qualitative': is_qualitative,
        'unit': unit_clean,
        'ref_range_raw': parsed_range['raw'] if parsed_range['raw'] else (ref_range_raw or '').strip(),
        'ref_type': parsed_range['type'],
        'ref_low': parsed_range['low'],
        'ref_high': parsed_range['high'],
        'report_flag': report_flag or '',
        'page': page_num,
        'source_line': source_line.strip(),
        'confidence': round(confidence, 2),
        'needs_review': len(review_reasons) > 0,
        'review_reasons': review_reasons,
        'verified_by_user': False,
    }


def _extract_from_block_lines(lines, page_num):
    """
    Handles PyMuPDF text extraction where table cells often appear on consecutive lines:
      Hemoglobin
      13.5
      g/dL
      12.0 - 16.0
    """
    items = []
    consumed = set()
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i].strip()
        if not line or _is_skip_line(line):
            i += 1
            continue

        # Look for a line that is purely a test name (letters/spaces/parens, no trailing numbers)
        is_name_candidate = (
            bool(re.match(r'^[A-Za-z][A-Za-z0-9\s\(\)\/\-\.,&\+]{1,55}$', line))
            and not NUMBER_REGEX.match(line)
            and not UNIT_RE.match(line)
            and line.lower() not in QUALITATIVE_VALUES
            and RANGE_REGEX.search(line) is None
            and not FLAG_REGEX.fullmatch(line)
            and len(line.split()) <= 8
        )

        if is_name_candidate and i + 1 < n:
            nxt = lines[i + 1].strip()
            # Case A: Next line is numeric value
            if NUMBER_REGEX.match(nxt):
                val = nxt
                unit = ''
                ref_raw = ''
                flag = ''
                j = i + 2
                source_parts = [line, nxt]

                # Scan up to 3 lines ahead for unit, reference range, and flag
                while j < n and j <= i + 5:
                    tok = lines[j].strip()
                    if not tok:
                        j += 1
                        continue
                    if not unit and UNIT_RE.match(tok):
                        unit = tok
                        source_parts.append(tok)
                        j += 1
                    elif not ref_raw and RANGE_REGEX.search(tok) and len(tok) <= 35:
                        rm = RANGE_REGEX.search(tok)
                        ref_raw = rm.group('range')
                        if not unit:
                            um = UNIT_INLINE_RE.search(tok)
                            if um:
                                unit = um.group('unit')
                        source_parts.append(tok)
                        j += 1
                    elif not flag and FLAG_REGEX.fullmatch(tok):
                        flag = _extract_flag(tok)
                        source_parts.append(tok)
                        j += 1
                    else:
                        break

                if unit or ref_raw:
                    confidence = 0.90 if (unit and ref_raw) else 0.72
                    items.append(_build_item(
                        line, val, unit, ref_raw, flag, page_num, ' | '.join(source_parts), confidence
                    ))
                    for k in range(i, j):
                        consumed.add(k)
                    i = j
                    continue
                elif (
                    len(line) >= 3
                    and not re.match(r'^(page|table|part|section|step|day|month|year|age|no|id|code|tel|phone|fax|bill|ref|date|time|total)\b', line, re.I)
                    and len(val) <= 10
                ):
                    # Surface rows that have a parameter name + numeric result but missing unit/reference range
                    # as "Unable to determine" and flagged for clinician/user verification (never guess!).
                    items.append(_build_item(
                        line, val, '', '', flag, page_num, ' | '.join(source_parts), 0.62
                    ))
                    for k in range(i, j):
                        consumed.add(k)
                    i = j
                    continue

            # Case B: Next line is qualitative value
            elif nxt.lower() in QUALITATIVE_VALUES:
                val = nxt
                ref_raw = ''
                flag = ''
                j = i + 2
                source_parts = [line, nxt]
                while j < n and j <= i + 4:
                    tok = lines[j].strip()
                    if not ref_raw and tok.lower() in QUALITATIVE_VALUES:
                        ref_raw = tok
                        source_parts.append(tok)
                        j += 1
                    elif not flag and FLAG_REGEX.fullmatch(tok):
                        flag = _extract_flag(tok)
                        source_parts.append(tok)
                        j += 1
                    else:
                        break
                confidence = 0.88 if ref_raw else 0.70
                items.append(_build_item(
                    line, val, '', ref_raw, flag, page_num, ' | '.join(source_parts), confidence
                ))
                for k in range(i, j):
                    consumed.add(k)
                i = j
                continue

        i += 1

    return items, consumed


def extract_structured_results(pages):
    """
    Extract structured lab test entries from page dicts [{'page': int, 'text': str}].
    Returns a deduplicated list of structured test dictionaries.
    """
    all_items = []
    seen_keys = set()

    for page_obj in pages:
        page_num = page_obj.get('page', 1)
        raw_text = page_obj.get('text', '') or ''
        if not raw_text.strip():
            continue

        lines = raw_text.splitlines()

        # Pass 1: Single-line table extraction (works well for monospace/OCR/aligned text)
        single_line_indices = set()
        for idx, raw_line in enumerate(lines):
            line = raw_line.strip()
            if not line or _is_skip_line(line):
                continue

            # Pattern 1: Loose single-space line with explicit reference range
            m = SINGLE_SPACE_NUM_RE.match(line)
            if m:
                name = m.group('name')
                if len(name) >= 2 and not name.lower().startswith(('date', 'time', 'page', 'id', 'tel', 'ref', 'sample')):
                    val = m.group('value')
                    unit = (m.group('unit') or '').strip()
                    ref_raw = (m.group('range') or '').strip()
                    rest = m.group('rest') or ''
                    if not unit:
                        um = UNIT_INLINE_RE.search(rest)
                        if um:
                            unit = um.group('unit')
                    flag = _extract_flag(rest)
                    item = _build_item(name, val, unit, ref_raw, flag, page_num, line, 0.92 if unit else 0.76)
                    key = (item['test_name'].lower(), item['value'].lower(), page_num)
                    if key not in seen_keys and len(item['test_name']) >= 2:
                        seen_keys.add(key)
                        all_items.append(item)
                        single_line_indices.add(idx)
                    continue

            # Pattern 2: Multi-space separated numeric row
            m2 = SINGLE_LINE_NUM_RE.match(line)
            if m2:
                name = m2.group('name')
                val = m2.group('value')
                unit = (m2.group('unit') or '').strip()
                rest = (m2.group('rest') or '').strip()
                rm = RANGE_REGEX.search(rest)
                ref_raw = rm.group('range') if rm else ''
                flag = _extract_flag(m2.group('flag_pre') or '') or _extract_flag(rest)
                if unit or ref_raw:
                    item = _build_item(name, val, unit, ref_raw, flag, page_num, line, 0.90 if (unit and ref_raw) else 0.74)
                    key = (item['test_name'].lower(), item['value'].lower(), page_num)
                    if key not in seen_keys and len(item['test_name']) >= 2:
                        seen_keys.add(key)
                        all_items.append(item)
                        single_line_indices.add(idx)
                    continue

            # Pattern 3: Qualitative multi-space row
            m3 = QUAL_LINE_RE.match(line)
            if m3:
                name = m3.group('name')
                val = m3.group('value')
                rest = (m3.group('rest') or '').strip()
                rm = RANGE_REGEX.search(rest)
                ref_raw = rm.group('range') if rm else ''
                flag = _extract_flag(rest)
                item = _build_item(name, val, '', ref_raw, flag, page_num, line, 0.86 if ref_raw else 0.70)
                key = (item['test_name'].lower(), item['value'].lower(), page_num)
                if key not in seen_keys and len(item['test_name']) >= 2:
                    seen_keys.add(key)
                    all_items.append(item)
                    single_line_indices.add(idx)

        # Pass 2: Stacked multi-line table cells (typical of PyMuPDF PDF table extraction)
        remaining_lines = [
            '' if idx in single_line_indices else lines[idx]
            for idx in range(len(lines))
        ]
        block_items, _ = _extract_from_block_lines(remaining_lines, page_num)
        for item in block_items:
            key = (item['test_name'].lower(), item['value'].lower(), page_num)
            if key not in seen_keys and len(item['test_name']) >= 2:
                seen_keys.add(key)
                all_items.append(item)

    # Assign stable row IDs for frontend verification editing
    for idx, item in enumerate(all_items, start=1):
        item['row_id'] = idx

    return all_items
