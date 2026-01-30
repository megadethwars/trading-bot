from sentimiento import analizar_sentimiento_noticias
from database import TradingDatabase
from yahoo_finance_direct import YahooFinanceDirect
import matplotlib.pyplot as plt
import pandas as pd
import time
from typing import List, Dict, Optional
from acciones import ACCIONES_IPC_IBEX
from datetime import datetime

class AccionDirect:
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
            
    def __init__(self, ticker: str, nombre: str, pais: str, db: Optional[TradingDatabase] = None):
        self.ticker = ticker
        self.nombre = nombre
        self.pais = pais
        self.datos = None  # DataFrame con precios históricos
        self.db = db or TradingDatabase()
        self.yahoo_client = YahooFinanceDirect()
        
        # Registrar la acción en la base de datos
        self.db.register_stock(ticker, nombre, pais)

    def descargar_datos(self, periodo: str = '1y', intervalo: str = '1d', force_download: bool = False):
        """Descarga datos con cache inteligente usando SQLite y Yahoo Finance Direct"""
        
        # Verificar si necesitamos actualizar los datos
        if not force_download and not self.db.data_needs_update(self.ticker):
            print(f"📱 Usando datos en cache para {self.ticker}")
            self.datos = self.db.get_latest_data(self.ticker)
            return
        
        print(f"🌐 Descargando datos nuevos para {self.ticker} (Yahoo Direct API)...")
        
        try:
            # Usar la nueva API directa de Yahoo Finance
            datos_nuevos = self.yahoo_client.get_historical_data(self.ticker, periodo)
            
            # Throttling para evitar rate limiting
            time.sleep(0.5)
            
            if datos_nuevos is not None and not datos_nuevos.empty:
                self.datos = datos_nuevos
                self.calcular_indicadores()
                
                # Guardar en base de datos
                self.db.save_price_data(self.ticker, self.datos)
                self.db.save_technical_indicators(self.ticker, self.datos)
                
                print(f"💾 Datos guardados en base de datos para {self.ticker}")
            else:
                print(f"⚠️ No se pudieron descargar datos para {self.ticker}")
                # Intentar obtener datos de la base de datos como respaldo
                self.datos = self.db.get_latest_data(self.ticker)
                
        except Exception as e:
            print(f"❌ Error descargando datos para {self.ticker}: {e}")
            # Intentar obtener datos de la base de datos como respaldo
            self.datos = self.db.get_latest_data(self.ticker)

    def calcular_indicadores(self):
        """Calcular indicadores técnicos - idéntico al original"""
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

def main():
    """Función principal del trading bot con Yahoo Finance Direct"""
    # Inicializar base de datos
    db = TradingDatabase()
    print(f"📊 Base de datos inicializada: {db.db_path}")
    print(f"📈 Estadísticas de BD: {db.get_stats()}")
    print("🚀 Usando Yahoo Finance Direct API (Nueva implementación)")

    # Ejemplo de lista de acciones con base de datos compartida
    ACCIONES = [AccionDirect(ticker, nombre, pais, db) for ticker, nombre, pais in ACCIONES_IPC_IBEX]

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
            
            # Análisis de sentimientos
            sentimiento = analizar_sentimiento_noticias(accion.ticker, accion.nombre)
            
            # Guardar recomendación en base de datos
            rec_code, rec_text = accion.recomendar(datos_limpios)
            trend_code, trend_text = accion.tendencia(datos_limpios)
            
            # Obtener valores seguros para RSI y Close price
            try:
                rsi_val = float(datos_limpios.iloc[-1]['RSI'].iloc[0]) if 'RSI' in datos_limpios.columns and len(datos_limpios) > 0 else None
                close_val = float(datos_limpios.iloc[-1]['Close'].iloc[0]) if 'Close' in datos_limpios.columns and len(datos_limpios) > 0 else None
            except (IndexError, KeyError, AttributeError):
                try:
                    # Fallback para Series directas
                    rsi_val = float(datos_limpios.iloc[-1]['RSI']) if 'RSI' in datos_limpios.columns and len(datos_limpios) > 0 else None
                    close_val = float(datos_limpios.iloc[-1]['Close']) if 'Close' in datos_limpios.columns and len(datos_limpios) > 0 else None
                except:
                    rsi_val = None
                    close_val = None
            
            accion.db.save_recommendation(accion.ticker, {
                'rec_code': rec_code,
                'rec_text': rec_text, 
                'trend_code': trend_code,
                'trend_text': trend_text,
                'rsi': rsi_val,
                'close_price': close_val
            })
            
            # Guardar análisis de sentimientos  
            accion.db.save_sentiment(accion.ticker, sentimiento)
            
            print(f"Sentimiento noticias: {sentimiento}")
            #accion.graficar(datos_limpios)
        else:
            print("No hay datos descargados para mostrar.")

def test_migration():
    """Test de migración - comparar con processor.py original"""
    print("🧪 TEST DE MIGRACIÓN: processorDirect.py")
    print("=" * 50)
    
    db = TradingDatabase()
    
    # Test con algunas acciones específicas
    test_symbols = [
        ('WALMEX.MX', 'Walmart de México', 'Mexico'),
        ('SAN.MC', 'Banco Santander', 'España'),
        ('AAPL', 'Apple Inc', 'USA')
    ]
    
    for ticker, nombre, pais in test_symbols:
        print(f"\n🔍 Testing {ticker} ({nombre})...")
        
        try:
            accion = AccionDirect(ticker, nombre, pais, db)
            accion.descargar_datos(periodo='6mo')
            
            if accion.datos is not None and not accion.datos.empty:
                datos_clean = accion.datos.dropna()
                rec_code, rec_text = accion.recomendar(datos_clean)
                trend_code, trend_text = accion.tendencia(datos_clean)
                
                print(f"  ✅ Datos: {len(accion.datos)} registros")
                print(f"  📊 Recomendación: {rec_text}")
                print(f"  📈 Tendencia: {trend_text}")
                
                # Verificar que las columnas sean las mismas que en processor.py
                expected_columns = ['Open', 'High', 'Low', 'Close', 'Volume', 'SMA20', 'SMA50', 'RSI', 'Bollinger_Upper', 'Bollinger_Lower']
                missing_columns = [col for col in expected_columns if col not in accion.datos.columns]
                
                if missing_columns:
                    print(f"  ⚠️ Columnas faltantes: {missing_columns}")
                else:
                    print(f"  ✅ Todas las columnas presentes")
                    
            else:
                print(f"  ❌ Sin datos para {ticker}")
                
        except Exception as e:
            print(f"  💥 Error: {e}")
            
        time.sleep(1)  # Throttling
    
    print("\n🎯 Test de migración completado!")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--test':
        test_migration()
    else:
        main()