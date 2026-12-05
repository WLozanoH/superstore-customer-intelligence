import re

with open('power_bi/docs/medidas.html', encoding='utf-8') as f:
    content = f.read()

match = re.search(r'const MEASURES = (\[.*?\]);', content, re.DOTALL)
if match:
    json_str = match.group(1)
    # Find the problematic character
    for i, ch in enumerate(json_str):
        if ord(ch) < 32 and ch not in '\n\r\t':
            print(f'Carácter de control en posición {i}: U+{ord(ch):04X} = {repr(ch)}')
            # Show context
            start = max(0, i - 50)
            end = min(len(json_str), i + 50)
            print(f'Contexto: {repr(json_str[start:end])}')
            break