from sentimiento import analizar_sentimiento_noticias
import matplotlib.pyplot as plt
import yfinance as yf
import pandas as pd
from typing import List, Dict
from acciones import ACCIONES_IPC_IBEX

class Accion:
    def toString(self):
        return f"Accion: {self.ticker}, Empresa: {self.nombre}, País: {self.pais}"

    def graficar(self, datosLimpios):
        if datosLimpios is None or datosLimpios.empty:
            print("No hay datos para graficar.")
            return
        fig, ax1 = plt.subplots(figsize=(12,6))
        # Graficar precio de cierre y bandas de Bollinger
        ax1.plot(datosLimpios.index, datosLimpios['Close'], label='Close', color='blue')
        ax1.plot(datosLimpios.index, datosLimpios['Bollinger_Upper'], label='Bollinger Upper', color='red', linestyle='--')
        ax1.plot(datosLimpios.index, datosLimpios['Bollinger_Lower'], label='Bollinger Lower', color='green', linestyle='--')
        ax1.set_ylabel('Precio')
        ax1.legend(loc='upper left')
        ax1.set_title(f'Precio y Bandas de Bollinger: {self.nombre}')

        # Graficar RSI en un eje secundario
        ax2 = ax1.twinx()
        ax2.plot(datosLimpios.index, datosLimpios['RSI'], label='RSI', color='purple', alpha=0.5)
        ax2.axhline(70, color='r', linestyle=':')
        ax2.axhline(30, color='g', linestyle=':')
        ax2.set_ylabel('RSI')
        ax2.legend(loc='upper right')

        plt.show()
    def tendencia(self, datosLimpios, ventana: int = 30):
        if datosLimpios is None or datosLimpios.empty:
            return 1,"Sin datos"
        if 'SMA20' not in datosLimpios.columns or 'RSI' not in datosLimpios.columns:
            return 2,"Datos insuficientes"
        # Calcular pendiente de la SMA20 en la ventana
        sma = datosLimpios['SMA20'].tail(ventana)
        rsi = datosLimpios['RSI'].tail(ventana)
        if sma.isnull().any() or rsi.isnull().any():
            return 2,"Datos insuficientes"
        pendiente = sma.iloc[-1] - sma.iloc[0]
        rsi_prom = rsi.mean()
        if pendiente > 0 and rsi_prom > 50:
            return 3,"Tendencia alcista"
        elif pendiente < 0 and rsi_prom < 30:
            return 4,"Tendencia bajista"
        else:
            return 5,"Tendencia lateral"
    def recomendar(self, datosLimpios):
        # Usar el último valor disponible limpio
        if datosLimpios is None or datosLimpios.empty:
            return 1,"Sin datos"
        columnas_necesarias = ['RSI', 'Close', 'Bollinger_Upper', 'Bollinger_Lower']
        for col in columnas_necesarias:
            if col not in datosLimpios.columns:
                return 2,"Datos insuficientes"
        ultimo = datosLimpios.iloc[-1]
        def to_float(val):
            if isinstance(val, pd.Series):
                return float(val.iloc[0])
            return float(val)
        rsi = to_float(ultimo['RSI'])
        close = to_float(ultimo['Close'])
        boll_upper = to_float(ultimo['Bollinger_Upper'])
        boll_lower = to_float(ultimo['Bollinger_Lower'])
        # Lógica simple de recomendación
        if rsi > 70 or close >= boll_upper:
            return 4,"Sobrecompra"
        elif rsi < 30 or close <= boll_lower:
            return 5,"Sobreventa"
        elif 30 <= rsi <= 40:
            return 6,"Compra"
        elif 60 <= rsi <= 70:
            return 7,"Venta"
        else:
            return 3,"Neutral"
    def __init__(self, ticker: str, nombre: str, pais: str):
        self.ticker = ticker
        self.nombre = nombre
        self.pais = pais
        self.datos = None  # DataFrame con precios históricos


    

    def descargar_datos(self, periodo: str = '1y', intervalo: str = '1d'):
        self.datos = yf.download(self.ticker, period=periodo, interval=intervalo)
        if self.datos is not None and not self.datos.empty:
            self.calcular_indicadores()

    def calcular_indicadores(self):
        # Media móvil simple de 20 y 50 días
        self.datos['SMA20'] = self.datos['Close'].rolling(window=20).mean()
        self.datos['SMA50'] = self.datos['Close'].rolling(window=50).mean()
        # RSI de 14 días (oscilador)
        delta = self.datos['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        self.datos['RSI'] = 100 - (100 / (1 + rs))
        # Bandas de Bollinger (20 días)
        sma = self.datos['Close'].rolling(window=20).mean()
        std = self.datos['Close'].rolling(window=20).std()
        self.datos['Bollinger_Upper'] = sma + (std * 2)
        self.datos['Bollinger_Lower'] = sma - (std * 2)

# Ejemplo de lista de acciones
ACCIONES = [Accion(ticker, nombre, pais) for ticker, nombre, pais in ACCIONES_IPC_IBEX]

# Descarga de datos de ejemplo
for accion in ACCIONES:
    print("\n\n\n")
    print("==============================")
    print(accion.toString())
    accion.descargar_datos(periodo='1y', intervalo='1d')
    print(f"Datos recientes de {accion.nombre} ({accion.pais}):")
    datos_limpios = accion.datos
    if datos_limpios is not None and not datos_limpios.empty:
        datos_limpios = datos_limpios.dropna()

        if (accion.recomendar(datos_limpios)[0] ==4 or accion.recomendar(datos_limpios)[0] ==6):
            print(f"\033[92mRecomendación: {accion.recomendar(datos_limpios)[1]}\033[0m\n")
        elif (accion.recomendar(datos_limpios)[0] ==5 or accion.recomendar(datos_limpios)[0] ==7):
            print(f"\033[91mRecomendación: {accion.recomendar(datos_limpios)[1]}\033[0m\n")
        else:
            print(f"Recomendación: {accion.recomendar(datos_limpios)[1]}\n")

        if (accion.tendencia(datos_limpios)[0] ==3):
            print(f"\033[92mTendencia: {accion.tendencia(datos_limpios)[1]}\033[0m")
        elif (accion.tendencia(datos_limpios)[0] ==4):
            print(f"\033[91mTendencia: {accion.tendencia(datos_limpios)[1]}\033[0m")
        else:
            print(f"Tendencia: {accion.tendencia(datos_limpios)[1]}")
        sentimiento = analizar_sentimiento_noticias(accion.ticker, accion.nombre)
        print(f"Sentimiento noticias: {sentimiento}")
        #accion.graficar(datos_limpios)
    else:
        print("No hay datos descargados para mostrar.")




        print(f"Recomendación: {accion.recomendar(datos_limpios)}\n")

