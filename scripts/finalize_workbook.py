"""Stream the complete typed raw-data sheet into the Artifact Tool workbook.

Summary formulas, formatting, links and worksheet setup come from Artifact Tool.
Bulk insertion keeps the 343k-record raw sheet fast without changing its schema.
"""
from pathlib import Path
import argparse, csv, json, re, zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
args=parser.parse_args();root=args.root
path=root/'consolidated_weld_data.xlsx';temporary=path.with_suffix('.bulk.xlsx')
ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
expected=json.loads((root/'data/workbook_data.json').read_text())['totals']['raw_rows']
with zipfile.ZipFile(path) as zin:
 name='xl/worksheets/sheet3.xml';xml=zin.read(name).decode()
 tree=ET.fromstring(xml);sheetdata=tree.find('m:sheetData',ns)
 header=next(e for e in sheetdata if e.attrib['r']=='1')
 tagprefix=re.search(r'<(\w+:)?sheetData(?:\s[^>]*)?>',xml).group(1) or ''
 ET.register_namespace(tagprefix.rstrip(':'),ns['m'])
 header_xml=ET.tostring(header,encoding='unicode')
 style={e.attrib['r'][0]:e.attrib.get('s','0') for e in sheetdata[1]}
 start=re.search(r'<(?:\w+:)?sheetData(?:\s[^>]*)?>',xml);end=re.search(r'</(?:\w+:)?sheetData>',xml).start()
 prefix=xml[:start.end()];suffix=xml[end:]
 dimension=f'<{tagprefix}dimension ref="A1:G{expected+1}"/>'
 if re.search(r'<(?:\w+:)?dimension\b[^>]*/>',prefix):prefix=re.sub(r'<(?:\w+:)?dimension\b[^>]*/>',dimension,prefix,count=1)
 else:prefix=re.sub(r'(</(?:\w+:)?sheetPr>)',lambda m:m[1]+dimension,prefix,count=1)
 total=0
 with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as zout:
  for item in zin.infolist():
   if item.filename!=name:zout.writestr(item,zin.read(item.filename))
  with zout.open(name,'w',force_zip64=True) as dest:
   dest.write(prefix.encode());dest.write(header_xml.encode())
   with (root/'data/all_curve_data.csv').open(newline='') as f:
    rows=csv.reader(f);next(rows)
    for rownum,row in enumerate(rows,2):
     parts=[f'<row r="{rownum}">']
     for i,value in enumerate(row):
      if value=='':continue
      col=chr(65+i);address=f'{col}{rownum}';s=style.get(col,'0')
      if i<6:
       float(value)
       parts.append(f'<c r="{address}" s="{s}"><v>{escape(value)}</v></c>')
      else:parts.append(f'<c r="{address}" s="{s}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
     parts.append('</row>');row_xml=re.sub(r'<(/?)(row|c|v|is|t)(?=[\s>])',lambda m:'<'+m[1]+tagprefix+m[2],''.join(parts));dest.write(row_xml.encode());total+=1
   dest.write(suffix.encode())
assert total==expected,(total,expected)
temporary.replace(path)
print(f'Consolidated workbook contains all {total:,} raw readings, with raw and cleaned columns.')
