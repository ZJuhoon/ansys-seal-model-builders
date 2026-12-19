import io
x=z.read('word/embeddings/Microsoft_Excel_Worksheet.xlsx')
open('GF30/FabDigit.xlsx','wb').write(x)
w=zipfile.ZipFile(io.BytesIO(x))
t=[''.join(n.itertext()) for n in E.fromstring(w.read('xl/sharedStrings.xml'))]
for file in w.namelist():
 if file.startswith('xl/worksheets/sheet'):
  for row in E.fromstring(w.read(file)).findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'):
   v=[c.findtext('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}v') for c in row.findall('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c')]
   print('|'.join(str(t[int(a)] if a and c.get('t')=='s' else a)[:40] for c,a in zip(row.findall('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c'),v))[:135])

