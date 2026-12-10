import csv
import datetime
import io
import json
import pathlib
import unicodedata
import urllib.request

URL = 'https://docs.google.com/spreadsheets/d/1YAGJZH1opyGUeWLuzv96CxRRO-e1qqpWokYArFwOOic/gviz/tq?tqx=out:csv&gid=0'
DESTINO = pathlib.Path('docs/preparos-centralizados.json')

def normalizar(valor):
    return ''.join(c for c in unicodedata.normalize('NFD', valor) if unicodedata.category(c) != 'Mn').strip().upper()

with urllib.request.urlopen(URL, timeout=30) as resposta:
    if resposta.status != 200:
        raise RuntimeError('Planilha indisponível')
    dados = resposta.read(4_000_001)
    if len(dados) > 4_000_000:
        raise RuntimeError('Planilha excede o limite de tamanho')
    texto = dados.decode('utf-8-sig')

linhas = list(csv.reader(io.StringIO(texto)))
cabecalho = ['SIGTAP', 'CODIGO INTERNO', 'PROCEDIMENTO', 'GRUPO SUGERIDO', 'STATUS', 'ORIENTACAO']
if not linhas or [normalizar(c) for c in linhas[0][:6]] != cabecalho:
    raise RuntimeError('Cabeçalho inesperado; nenhum dado será publicado')

preparos = []
codigos = set()
for numero, linha in enumerate(linhas[1:], 2):
    linha += [''] * (6 - len(linha))
    if normalizar(linha[4]) != 'APROVADO':
        continue
    codigo, nome, orientacao = linha[0].strip(), linha[2].strip(), linha[5].strip()
    if not codigo.isascii() or not codigo.isdigit() or len(codigo) > 10 or not nome or not orientacao:
        raise RuntimeError(f'Linha aprovada {numero} sem código SIGTAP, nome ou orientação válida')
    codigo = codigo.zfill(10)
    if codigo in codigos:
        raise RuntimeError(f'Código SIGTAP aprovado duplicado na linha {numero}')
    codigos.add(codigo)
    preparos.append({'sigtap': codigo, 'nome': nome, 'orientacao': orientacao})

agora = datetime.datetime.now(datetime.timezone.utc)
verificado = agora.replace(hour=(agora.hour // 12) * 12, minute=0, second=0, microsecond=0)
resultado = {'versao': 1, 'verificado_em': verificado.isoformat(), 'preparos': preparos}
DESTINO.parent.mkdir(parents=True, exist_ok=True)
DESTINO.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'{len(preparos)} preparos aprovados sincronizados.')

