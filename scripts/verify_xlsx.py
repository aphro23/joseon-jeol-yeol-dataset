"""기본 라이브러리로 엑셀 통합 시트와 전체 CSV를 전 행 대조합니다."""
from pathlib import PurePosixPath
import zipfile
import xml.etree.ElementTree as ET

NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'

def verify_xlsx(path, fields, rows):
    with zipfile.ZipFile(path) as archive:
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            for _, element in ET.iterparse(archive.open('xl/sharedStrings.xml'), events=['end']):
                if element.tag == '{' + NS['s'] + '}si':
                    strings.append(''.join(node.text or '' for node in element.findall('.//s:t', NS)))
                    element.clear()
        workbook = ET.fromstring(archive.read('xl/workbook.xml'))
        sheets = workbook.findall('s:sheets/s:sheet', NS)
        if [sheet.get('name') for sheet in sheets] != ['판정 집계', '전체 53170건', '자료 설명']:
            raise ValueError('엑셀 시트 구성이 다릅니다.')
        relations = ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))
        mapping = {item.get('Id'): item.get('Target') for item in relations}
        target = mapping[sheets[1].get('{' + REL + '}id')]
        member = target.lstrip('/') if target.startswith('/') else 'xl/' + target
        member = str(PurePosixPath(member))
        count = 0
        for _, element in ET.iterparse(archive.open(member), events=['end']):
            if element.tag != '{' + NS['s'] + '}row':
                continue
            values = [''] * len(fields)
            for cell in element.findall('s:c', NS):
                letters = ''.join(char for char in cell.get('r') if char.isalpha())
                column = 0
                for char in letters:
                    column = column * 26 + ord(char) - 64
                column -= 1
                if column >= len(fields):
                    raise ValueError('엑셀 통합 시트에 예상하지 않은 열이 있습니다.')
                value = cell.findtext('s:v', default='', namespaces=NS)
                kind = cell.get('t')
                if kind == 's':
                    value = strings[int(value)] if value else ''
                elif kind == 'inlineStr':
                    value = ''.join(node.text or '' for node in cell.findall('.//s:t', NS))
                elif kind == 'b':
                    value = 'True' if value == '1' else 'False'
                values[column] = value
            expected = fields if count == 0 else [rows[count - 1][field] for field in fields]
            if values != expected:
                raise ValueError('엑셀과 CSV의 내용이 다릅니다. 엑셀 행: ' + str(count + 1))
            count += 1
            element.clear()
        if count != len(rows) + 1:
            raise ValueError('엑셀과 CSV의 행 수가 다릅니다.')
    print('엑셀 검증 통과: 통합 시트와 CSV의 모든 행·항목 일치')
