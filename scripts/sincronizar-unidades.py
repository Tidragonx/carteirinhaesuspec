import csv
import datetime
import io
import json
import pathlib
import unicodedata
import urllib.request

URL = 'https://docs.google.com/spreadsheets/d/1YAGJZH1opyGUeWLuzv96CxRRO-e1qqpWokYArFwOOic/gviz/tq?tqx=out:csv&gid=408619427'
DESTINO = pathlib.Path('docs/unidades-centralizadas.json')

def normalizar(valor):
    return ''.join(c for c in unicodedata.normalize('NFD', valor) if unicodedata.category(c) != 'Mn').strip().upper()

with urllib.request.urlopen(URL, timeout=30) as resposta:
    if resposta.status != 200:
        raise RuntimeError('Planilha de unidades indisponível')
    dados = resposta.read(4_000_001)
    if len(dados) > 4_000_000:
        raise RuntimeError('Planilha de unidades excede o limite de tamanho')
    texto = dados.decode('utf-8-sig')

linhas = list(csv.reader(io.StringIO(texto)))
cabecalho = ['NOME DA UNIDADE', 'ENDERECO', 'PONTO DE REFERENCIA', 'TELEFONE', 'NOMES ALTERNATIVOS']
if not linhas or [normalizar(c) for c in linhas[0][:5]] != cabecalho:
    raise RuntimeError('Cabeçalho de unidades inesperado; nenhum dado será publicado')

unidades = []
for numero, linha in enumerate(linhas[1:], 2):
    linha += [''] * (5 - len(linha))
    nome, endereco, referencia, telefone, aliases = [campo.strip() for campo in linha[:5]]
    if not any((nome, endereco, referencia, telefone, aliases)):
        continue
    if not nome:
        raise RuntimeError(f'Nome ausente na linha {numero} de unidades')
    unidades.append({'nome': nome, 'endereco': endereco, 'referencia': referencia,
                     'telefone': telefone, 'aliases': [item.strip() for item in aliases.split('|') if item.strip()]})

agora = datetime.datetime.now(datetime.timezone.utc)
verificado = agora.replace(hour=(agora.hour // 12) * 12, minute=0, second=0, microsecond=0)
resultado = {'versao': 1, 'verificado_em': verificado.isoformat(), 'unidades': unidades}
DESTINO.parent.mkdir(parents=True, exist_ok=True)
DESTINO.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(unidades)} unidades sincronizadas.')

