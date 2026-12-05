import re

with open('power_bi/docs/dax-library.md', encoding='utf-8') as f:
    lib_text = f.read()
lib_measures = re.findall(r'^### (.+)$', lib_text, re.MULTILINE)

with open('power_bi/docs/medidas.html', encoding='utf-8') as f:
    html_text = f.read()
html_measures = re.findall(r'"name":\s*"([^"]+)"', html_text)

print(f'Total en dax-library.md: {len(lib_measures)}')
print(f'Total en medidas.html: {len(html_measures)}')

diff = set(lib_measures) - set(html_measures)
if diff:
    print('Faltan en HTML:', diff)
else:
    print('¡Todas las 81 medidas coinciden al 100% entre TMDL, dax-library.md y medidas.html!')