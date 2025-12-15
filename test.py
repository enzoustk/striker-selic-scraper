import requests
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

def corrigir_selic_bc(data_inicial, valor, data_final="28/07/2025", arquivo_saida="selic_correcao.xlsx"):
    """
    Corrige um único valor pela SELIC Over composta dia a dia,
    usando a série 11 (Selic Diário) do BCB e pulando o primeiro dia
    para reproduzir o método oficial.
    """
    # 1) Busca a série diária Over (% a.d.)
    url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.11/dados"
    params = {
        "formato": "json",
        "dataInicial": data_inicial,
        "dataFinal": data_final
    }
    resp = requests.get(url, params=params)
    resp.raise_for_status()
    serie = resp.json()  # lista de {'data': 'dd/MM/yyyy', 'valor': '0,0000'}

    if len(serie) < 2:
        raise ValueError("Não há dados suficientes para compor a correção.")

    # 2) Compõe o fator diário, pulando o primeiro registro
    fator = 1.0
    for rec in serie[1:]:
        taxa_diaria = float(rec["valor"].replace(",", ".")) / 100
        fator *= (1 + taxa_diaria)

    valor_corrigido = valor * fator

    # 3) Monta DataFrame de saída
    df = pd.DataFrame([{
        "Data Inicial": data_inicial,
        "Valor Original (R$)": valor,
        "Data Final": data_final,
        "Fator de Correção": round(fator, 8),
        "Valor Corrigido (R$)": round(valor_corrigido, 2)
    }])

    # 4) Grava em Excel com formatação
    with pd.ExcelWriter(arquivo_saida, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Correção Selic", index=False)
        wb = writer.book
        ws = writer.sheets["Correção Selic"]

        # cabeçalho escuro + fonte branca
        header_fill = PatternFill("solid", fgColor="1F497D")
        header_font = Font(color="FFFFFF", bold=True)
        for col in range(1, len(df.columns) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font

        # ajustar largura
        for col in ws.columns:
            w = max(len(str(c.value)) for c in col) + 2
            ws.column_dimensions[col[0].column_letter].width = w

        # formata monetário e fator
        ws["B2"].number_format = "#,##0.00"
        ws["D2"].number_format = "0.00000000"
        ws["E2"].number_format = "#,##0.00"

    return df, valor_corrigido

if __name__ == "__main__":
    data0 = "07/11/2023"
    valor0 = 207.52
    df, resultado = corrigir_selic_bc(data0, valor0)
    print(f"Valor corrigido de R$ {valor0:.2f} em {data0} até 28/07/2025: R$ {resultado}")
    print(df)
