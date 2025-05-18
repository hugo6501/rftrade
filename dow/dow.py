# dow/dow.py
import os
import glob
import logging
from datetime import datetime, timedelta
from dow_funcoes import baixar_debentures_csv, baixar_cris_cras_csv, baixar_curva_zero_csv, baixar_eventos_agenda

DOWNLOAD_DIR = os.path.abspath("../backend/datasets")
EVENTOS_DIR = os.path.abspath("../backend/eventos")

# === Função auxiliar ===
def obter_data_util():
    hoje = datetime.today()
    if hoje.weekday() == 0:
        return hoje.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=3)
    elif hoje.weekday() == 6:
        return hoje.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=2)
    else:
        return hoje.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)


def rotina_coleta():
    print("[INFO] Iniciando rotina de coleta diária...")
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    os.makedirs(EVENTOS_DIR, exist_ok=True)

    data_util = obter_data_util().strftime("%Y%m%d")
    deb = baixar_debentures_csv()
    cri = baixar_cris_cras_csv(data_util)
    cz = baixar_curva_zero_csv(data_util)

    if not all([deb, cri, cz]):
        print("[ERRO] Falha em uma ou mais etapas de download. Encerrando.")
        return

    from dow_unificador import unificar_dados
    df_unificado = unificar_dados(deb, cri)
    df_unificado.to_csv(os.path.join(DOWNLOAD_DIR, f"ativos_unificados_{data_util}.csv"), index=False)

    codigos = df_unificado['Código'].dropna().unique()
    for codigo in codigos:
        try:
            baixar_eventos_agenda(codigo)
        except Exception as e:
            print(f"[ERRO] Evento {codigo}: {e}")

    print("[✓] Rotina de coleta concluída com sucesso.")


if __name__ == "__main__":
    rotina_coleta()
    