"""공개 CSV의 행, 식별자, 판정 집계, 분할 파일을 대조합니다."""
from pathlib import Path
from collections import Counter
import csv, re
from derive import ROOT, STAGES, read_csv

EXPECTED = [{'O': 520, 'X': 47195, '유보': 5455},
            {'O': 718, 'X': 50619, '유보': 1833},
            {'O': 998, 'X': 52088, '유보': 84}]

def verify():
    fields, rows = read_csv(ROOT / 'data/all_occurrences.csv')
    if len(rows) != 53170 or len(fields) != 26:
        raise ValueError('전체 행 수 또는 항목 수가 다릅니다.')
    if len(set(fields)) != len(fields) or any(None in r for r in rows):
        raise ValueError('머리글이 중복되었거나 열 수가 일치하지 않습니다.')
    if len({r['통합ID'] for r in rows}) != len(rows):
        raise ValueError('통합ID가 중복되었습니다.')
    if [r['번호'] for r in rows] != [str(i) for i in range(1, len(rows) + 1)]:
        raise ValueError('행 번호 또는 정렬 순서가 다릅니다.')
    if any(not r[k] for r in rows for k in ['통합ID', '기사ID', '검색자', '앞뒤 각 15자 문맥', '기사 제목']):
        raise ValueError('필수 기본 정보가 누락되었습니다.')
    for stage, expected in zip(STAGES, EXPECTED):
        if Counter(r[stage] for r in rows) != expected:
            raise ValueError(stage + ' 집계가 기준과 다릅니다.')
    if Counter(r['검색자'] for r in rows) != {'節': 41990, '烈': 11180}:
        raise ValueError('글자별 전체 출현 건수가 다릅니다.')
    women = [r for r in rows if r['2단계 최종 판정'] == 'O']
    if Counter(r['검색자'] for r in women) != {'節': 586, '烈': 412}:
        raise ValueError('여성 관련 글자별 건수가 다릅니다.')
    if len({r['기사ID'] for r in women}) != 637:
        raise ValueError('여성 관련 기사 수가 다릅니다.')
    _, catalog = read_csv(ROOT / 'summary/annals_counts.csv')
    if len(catalog) != 30:
        raise ValueError('실록 계열 수가 다릅니다.')
    recombined = []
    for entry in catalog:
        subset_fields, items = read_csv(ROOT / 'data/by_annals' / entry['파일'])
        if subset_fields != fields or len(items) != int(entry['전체 건수']):
            raise ValueError('분할 파일의 항목 또는 행 수가 다릅니다.')
        if any(r['실록명'] != entry['실록명'] for r in items):
            raise ValueError('다른 실록의 자료가 섞여 있습니다.')
        counts = Counter(r['2단계 최종 판정'] for r in items)
        if any(counts[value] != int(entry['최종 ' + value]) for value in ['O', 'X', '유보']):
            raise ValueError('실록별 판정 집계가 다릅니다.')
        if any(sum(r['검색자'] == value for r in items) != int(entry[value]) for value in ['節', '烈']):
            raise ValueError('실록별 글자 집계가 다릅니다.')
        recombined.extend(items)
    if recombined != rows:
        raise ValueError('분할 파일을 합친 결과가 전체 자료와 다릅니다.')
    if {p.name for p in (ROOT / 'data/by_annals').glob('*.csv')} != {r['파일'] for r in catalog}:
        raise ValueError('목록에 없는 분할 파일이 있습니다.')
    _, stages = read_csv(ROOT / 'summary/stage_counts.csv')
    if len(stages) != 3:
        raise ValueError('단계별 집계의 행 수가 다릅니다.')
    for stage, actual, expected in zip(STAGES, stages, EXPECTED):
        if actual['작업 단계'] != stage or int(actual['합계']) != 53170 or any(int(actual[k]) != v for k, v in expected.items()):
            raise ValueError('단계별 집계 파일이 다릅니다.')
    _, chars = read_csv(ROOT / 'summary/character_counts.csv')
    if len(chars) != 2:
        raise ValueError('글자별 집계의 행 수가 다릅니다.')
    for actual in chars:
        items = [r for r in rows if r['검색자'] == actual['검색자']]
        counts = Counter(r['2단계 최종 판정'] for r in items)
        if int(actual['전체 건수']) != len(items) or any(int(actual['최종 ' + k]) != counts[k] for k in ['O', 'X', '유보']):
            raise ValueError('글자별 집계 파일이 다릅니다.')
    workbook = ROOT / 'excel/all_occurrences.xlsx'
    if workbook.exists():
        from verify_xlsx import verify_xlsx
        verify_xlsx(workbook, fields, rows)
    private_path = re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[/\\]|/Users/|/home/|\\Users\\')
    for path in ROOT.rglob('*'):
        if not path.is_file() or '.git' in path.parts or path.suffix not in {'.csv', '.md', '.json', '.py', '.cff'}:
            continue
        if path.suffix == '.py':
            continue
        if private_path.search(path.read_text(encoding='utf-8-sig')):
            raise ValueError('개인 컴퓨터 경로가 포함되어 있습니다: ' + str(path.relative_to(ROOT)))
    print('검증 통과: 53,170건 / 26항목 / 30개 실록·판본 / 단계별 집계 일치 / 분할 자료 전 행 일치')

if __name__ == '__main__':
    verify()
