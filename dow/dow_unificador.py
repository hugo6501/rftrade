# dow/dow_unificador.py
import pandas as pd


def unificar_dados(deb_path, cri_path):
    with open(deb_path, encoding="latin1") as f:
        linhas = f.readlines()
        colunas = linhas[2].strip().split('@')
    dados = linhas[3:]
    df_deb_raw = pd.DataFrame([linha.strip().split('@') for linha in dados], columns=colunas)
    df_deb_raw.columns = df_deb_raw.columns.str.strip()

    df_cri_raw = pd.read_csv(cri_path, sep=';', encoding='latin1')
    df_cri_raw.columns = df_cri_raw.columns.str.strip()

    df_cri_raw['Data de Referência'] = pd.to_datetime(df_cri_raw['Data de Referência'], dayfirst=True, errors='coerce')
    data_mais_recente = df_cri_raw['Data de Referência'].max()
    df_cri_raw = df_cri_raw[df_cri_raw['Data de Referência'] == data_mais_recente]

    df_deb = pd.DataFrame({
        'Código': df_deb_raw.iloc[:, 0],
        'Devedor': df_deb_raw.iloc[:, 1],
        'Vencimento': df_deb_raw.iloc[:, 2],
        'Condições de Emissão': df_deb_raw.iloc[:, 3],
        'Taxa Indicativa': df_deb_raw.iloc[:, 6],
        'PU': df_deb_raw.iloc[:, 10],
        '% PU PAR': df_deb_raw.iloc[:, 11],
        'Duration': df_deb_raw.iloc[:, 12],
        'B. Ref.': df_deb_raw.iloc[:, 14],
        'tipo': 'Debênture'
    })

    df_cri = pd.DataFrame({
        'Código': df_cri_raw.iloc[:, 5],
        'Devedor': df_cri_raw.iloc[:, 1],
        'Vencimento': df_cri_raw.iloc[:, 6],
        'Condições de Emissão': df_cri_raw.iloc[:, 7],
        'Taxa Indicativa': df_cri_raw.iloc[:, 10],
        'PU': df_cri_raw.iloc[:, 12],
        '% PU PAR': df_cri_raw.iloc[:, 13],
        'Duration': df_cri_raw.iloc[:, 14],
        'B. Ref.': df_cri_raw.iloc[:, 15],
    })

    df_cri['tipo'] = df_cri['Código'].apply(lambda x: 'CRI' if 'CRI' in str(x).upper() else 'CRA')

    df_unificado = pd.concat([df_deb, df_cri], ignore_index=True)

    def extrair_indexador_taxa(texto):
        if pd.isna(texto):
            return pd.Series([None, None])
        texto = str(texto).strip().upper()

        if 'DO DI' in texto:
            indexador = '% CDI'
        elif 'DI' in texto:
            indexador = 'CDI +'
        elif 'IPCA' in texto:
            indexador = 'IPCA'
        else:
            indexador = None

        try:
            precent_pos = texto.find('%')
            if precent_pos != -1:
                trecho = texto[:precent_pos]
                candidatos = [x for x in trecho.split() if any(c.isdigit() for c in x)]
                if candidatos:
                    taxa_raw = candidatos[-1].replace(',', '.').replace('+', '').replace('-', '')
                    sinal = '-' if '-' in trecho else '+'
                    taxa = float(taxa_raw)
                    if sinal == '-':
                        taxa = -taxa
                else:
                    taxa = None
            else:
                taxa = None
        except:
            taxa = None

        return pd.Series([indexador, taxa])

    df_unificado[['Indexador', 'Taxa de Emissão']] = df_unificado['Condições de Emissão'].apply(extrair_indexador_taxa)
    return df_unificado
