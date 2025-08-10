import os
import glob
import pandas as pd
import requests
import time
import warnings
import logging
import subprocess
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Diretório padrão
DOWNLOAD_DIR = os.path.abspath("backend/datasets")
EVENTOS_DIR = os.path.abspath("backend/eventos")

# === Função auxiliar para criar diretório ===
def criar_diretorio(path):
    if not os.path.exists(path):
        os.makedirs(path)

# === Utilitário para nome dos arquivos ANBIMA ===
def obter_data_util():
    hoje = datetime.today()
    if hoje.weekday() == 0:
        return hoje - timedelta(days=3)
    elif hoje.weekday() == 6:
        return hoje - timedelta(days=2)
    else:
        return hoje - timedelta(days=1)

# === Baixar Debêntures via TXT ===
def baixar_debentures_csv():
    data_util = obter_data_util()
    nome_base = f"db{data_util.strftime('%y%m%d')}"
    nome_csv = f"debentures_{data_util.strftime('%Y%m%d')}.csv"
    caminho_csv = os.path.join(DOWNLOAD_DIR, nome_csv)

    if os.path.exists(caminho_csv):
        print("[✓] Debêntures já disponíveis.")
        return caminho_csv

    url_txt = f"https://www.anbima.com.br/informacoes/merc-sec-debentures/arqs/{nome_base}.txt"
    caminho_txt = os.path.join(DOWNLOAD_DIR, f"{nome_base}.txt")

    try:
        resposta = requests.get(url_txt)
        resposta.raise_for_status()
        with open(caminho_txt, "wb") as f:
            f.write(resposta.content)
        print("[✓] Debêntures TXT baixado com sucesso.")

        with open(caminho_txt, "r", encoding="latin1") as f:
            linhas = f.readlines()

        with open(caminho_csv, "w", encoding="utf-8") as f:
            for linha in linhas:
                f.write(linha)

        os.remove(caminho_txt)
        print("[✓] Debêntures convertido para CSV.")
        return caminho_csv
    except Exception as e:
        print(f"[X] Erro no download/conversão de Debêntures: {e}")
        return None

# Configuração do logger
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')
logger = logging.getLogger(__name__)

# === Baixar CRIs/CRAs ===
def baixar_cris_cras_csv(data_util):
    nome_final = f"cris_cras_{data_util}.csv"
    caminho_final = os.path.join(DOWNLOAD_DIR, nome_final)

    if os.path.exists(caminho_final):
        logger.info("CRIs/CRAs já disponíveis.")
        return caminho_final

    options = Options()
    # MODO VISÍVEL: remover headless
    # options.add_argument("--headless=new")  # <-- removido para permitir navegador visível
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
    options.add_experimental_option("prefs", {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
        "download.default_directory": DOWNLOAD_DIR,
    })

    logger.info("Iniciando Selenium para CRIs/CRAs...")
    try:
        driver = webdriver.Chrome(options=options)
        url = "https://data.anbima.com.br/busca/certificado-de-recebiveis?view=precos"
        driver.get(url)

        # Espera até 5 minutos o botão CSV aparecer, após a página estar pronta
        WebDriverWait(driver, 300).until(
            lambda drv: any(
                "csv" in a.text.lower() for a in drv.find_elements(By.CSS_SELECTOR, "a.anbima-ui-toolbar__link")
            )
        )

        botoes = driver.find_elements(By.CSS_SELECTOR, "a.anbima-ui-toolbar__link")
        botao_csv = next((b for b in botoes if "csv" in b.text.lower()), None)

        if not botao_csv:
            with open("anbima_cris_cras_debug.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            raise Exception("Botão CSV não encontrado mesmo após timeout.")

        driver.execute_script("arguments[0].click();", botao_csv)
        logger.info("Clique no botão CSV executado.")

        time.sleep(15)  # Aguarda o download começar

        arquivos_csv = glob.glob(os.path.join(DOWNLOAD_DIR, "*.csv"))
        arquivos_possiveis = [f for f in arquivos_csv if 'cra' in f.lower() or 'cri' in f.lower()]

        if arquivos_possiveis:
            arquivo_recente = max(arquivos_possiveis, key=os.path.getmtime)
            os.rename(arquivo_recente, caminho_final)
            logger.info("CRIs/CRAs baixados com sucesso.")
            return caminho_final
        else:
            raise Exception("Nenhum arquivo CSV de CRIs/CRAs encontrado após clique no botão.")

    except Exception as e:
        logger.error(f"Erro ao baixar CRIs/CRAs: {e}")
        logger.warning("Aplicando fallback: tentando carregar versão mais recente de CRIs/CRAs já salva...")

        arquivos_antigos = sorted(glob.glob(os.path.join(DOWNLOAD_DIR, "cris_cras_*.csv")), key=os.path.getmtime, reverse=True)
        if arquivos_antigos:
            logger.info(f"Fallback bem-sucedido: usando arquivo existente {os.path.basename(arquivos_antigos[0])}")
            return arquivos_antigos[0]
        else:
            logger.error("Nenhum arquivo antigo de CRIs/CRAs disponível no diretório datasets.")
            return None

    finally:
        try:
            driver.quit()
        except:
            pass

# === Baixar Curva Zero ===
def baixar_curva_zero_csv(data_util):
    nome_csv = f"curva_zero_{data_util}.csv"
    caminho_csv = os.path.join(DOWNLOAD_DIR, nome_csv)

    if os.path.exists(caminho_csv):
        print("[✓] Curva Zero já disponível.")
        return caminho_csv

    url = "https://www.anbima.com.br/informacoes/est-termo/CZ.asp"
    try:
        response = requests.get(url)
        response.raise_for_status()

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tabelas = pd.read_html(response.text, flavor='bs4')

        if tabelas:
            df_curva = tabelas[0]
            df_curva = df_curva.iloc[9:].reset_index(drop=True)
            df_curva.columns = df_curva.iloc[0].str.strip()
            df_curva = df_curva.drop(0).reset_index(drop=True)
            df_curva = df_curva[df_curva[df_curva.columns[0]].notna()].reset_index(drop=True)
            df_curva = df_curva.iloc[:68].reset_index(drop=True)

            df_curva = df_curva.iloc[:, :4]
            df_curva.columns = df_curva.columns.str.strip()

            df_curva = df_curva.rename(columns={
                df_curva.columns[0]: 'Vértices',
                df_curva.columns[3]: 'Inflação Implícita'
            })

            df_curva['Vértices'] = df_curva['Vértices'].astype(str).str.replace('[.,]', '', regex=True)
            df_curva['Vértices'] = pd.to_numeric(df_curva['Vértices'], errors='coerce').astype('Int64')

            for col in df_curva.columns[1:]:
                df_curva[col] = pd.to_numeric(df_curva[col].str.replace(',', '.', regex=False), errors='coerce') / 1000000
                df_curva[col] = df_curva[col].map(lambda x: f'{x:.6%}'.replace('.', '#').replace(',', '.').replace('#', ',') if pd.notnull(x) else '')

                if col == df_curva.columns[2]:
                    df_curva[col] = df_curva[col].replace('', pd.NA).ffill()
                elif col == df_curva.columns[3]:
                    col2 = df_curva.columns[1]
                    col3 = df_curva.columns[2]

                    def calcular_diferenca(row):
                        try:
                            v2_raw = str(row[col2]).replace(',', '.').replace('%', '')
                            v3_raw = str(row[col3]).replace(',', '.').replace('%', '')

                            if not v2_raw.strip() or not v3_raw.strip():
                                return ''

                            v2 = float(v2_raw) / 100
                            v3 = float(v3_raw) / 100

                            resultado = ((1 + v3) / (1 + v2)) - 1
                            return f"{resultado:.6%}".replace('.', '#').replace(',', '.').replace('#', ',')
                        except:
                            return ''

                    df_curva[col] = df_curva.apply(calcular_diferenca, axis=1)

            df_curva.to_csv(caminho_csv, index=False)
            print("[✓] Curva Zero salva com sucesso.")
            return caminho_csv
        else:
            print("[X] Nenhuma tabela encontrada na página da Curva Zero.")
            return None
    except Exception as e:
        print(f"[X] Erro ao processar Curva Zero: {e}")
        return None

def baixar_eventos_agenda(codigo_ativo):
    pasta_eventos = "../backend/eventos"
    nome_arquivo = os.path.join(pasta_eventos, f"{codigo_ativo.upper()}.csv")

    if not os.path.exists(pasta_eventos):
        os.makedirs(pasta_eventos)

    if os.path.exists(nome_arquivo):
        print(f"[✓] Agenda já disponível para {codigo_ativo.upper()}. Pulando download.")
        return pd.read_csv(nome_arquivo)

    # === Determina o prefixo correto da URL ===
    if codigo_ativo.upper().startswith("CRA") or codigo_ativo[0].isdigit():
        url_base = "https://data.anbima.com.br/certificado-de-recebiveis"
    else:
        url_base = "https://data.anbima.com.br/debentures"

    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(60)

    try:
        print(f"[INFO] Iniciando download da agenda para {codigo_ativo.upper()}...")
        pagina = 1
        todos_eventos = []
        colunas = []

        while True:
            url = f"{url_base}/{codigo_ativo}/agenda?page={pagina}"
            print(f"[INFO] Acessando {url}...")
            driver.get(url)
            time.sleep(10)

            soup = BeautifulSoup(driver.page_source, 'html.parser')
            tabela = soup.find('table', class_='anbima-ui-table')

            if not tabela:
                if pagina == 1:
                    raise Exception("Tabela de eventos não encontrada no HTML renderizado.")
                break

            if not colunas:
                colunas = [th.get_text(strip=True) for th in tabela.find_all('th')]

            linhas = tabela.find_all('tr')[1:]
            if not linhas:
                break

            eventos_pagina = []
            for linha in linhas:
                colunas_linha = linha.find_all('td')
                if colunas_linha:
                    eventos_pagina.append([col.get_text(strip=True) for col in colunas_linha])

            if not eventos_pagina:
                break

            todos_eventos.extend(eventos_pagina)

            print(f"[INFO] Página {pagina} coletada com {len(eventos_pagina)} eventos.")
            pagina += 1

        df = pd.DataFrame(todos_eventos, columns=colunas)
        df.to_csv(nome_arquivo, index=False, encoding='utf-8')
        print(f"[✓] Eventos extraídos: {len(df)} registros")
        print(f"[✓] Eventos salvos com sucesso em: {nome_arquivo}")

        html_debug = os.path.join(pasta_eventos, f"{codigo_ativo}_debug.html")
        if os.path.exists(html_debug):
            os.remove(html_debug)

        return df

    finally:
        driver.quit()

def carregar_dados_unificados():
    criar_diretorio(DOWNLOAD_DIR)
    data_util = obter_data_util().strftime("%Y%m%d")

    deb = baixar_debentures_csv()
    cri = baixar_cris_cras_csv(data_util)
    cz = baixar_curva_zero_csv(data_util)

    if not deb:
        raise Exception("[X] Falha no download de Debêntures. O aplicativo será encerrado.")
    if not cri:
        raise Exception("[X] Falha no download de CRIs/CRAs. O aplicativo será encerrado.")
    if not cz:
        raise Exception("[X] Falha no download da Curva Zero. O aplicativo será encerrado.")

    with open(deb, encoding="latin1") as f:
        linhas = f.readlines()
        colunas = linhas[2].strip().split('@')
    dados = linhas[3:]
    df_deb_raw = pd.DataFrame([linha.strip().split('@') for linha in dados], columns=colunas)
    df_deb_raw.columns = df_deb_raw.columns.str.strip()

    # Leitura e limpeza do CSV de CRIs/CRAs
    df_cri_raw = pd.read_csv(cri, sep=';', encoding='latin1')
    df_cri_raw.columns = df_cri_raw.columns.str.strip()

    # FILTRO: manter somente registros com a data de referência mais recente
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
    df_unificado['Taxa de Emissão'] = df_unificado['Taxa de Emissão'].map(lambda x: f'{x:,.6f}'.replace('.', '#').replace(',', '.').replace('#', ',') if pd.notnull(x) else '')

    df_unificado['PU PAR'] = pd.to_numeric(df_unificado['PU'].str.replace(',', '.', regex=False), errors='coerce') / (
        pd.to_numeric(df_unificado['% PU PAR'].str.replace(',', '.', regex=False), errors='coerce') / 100
    )
    df_unificado['PU PAR'] = df_unificado['PU PAR'].map(
        lambda x: f'{x:,.6f}'.replace('.', '#').replace(',', '.').replace('#', ',') if pd.notnull(x) else ''
    )

    # Caminho completo para o arquivo do dia
    caminho_unificado = os.path.join(DOWNLOAD_DIR, f"ativos_unificados_{data_util}.csv")

    # Aviso se for sobrescrever
    if os.path.exists(caminho_unificado):
        print(f"[INFO] Sobrescrevendo versão existente: {os.path.basename(caminho_unificado)}")

    # Salva o arquivo final
    df_unificado.to_csv(caminho_unificado, index=False)
    print(f"[✓] Arquivo atualizado salvo: {caminho_unificado}")

    return caminho_unificado


    
def commit_automatico_git(arquivo):
    try:
        projeto_root = os.path.abspath("..")
        subprocess.run(["git", "add", arquivo], cwd=projeto_root)
        subprocess.run(["git", "commit", "-m", "update ativos_unificados do dia"], cwd=projeto_root)
        subprocess.run(["git", "push"], cwd=projeto_root)
        print("[✓] Arquivo enviado ao GitHub com sucesso.")
    except Exception as e:
        print(f"[ERRO] Falha ao tentar enviar arquivos ao GitHub: {e}")

# === Função principal de execução ===
if __name__ == '__main__':
    df_unificado = carregar_dados_unificados()
    df_curva = pd.read_csv(glob.glob(os.path.join(DOWNLOAD_DIR, "curva_zero_*.csv"))[-1], encoding='utf-8')
    data_util = obter_data_util().strftime("%Y%m%d")

    ativos_path = os.path.join(DOWNLOAD_DIR, f"ativos_unificados_{data_util}.csv")
    if os.path.exists(ativos_path):
        df_unificado = pd.read_csv(ativos_path, encoding="utf-8")
        codigos = df_unificado['Código'].dropna().unique()
        for codigo in codigos:
            try:
                baixar_eventos_agenda(codigo)
            except Exception as e:
                print(f"[ERRO] Falha ao baixar agenda de {codigo}: {e}")

    print("[✓] Todas as bases e eventos foram processados.")
    caminho = carregar_dados_unificados()
    commit_automatico_git(caminho)

    # Carregar a versão mais recente do unificado
    arquivo_unificado = max(glob.glob(os.path.join(DOWNLOAD_DIR, "ativos_unificados_*.csv")), key=os.path.getmtime)
    df_unificado = pd.read_csv(arquivo_unificado, encoding='utf-8')

    # Códigos de ativos únicos
    codigos_unificados = set(df_unificado['Código'].dropna().astype(str))

    # Arquivos existentes na pasta eventos
    arquivos_eventos = set(os.path.splitext(f)[0] for f in os.listdir(EVENTOS_DIR) if f.endswith('.csv'))

    # Identificar ativos que estão faltando
    faltando = codigos_unificados - arquivos_eventos

    print(f"[INFO] Total de ativos no CSV: {len(codigos_unificados)}")
    print(f"[INFO] Total de arquivos na pasta eventos: {len(arquivos_eventos)}")
    print(f"[INFO] Total de ativos faltando: {len(faltando)}")
    print(f"[INFO] Códigos faltando (amostra): {list(faltando)[:10]}")
