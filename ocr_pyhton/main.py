import os

import pytesseract

os.environ["TESSDATA_PREFIX"] = "/opt/homebrew/share/tessdata/"
import re

import cv2
import pandas as pd
from pdf2image import convert_from_path

PASTA_FATURAS="faturas"
ARQUIVO_EXCELL="faturas_extraidas.xlsx"

EXTENSOES_IMAGEM = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tiff", ".tif", ".webp")

def _processar_imagem_ocr(imagem_cv):
    
    cinza = cv2.cvtColor(imagem_cv, cv2.COLOR_BGR2GRAY)
    _, binarizada = cv2.threshold(cinza, 150, 255, cv2.THRESH_BINARY)
    return pytesseract.image_to_string(binarizada, lang="por")

def extrair_texto_pdf(caminho_pdf):
    paginas = convert_from_path(caminho_pdf, dpi=300)
    imagem = paginas[0]
    imagem.save("temp.img", "PNG")
    imagem_cv = cv2.imread("temp.img")
    return _processar_imagem_ocr(imagem_cv)

def extrair_texto_imagem(caminho_imagem):
    imagem_cv = cv2.imread(caminho_imagem)
    if imagem_cv is None:
        raise ValueError(f"Não foi possível ler a imagem: {caminho_imagem}")
    return _processar_imagem_ocr(imagem_cv)

def extrair_dados(texto):
    def encontrar(padrao,texto):
        match = re.search(padrao,texto)
        return match.group(1).strip() if match else ""

    dados = {
        "Empresa": encontrar(r"Empresa:\s*(.+)", texto),
        "NIF Empresa": encontrar(r"NIF:\s*(\d+)", texto),
        "Cliente": encontrar(r"Cliente:\s*(.+)", texto),
        "NIF Cliente": encontrar(r"NIF Cliente:\s*(\d+)", texto),
        "Endereço": encontrar(r"Endereço:\s*(.+)",texto),
        "Data de Emissão": encontrar(r"Data de Emissão:\s*(\d{2}/\d{2}/\d{4})", texto),
        "Total Geral": encontrar(r"Total Geral:\s*([0-9\.,]+ Kz)", texto)
    }
    return dados

registos = []
for nome_arquivo in sorted(os.listdir(PASTA_FATURAS)):
    caminho = os.path.join(PASTA_FATURAS, nome_arquivo)
    if not os.path.isfile(caminho):
        continue
    nome_lower = nome_arquivo.lower()
    if nome_lower.endswith(".pdf"):
        print(f"Lendo PDF: {nome_arquivo}")
        texto = extrair_texto_pdf(caminho)
    elif nome_lower.endswith(EXTENSOES_IMAGEM):
        print(f"Lendo imagem: {nome_arquivo}")
        texto = extrair_texto_imagem(caminho)
    else:
        continue
    dados = extrair_dados(texto)
    dados["Arquivo"] = nome_arquivo
    registos.append(dados)

df= pd.DataFrame(registos)
df.to_excel(ARQUIVO_EXCELL,index=False)
print("EXCELL GERADO COM SUCESSO")