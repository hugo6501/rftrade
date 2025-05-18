# dow/dow_funcoes.py
import os
import glob
import requests
import time
import warnings
import pandas as pd
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

DOWNLOAD_DIR = os.path.abspath("../backend/datasets")
EVENTOS_DIR = os.path.abspath("../backend/eventos")


def baixar_debentures_csv():
    data_util = datetime.today().strftime("%y%m%d")
    nome_base = f"db{data_util}"
    nome_csv = f"debentures_{datetime.today().strftime('%Y%m%d')}.csv"
    caminho_csv = os.path.join(DOWNLOAD_DIR, nome_csv)

    if os.path.exists(caminho_csv):
        return caminho_csv

    url_txt = f"https://www.anbima.com.br/informacoes/merc-sec-debentures/arqs/{nome_base}.txt"
    caminho_txt = os.path.join(DOWNLOAD_DIR, f"{nome_base}.txt")

    try:
        resposta = requests.get(url_txt)
        resposta.raise_for_status()
        with open(caminho_txt, "wb") as f:
            f.write(resposta.content)

        with open(caminho_txt, "r", encoding="latin1") as f:
            linhas = f.readlines()

        with open(caminho_csv, "w", encoding="utf-8") as f:
            for linha in linhas:
                f.write(linha)

        os.remove(caminho_txt)
        return caminho_csv

    except Exception as e:
        print(f"[ERRO] Debêntures: {e}")
        return None


def baixar_cris_cras_csv(data_util):
    nome_final = f"cris_cras_{data_util}.csv"
    caminho_final = os.path.join(DOWNLOAD_DIR, nome_final)

    if os.path.exists(caminho_final):
        return caminho_final

    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("user-agent=Mozilla/5.0")
    options.add_experimental_option("prefs", {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
        "download.default_directory": DOWNLOAD_DIR,
    })

    try:
        driver = webdriver.Chrome(options=options)
        driver.get("https://data.anbima.com.br/busca/certificado-de-recebiveis?view=precos")

        WebDriverWait(driver, 300).until(
            lambda d: any("csv" in a.text.lower() for a in d.find_elements(By.CSS_SELECTOR, "a.anbima-ui-toolbar__link"))
        )

        botoes = driver.find_elements(By.CSS_SELECTOR, "a.anbima-ui-toolbar__link")
        botao_csv = next((b for b in botoes if "csv" in b.text.lower()), None)
        driver.execute_script("arguments[0].click();", botao_csv)
        time.sleep(15)

        arquivos_csv = glob.glob(os.path.join(DOWNLOAD_DIR, "*.csv"))
        arquivos_possiveis = [f for f in arquivos_csv if 'cra' in f.lower() or 'cri' in f.lower()]
        if arquivos_possiveis:
            arquivo_recente = max(arquivos_possiveis, key=os.path.getmtime)
            os.rename(arquivo_recente, caminho_final)
            return caminho_final
        else:
            raise Exception("Nenhum arquivo CSV identificado.")

    except Exception as e:
        print(f"[ERRO] CRIs/CRAs: {e}")
        return None
    finally:
        driver.quit()


def baixar_curva_zero_csv(data_util):
    nome_csv = f"curva_zero_{data_util}.csv"
    caminho_csv = os.path.join(DOWNLOAD_DIR, nome_csv)

    if os.path.exists(caminho_csv):
        return caminho_csv

    url = "https://www.anbima.com.br/informacoes/est-termo/CZ.asp"
    try:
        response = requests.get(url)
        response.raise_for_status()

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tabelas = pd.read_html(response.text, flavor='bs4')

        if tabelas:
            df = tabelas[0]
            df.to_csv(caminho_csv, index=False)
            return caminho_csv
        else:
            return None
    except Exception as e:
        print(f"[ERRO] Curva Zero: {e}")
        return None


def baixar_eventos_agenda(codigo_ativo):
    nome_arquivo = os.path.join(EVENTOS_DIR, f"{codigo_ativo.upper()}.csv")

    if os.path.exists(nome_arquivo):
        return pd.read_csv(nome_arquivo)

    if codigo_ativo.upper().startswith("CRA") or codigo_ativo[0].isdigit():
        url_base = "https://data.anbima.com.br/certificado-de-recebiveis"
    else:
        url_base = "https://data.anbima.com.br/debentures"

    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("user-agent=Mozilla/5.0")

    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(60)

    try:
        pagina = 1
        eventos = []
        while True:
            url = f"{url_base}/{codigo_ativo}/agenda?page={pagina}"
            driver.get(url)
            time.sleep(5)
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            tabela = soup.find('table', class_='anbima-ui-table')
            if not tabela:
                break
            linhas = tabela.find_all('tr')[1:]
            for linha in linhas:
                eventos.append([td.get_text(strip=True) for td in linha.find_all('td')])
            pagina += 1

        if eventos:
            colunas = [th.get_text(strip=True) for th in tabela.find_all('th')]
            df = pd.DataFrame(eventos, columns=colunas)
            df.to_csv(nome_arquivo, index=False)
            return df
        else:
            return pd.DataFrame()

    finally:
        driver.quit()
