#!/usr/bin/env python3
"""
Script simple para debuggear la base de datos
"""

from database import TradingDatabase
import yfinance as yf
import pandas as pd

# Crear BD de prueba
db = TradingDatabase('debug_test.db')
print("BD creada")

# Descargar datos simples
ticker = "AAPL"
data = yf.download(ticker, period='5d')
print(f"Datos descargados: {data.shape}")
print(f"Columnas: {list(data.columns)}")
print(f"Tipos de datos: {data.dtypes}")
print(f"Primeras filas:")
print(data.head())

# Intentar guardar
try:
    db.save_price_data(ticker, data)
    print("✅ Datos guardados exitosamente")
    
    stats = db.get_stats()
    print(f"Stats: {stats}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()