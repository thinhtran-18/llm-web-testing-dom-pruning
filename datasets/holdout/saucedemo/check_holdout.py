"""Kiểm bộ ca độc lập: khớp schema của nhóm và không lộ nhãn trong đầu vào Agent."""
import json, sys, pathlib, re
repo = pathlib.Path(sys.argv[1]); holdout = pathlib.Path(sys.argv[2])
import jsonschema
schema = json.loads((repo/'contracts/test-case.schema.json').read_text(encoding='utf-8'))
labels = json.loads((holdout/'labels.json').read_text(encoding='utf-8'))
fx = json.loads((holdout/'fixtures.json').read_text(encoding='utf-8'))
forbidden = set(fx['variant_accounts'].values()) | {'problem', 'error_user', 'glitch', 'ONR', 'NLE', 'CRASH', 'expected_label', 'variant'}
ok = True; ids = []
for f in sorted((holdout/'cases').glob('*.json')):
    txt = f.read_text(encoding='utf-8'); case = json.loads(txt); ids.append(case['case_id'])
    errs = sorted(jsonschema.Draft202012Validator(schema).iter_errors(case), key=str)
    leak = [w for w in forbidden if re.search(re.escape(w), txt, re.I)]
    if case['initial']['fixture_id'] not in fx['fixtures']: errs.append('fixture_id chưa định nghĩa')
    print(f"{case['case_id']}: schema {'OK' if not errs else 'LỖI ' + str(errs[0])[:150]} | lộ nhãn: {'không' if not leak else leak}")
    ok &= not errs and not leak
lab_ids = [c['case_id'] for c in labels['cases']]
print('Ca có nhãn khớp ca có file:', sorted(lab_ids) == sorted(ids))
print('KẾT LUẬN:', 'ĐẠT' if ok and sorted(lab_ids) == sorted(ids) else 'CHƯA ĐẠT')
