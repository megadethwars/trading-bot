import sqlite3
import pandas as pd
from datetime import datetime, timedelta

# Verificar datos en la base de datos
conn = sqlite3.connect('trading_data.db')

print("📊 VERIFICACIÓN DE DATOS EN LA BASE DE DATOS")
print("=" * 50)

# Contar registros total
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM price_data')
total_records = cursor.fetchone()[0]
print(f"Total de registros en price_data: {total_records}")

# Registros por ticker
cursor.execute('''
    SELECT ticker, COUNT(*) as count, 
           MIN(date) as first_date, 
           MAX(date) as last_date
    FROM price_data 
    GROUP BY ticker 
    ORDER BY count DESC 
    LIMIT 10
''')

print("\n📈 TOP 10 TICKERS CON MÁS DATOS:")
print("-" * 50)
for row in cursor.fetchall():
    ticker, count, first_date, last_date = row
    print(f"{ticker:12} | {count:5} registros | {first_date} → {last_date}")

# Verificar fechas recientes
cursor.execute('''
    SELECT ticker, COUNT(*) as count
    FROM price_data 
    WHERE date >= date('now', '-30 days')
    GROUP BY ticker 
    HAVING count > 20
    ORDER BY count DESC
    LIMIT 5
''')

print("\n📅 TICKERS CON DATOS RECIENTES (últimos 30 días, >20 registros):")
print("-" * 50)
recent_tickers = []
for row in cursor.fetchall():
    ticker, count = row
    recent_tickers.append(ticker)
    print(f"{ticker:12} | {count:5} registros recientes")

# Mostrar ejemplo de datos para el primer ticker con datos recientes
if recent_tickers:
    ticker = recent_tickers[0]
    print(f"\n💡 EJEMPLO DE DATOS PARA {ticker}:")
    print("-" * 50)
    cursor.execute('''
        SELECT date, close, volume 
        FROM price_data 
        WHERE ticker = ? 
        ORDER BY date DESC 
        LIMIT 5
    ''', (ticker,))
    
    for row in cursor.fetchall():
        date, close, volume = row
        print(f"{date} | Precio: ${close:8.2f} | Volumen: {volume:,}")

conn.close()

# Sugerencia para obtener más datos
print("\n💡 RECOMENDACIONES:")
print("-" * 50)
print("1. Para entrenar modelos ML necesitamos mínimo 100 registros por ticker")
print("2. Los tickers con más datos son los mejores candidatos")
print("3. Ejecutar el bot regularmente para acumular más datos históricos")
print("4. Considerar obtener datos históricos adicionales via yfinance")

if recent_tickers:
    print(f"\n🎯 TICKER RECOMENDADO PARA PRUEBAS: {recent_tickers[0]}")