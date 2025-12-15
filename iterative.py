import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import os
from datetime import datetime

# Configurações
BASE_URL = "https://www3.bcb.gov.br"
ACTION_URL = f"{BASE_URL}/CALCIDADAO/publico/corrigirPelaSelic.do?method=corrigirPelaSelic"
DATA_FINAL = "28/07/2025"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Content-Type': 'application/x-www-form-urlencoded'
}

# Dados a serem processados
dados = [
    ('11/05/2023', 0.0),
    ('28/06/2023', 138.7),
    ('28/06/2023', 65.64),
    ('28/06/2023', 965.68),
    ('05/10/2023', 191.22),
    ('05/10/2023', 973.81),
    ('05/10/2023', 138.7),
    ('21/08/2023', 203.57),
    ('21/08/2023', 994.57),
    ('21/08/2023', 125.33),
    ('26/10/2023', 1002.5),
    ('07/11/2023', 207.52),
    ('07/02/2024', 127.76),
    ('06/10/2023', 194.2),
    ('29/11/2023', 1150.56),
    ('26/12/2023', 195.58),
    ('07/02/2024', 213.0),
    ('22/12/2023', 168.48),
    ('19/12/2023', 1192.92),
    ('19/06/2024', 240.66),
    ('27/12/2023', 234.33),
    ('26/12/2023', 1206.69),
    ('26/12/2023', 170.43),
    ('06/05/2024', 170.43),
    ('28/02/2024', 1206.69),
    ('21/11/2024', 234.33),
    ('06/05/2024', 212.99),
    ('19/11/2024', 2066.46),
    ('26/03/2024', 172.37),
    ('26/03/2024', 1227.56),
    ('06/05/2024', 175.1),
    ('26/04/2024', 1211.81),
    ('29/04/2024', 175.1),
    ('03/07/2024', 219.78),
    ('09/07/2024', 169.0),
    ('08/07/2024', 206.42),
    ('09/07/2024', 169.0),
    ('26/08/2024', 169.0),
    ('19/07/2024', 219.78),
    ('26/08/2024', 166.94),
    ('15/08/2024', 217.1),
    ('15/08/2024', 1294.4),
    ('20/09/2024', 222.9),
    ('23/09/2024', 1328.95),
    ('17/10/2024', 247.05),
    ('18/10/2024', 222.9),
    ('06/11/2024', 1328.95),
    ('08/11/2024', 118.9),
    ('17/12/2024', 1265.6),
    ('03/12/2024', 222.9),
    ('03/12/2024', 118.9),
    ('17/12/2024', 118.9),
    ('17/12/2024', 1265.6)
]

resultados = []
erros = []

def formatar_valor(valor):
    """Formata o valor no padrão brasileiro para o formulário"""
    return f"{valor:.2f}".replace('.', ',')

def parse_valor_corrigido(html):
    """Extrai o valor corrigido do HTML da resposta"""
    soup = BeautifulSoup(html, 'html.parser')
    
    # Tenta encontrar pelo padrão mais comum
    valor_tag = soup.find('td', class_='fundoPadraoAClaro3', string=lambda t: t and 'Valor corrigido' in t)
    if valor_tag:
        valor_td = valor_tag.find_next_sibling('td')
        if valor_td:
            valor_text = valor_td.get_text(strip=True).replace('R$', '')
            return valor_text
    
    # Tenta encontrar pela tabela de resultados
    tabela = soup.find('table', class_='tabela')
    if tabela:
        for row in tabela.find_all('tr'):
            cells = row.find_all('td')
            if len(cells) >= 2 and "Valor corrigido" in cells[0].get_text():
                return cells[1].get_text(strip=True).replace('R$', '')
    
    # Tenta encontrar mensagens de erro
    erro_tag = soup.find('span', style="color:red")
    if erro_tag:
        return f"ERRO: {erro_tag.get_text(strip=True)}"
    
    return None

def converter_valor(valor_str):
    """Converte a string do valor para float"""
    if valor_str is None:
        return None
        
    try:
        # Remove R$ e espaços, substitui vírgula por ponto
        cleaned = valor_str.replace('R$', '').strip().replace('.', '').replace(',', '.').replace('(REAL)', '')
        return float(cleaned)
    except (ValueError, TypeError):
        return valor_str  # Mantém a string original se não converter

# Cria pasta para backups de HTML
os.makedirs('html_backups', exist_ok=True)

for i, (data_inicial, valor) in enumerate(dados):
    try:
        # Prepara os dados do formulário
        payload = {
            'dataInicial': data_inicial,
            'dataFinal': DATA_FINAL,
            'valorCorrecao': formatar_valor(valor),
            'aba': '4'
        }
        
        print(f"\nProcessando {i+1}/{len(dados)}: {data_inicial} | R${valor:.2f}")
        
        # Envia a requisição POST
        response = requests.post(ACTION_URL, data=payload, headers=HEADERS)
        response.raise_for_status()
        
        # Backup do HTML para análise
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(f'html_backups/{timestamp}_{data_inicial.replace("/","-")}_{valor}.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        
        # Processa o resultado
        valor_corrigido_str = parse_valor_corrigido(response.text)
        valor_corrigido = converter_valor(valor_corrigido_str)
        
        if valor_corrigido is None:
            print(f"  AVISO: Valor corrigido não encontrado para {data_inicial} | R${valor:.2f}")
            print(f"  Verifique o arquivo: html_backups/{timestamp}_{data_inicial.replace('/','-')}_{valor}.html")
            resultado = "NÃO ENCONTRADO"
        else:
            print(f"  Sucesso: R${valor:.2f} → R${valor_corrigido if isinstance(valor_corrigido, float) else valor_corrigido_str}")
            resultado = valor_corrigido
        
        resultados.append({
            'Data Inicial': data_inicial,
            'Valor Original': valor,
            'Data Final': DATA_FINAL,
            'Valor Corrigido': resultado
        })
        
    except Exception as e:
        erro_msg = f"Erro no item ({data_inicial}, {valor:.2f}): {str(e)}"
        print(erro_msg)
        erros.append(erro_msg)
        resultados.append({
            'Data Inicial': data_inicial,
            'Valor Original': valor,
            'Data Final': DATA_FINAL,
            'Valor Corrigido': f"ERRO: {str(e)}"
        })
    
    # Intervalo entre requisições para evitar sobrecarga
    time.sleep(2)

# Salva os resultados em Excel
df = pd.DataFrame(resultados)
df.to_excel('resultados_correcao_selic.xlsx', index=False)

# Salva erros em arquivo separado
if erros:
    with open('erros_processamento.txt', 'w') as f:
        f.write("\n".join(erros))

print("\nProcesso concluído!")
print(f"Resultados salvos em 'resultados_correcao_selic.xlsx'")
print(f"Total de itens processados: {len(dados)}")
print(f"Itens com sucesso: {len([r for r in resultados if not isinstance(r['Valor Corrigido'], str) or 'ERRO' not in str(r['Valor Corrigido'])])}")
print(f"Erros encontrados: {len(erros)}")
if erros:
    print(f"Detalhes dos erros salvos em 'erros_processamento.txt'")