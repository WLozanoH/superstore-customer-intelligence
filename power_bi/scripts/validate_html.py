import html.parser
import json
import re

class Validator(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors = []
    def error(self, message):
        self.errors.append(message)

with open('power_bi/docs/medidas.html', encoding='utf-8') as f:
    content = f.read()

validator = Validator()
validator.feed(content)
if validator.errors:
    print('ERRORES HTML:', validator.errors)
else:
    print('HTML valido - sin errores de parsing')

# Check JS syntax roughly
match = re.search(r'const MEASURES = (\[.*?\]);', content, re.DOTALL)
if match:
    try:
        data = json.loads(match.group(1))
        print(f'JSON valido: {len(data)} medidas')
        print(f'Primera: {data[0]["name"]}')
        print(f'Ultima: {data[-1]["name"]}')
    except json.JSONDecodeError as e:
        print(f'JSON invalido: {e}')