"""전체 CSV에서 실록별 파일과 집계를 만듭니다. 판정을 바꾸지 않습니다."""
from pathlib import Path
import csv
from collections import Counter, OrderedDict

ROOT = Path(__file__).resolve().parents[1]
STAGES = ['예비 판정', '1단계 판정', '2단계 최종 판정']

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        return reader.fieldnames, list(reader)

def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def derive():
    fields, rows = read_csv(ROOT / 'data/all_occurrences.csv')
    groups = OrderedDict()
    for row in rows:
        groups.setdefault(row['실록명'], []).append(row)
    catalog = []
    for number, (annals, items) in enumerate(groups.items(), 1):
        codes = {r['기사ID'].split('_', 1)[0] for r in items}
        if len(codes) != 1:
            raise ValueError('실록명과 기사ID 계열이 일치하지 않습니다: ' + annals)
        code = next(iter(codes))
        filename = f'{number:02d}_{code}.csv'
        write_csv(ROOT / 'data/by_annals' / filename, fields, items)
        counts = Counter(r['2단계 최종 판정'] for r in items)
        catalog.append({'순서': number, '왕대': items[0]['왕대'], '실록명': annals,
                        '파일': filename, '전체 건수': len(items),
                        '節': sum(r['검색자'] == '節' for r in items),
                        '烈': sum(r['검색자'] == '烈' for r in items),
                        '최종 O': counts['O'], '최종 X': counts['X'], '최종 유보': counts['유보']})
    write_csv(ROOT / 'summary/annals_counts.csv', list(catalog[0]), catalog)
    stage_rows = []
    for stage in STAGES:
        counts = Counter(r[stage] for r in rows)
        stage_rows.append({'작업 단계': stage, 'O': counts['O'], 'X': counts['X'],
                           '유보': counts['유보'], '합계': len(rows)})
    write_csv(ROOT / 'summary/stage_counts.csv', list(stage_rows[0]), stage_rows)
    char_rows = []
    for char in ['節', '烈']:
        items = [r for r in rows if r['검색자'] == char]
        counts = Counter(r['2단계 최종 판정'] for r in items)
        char_rows.append({'검색자': char, '전체 건수': len(items),
                          '최종 O': counts['O'], '최종 X': counts['X'], '최종 유보': counts['유보']})
    write_csv(ROOT / 'summary/character_counts.csv', list(char_rows[0]), char_rows)
    return catalog

if __name__ == '__main__':
    catalog = derive()
    print('실록별 파일', len(catalog), '개와 집계 파일 3개를 생성했습니다.')
