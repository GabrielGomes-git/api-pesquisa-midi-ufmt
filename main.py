import sys
import subprocess

# ==========================================
# VERIFICAÇÃO E INSTALAÇÃO DE DEPENDÊNCIAS
# ==========================================
PACOTES_NECESSARIOS = ['requests', 'pandas', 'openpyxl']

print("🔄 Verificando dependências... / Checking dependencies... / Comprobando dependencias...")
for pacote in PACOTES_NECESSARIOS:
    try:
        __import__(pacote)
    except ImportError:
        print(f"📦 Dependência ausente encontrada. Instalando {pacote}... aguarde.")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pacote], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

import os
import re
from datetime import datetime
import time
import requests
import pandas as pd

# ==========================================
# DICIONÁRIO DE IDIOMAS
# ==========================================
MESSAGES = {
    '1': { # Português-BR
        'iniciando_sistema': "🚀 INICIANDO SISTEMA DE BUSCA DIRETA (OPENALEX)",
        'input_termo': "🔎 Digite o termo de busca: ",
        'processando': "📝 Buscando obras no OpenAlex para o termo: '{}'...",
        'pagina_processada': "✅ Página {} processada | Obras coletadas até agora: {}",
        'sucesso': "✨ SUCESSO! Arquivo salvo em: {}",
        'total_registros': "📈 Total de registros: {}",
        'nenhum_dado': "❌ Nenhum dado foi retornado para esta busca.",
        'erro_api': "⚠️ Erro ao acessar a API: {}"
    },
    '2': { # English (US)
        'iniciando_sistema': "🚀 STARTING DIRECT SEARCH SYSTEM (OPENALEX)",
        'input_termo': "🔎 Enter the search term: ",
        'processando': "📝 Searching for works on OpenAlex for the term: '{}'...",
        'pagina_processada': "✅ Page {} processed | Works collected so far: {}",
        'sucesso': "✨ SUCCESS! File saved at: {}",
        'total_registros': "📈 Total records: {}",
        'nenhum_dado': "❌ No data was returned for this search.",
        'erro_api': "⚠️ Error accessing the API: {}"
    },
    '3': { # Español (ES)
        'iniciando_sistema': "🚀 INICIANDO SISTEMA DE BÚSQUEDA DIRECTA (OPENALEX)",
        'input_termo': "🔎 Ingrese el término de búsqueda: ",
        'processando': "📝 Buscando obras en OpenAlex para el término: '{}'...",
        'pagina_processada': "✅ Página {} procesada | Obras recopiladas hasta ahora: {}",
        'sucesso': "✨ ¡ÉXITO! Archivo guardado en: {}",
        'total_registros': "📈 Total de registros: {}",
        'nenhum_dado': "❌ No se devolvieron datos para esta búsqueda.",
        'erro_api': "⚠️ Error al acceder a la API: {}"
    }
}

current_lang = '1'

# ==========================================
# FUNÇÕES DE APOIO
# ==========================================

def criar_pasta_resultado(termo_busca, idioma):
    termo_limpo = re.sub(r'[\\/*?:"<>|]', "", termo_busca).strip().replace(" ", "-").lower()
    if not termo_limpo:
        termo_limpo = "busca-openalex"

    agora = datetime.now()
    if idioma == '1' or idioma == '3': # PT-BR e ES
        data_str = agora.strftime("%d.%m.%Y-%Hh%Mmin")
    elif idioma == '2': # EN-US
        data_str = agora.strftime("%m.%d.%Y-%Ih%Mmin%p").lower()
    else:
        data_str = agora.strftime("%d.%m.%Y-%Hh%Mmin")
        
    nome_pasta = f"{termo_limpo}-{data_str}"
    
    os.makedirs(nome_pasta, exist_ok=True)
    return nome_pasta

def formatar_obra(work):
    """Extrai os dados do JSON do OpenAlex e formata para a planilha."""
    try:
        return {
            'ID_OpenAlex': work.get('id', '').split('/')[-1],
            'Link': work.get('id', '-'),
            'Tipo da publicação': work.get('type', '-'),
            'Título': work.get('title', '-'),
            'Ano': work.get('publication_year', '-'),
            'Instituição': work.get('primary_location', {}).get('source', {}).get('publisher', '-'),
            'Volume': work.get('primary_location', {}).get('volume', '-'),
            'Issue': work.get('primary_location', {}).get('issue', '-'),
            'Linguagem': work.get('language', '-'),
            'ISSN': work.get('primary_location', {}).get('source', {}).get('issn_l', '-'),
            'Autores': '; '.join([au.get('author', {}).get('display_name', '') for au in work.get('authorships', []) if au.get('author')]),
            'Tópicos': '; '.join([kw.get('display_name', '') for kw in work.get('concepts', [])[:5]]),
            'DOI': work.get('doi', '-'),
            'Citado_por': work.get('cited_by_count', 0),
            'Resumo': 'Disponível na API' if work.get('abstract_inverted_index') else '-',
            'Palavras_chave': '; '.join([kw.get('display_name', '') for kw in work.get('keywords', [])]),
            'Publicado_em': work.get('primary_location', {}).get('source', {}).get('display_name', '-'),
            'URL_OpenAlex': work.get('open_access', {}).get('oa_url', '-'),
        }
    except Exception:
        return None

# ==========================================
# BUSCA NA API OPENALEX
# ==========================================

def buscar_direto_openalex(termo):
    resultados = []
    
    url_base = "https://api.openalex.org/works"
    params = {
        'search': termo,
        'per-page': 200, 
        'cursor': '*'    
    }

    pagina = 1
    
    try:
        while True:
            resposta = requests.get(url_base, params=params, timeout=30)
            
            if resposta.status_code != 200:
                print(MESSAGES[current_lang]['erro_api'].format(resposta.status_code))
                break
                
            dados_json = resposta.json()
            obras = dados_json.get('results', [])
            
            if not obras:
                break 
                
            for work in obras:
                obra_formatada = formatar_obra(work)
                if obra_formatada:
                    resultados.append(obra_formatada)
            
            print(MESSAGES[current_lang]['pagina_processada'].format(pagina, len(resultados)), end='\r')
            
            next_cursor = dados_json.get('meta', {}).get('next_cursor')
            if not next_cursor:
                break 
                
            params['cursor'] = next_cursor
            pagina += 1
            
            time.sleep(0.5) 
            
    except Exception as e:
        print("\n" + MESSAGES[current_lang]['erro_api'].format(e))
        
    print() 
    return resultados

# ==========================================
# EXECUÇÃO PRINCIPAL
# ==========================================

if __name__ == "__main__":
    # Seleção de Idioma
    print("=" * 60)
    print("Selecione o Idioma / Select Language / Seleccione el Idioma:")
    print("1 - Português (BR)")
    print("2 - English (US)")
    print("3 - Español (ES)")
    escolha = input("Opção / Option / Opción (1/2/3) [Padrão: 1]: ").strip()
    
    if escolha in MESSAGES:
        current_lang = escolha
    else:
        current_lang = '1'

    print("\n" + "=" * 60)
    print(MESSAGES[current_lang]['iniciando_sistema'])
    print("=" * 60)
    
    termo = input(MESSAGES[current_lang]['input_termo'])
    nome_pasta = criar_pasta_resultado(termo, current_lang)
    
    print("\n" + "=" * 60)
    print(MESSAGES[current_lang]['processando'].format(termo))
    print("=" * 60)
    
    dados_finais = buscar_direto_openalex(termo)
    
    if dados_finais:
        df = pd.DataFrame(dados_finais)
        caminho_arquivo = os.path.join(nome_pasta, "resultado.xlsx")
        df.to_excel(caminho_arquivo, index=False)
        
        print("\n" + "="*60)
        print(MESSAGES[current_lang]['sucesso'].format(caminho_arquivo))
        print(MESSAGES[current_lang]['total_registros'].format(len(df)))
        print("="*60)
    else:
        print("\n" + MESSAGES[current_lang]['nenhum_dado'])
