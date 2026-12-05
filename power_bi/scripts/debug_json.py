import re
import json

with open('power_bi/docs/medidas.html', encoding='utf-8') as f:
    content = f.read()

# Find the exact position
idx = content.find('const MEASURES = ')
if idx >= 0:
    # Find the matching bracket
    start = content.find('[', idx)
    count = 0
    end = start
    for i, ch in enumerate(content[start:], start):
        if ch == '[':
            count += 1
        elif ch == ']':
            count -= 1
            if count == 0:
                end = i + 1
                break
    json_str = content[start:end]
    print(f'Longitud JSON: {len(json_str)}')
    print(f'Primeros 200 chars: {json_str[:200]}')
    print(f'Últimos 200 chars: {json_str[-200:]}')
    
    # Try to parse
    try:
        data = json.loads(json_str)
        print(f'OK: {len(data)} medidas')
    except json.JSONDecodeError as e:
        print(f'Error en pos {e.pos}: {e.msg}')
        # Show context around error
        start = max(0, e.pos - 100)
        end = min(len(json_str), e.pos + 100)
        print(f'Contexto: {repr(json_str[start:end])}')
        # Check for non-ASCII
        for i, ch in enumerate(json_str):
            if ord(ch) > 127:
                print(f'Non-ASCII en {i}: U+{ord(ch):04X} = {ch!r}')
                break