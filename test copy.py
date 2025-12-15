import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from datetime import datetime

# Configurações
BASE_URL = "https://www3.bcb.gov.br"
ACTION_URL = f"{BASE_URL}/CALCIDADAO/publico/corrigirPelaSelic.do?method=corrigirPelaSelic"
DATA_FINAL = "28/07/2025"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

# Dados a serem processados
dados = [
    ('11/05/2023', 0.0), ('28/06/2023', 138.7), ('28/06/2023', 65.64), 
    # ... (todos os demais dados fornecidos)
    ('03/12/2024', 222.9), ('03/12/2024', 118.9), ('17/12/2024', 118.9), ('17/12/2024', 1265.6)
]

resultados = []

for data_inicial, valor in dados:
    try:
        # 1) faz o POST e o parsing da tabela...
        payload = {
            'dataInicial': data_inicial,
            'dataFinal': DATA_FINAL,
            'valorCorrecao': f"{valor:.2f}".replace('.', ','),
            'aba': '4'
        }
        resp = requests.post(ACTION_URL, data=payload, headers=HEADERS)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')

        # 2) extrai o valor corrigido
        valor_corrigido = None
        tabela = soup.find('table', class_='tabela')
        if tabela:
            for row in tabela.find_all('tr'):
                cells = row.find_all('td')
                if len(cells) == 2 and "Valor corrigido" in cells[0].get_text():
                    txt = cells[1].get_text().replace('R$', '').strip()
                    txt = txt.replace('.', '').replace(',', '.')
                    valor_corrigido = float(txt)
                    break

    except Exception as e:
        # em caso de erro de requisição ou parsing, marcamos None
        print(f"Erro ao processar {data_inicial} | R${valor:.2f}: {e}")
        valor_corrigido = None

    # 3) adiciona UMA vez ao resultados, seja qual for o valor_corrigido
    resultados.append({
        'Data Inicial': data_inicial,
        'Valor Original': valor,
        'Data Final': DATA_FINAL,
        'Valor Corrigido': valor_corrigido
    })

    # 4) só aqui imprimimos, sem correr risco de formatar None
    if valor_corrigido is not None:
        print(f"Processado: {data_inicial} | R${valor:.2f} → R${valor_corrigido:.2f}")
    else:
        print(f"Processado: {data_inicial} | R${valor:.2f} → sem resultado")

    time.sleep(1.5)


# Salva os resultados em Excel
df = pd.DataFrame(resultados)
df.to_excel('resultados_correcao_selic.xlsx', index=False)
print("Arquivo 'resultados_correcao_selic.xlsx' salvo com sucesso!")