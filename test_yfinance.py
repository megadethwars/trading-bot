import yfinance as yf
import pandas as pd

# Probar qué columnas devuelve yfinance para un ticker
print("🔍 PROBANDO DATOS DE YFINANCE")
print("=" * 50)

ticker = 'ACS.MC'
print(f"📊 Descargando datos de {ticker}...")

# Descargar datos
df = yf.download(ticker, period='5d', interval='1d')

print(f"📈 Datos obtenidos: {len(df)} registros")
print(f"📋 Columnas originales: {list(df.columns)}")
print(f"🏷️ Tipo de columnas: {type(df.columns)}")

if isinstance(df.columns, pd.MultiIndex):
    print("🔄 MultiIndex detectado")
    print(f"   Niveles: {df.columns.names}")
    print(f"   Primer nivel: {[col[0] for col in df.columns]}")
    print(f"   Segundo nivel: {[col[1] for col in df.columns]}")
    
    # Aplanar MultiIndex
    df.columns = [col[0] for col in df.columns]
    print(f"   Columnas aplanadas: {list(df.columns)}")
else:
    print("✅ Columnas simples")

print(f"\n📋 COLUMNAS FINALES:")
for col in df.columns:
    print(f"   - {col}")

# Ver algunos datos
print(f"\n📊 DATOS DE EJEMPLO:")
df.reset_index(inplace=True)
print(f"   Columnas después de reset_index: {list(df.columns)}")
print("   Primeros 2 registros:")
for idx, row in df.head(2).iterrows():
    print(f"      Fila {idx}: {dict(row)}")

# Verificar si existe Adj Close
if 'Adj Close' in df.columns:
    print(f"\n✅ 'Adj Close' encontrado!")
    print(f"   Valores Adj Close: {df['Adj Close'].head().tolist()}")
    print(f"   Valores Close: {df['Close'].head().tolist()}")
    print(f"   ¿Son diferentes?: {not df['Close'].equals(df['Adj Close'])}")
else:
    print(f"\n❌ 'Adj Close' NO encontrado")
    if 'Close' in df.columns:
        print(f"   Pero 'Close' sí existe: {df['Close'].head().tolist()}")

# Probar con otro ticker mexicano
print(f"\n" + "="*50)
ticker2 = 'WALMEX.MX'
print(f"📊 Probando con ticker mexicano: {ticker2}")

df2 = yf.download(ticker2, period='5d', interval='1d')
print(f"📋 Columnas para {ticker2}: {list(df2.columns)}")

if isinstance(df2.columns, pd.MultiIndex):
    df2.columns = [col[0] for col in df2.columns]

df2.reset_index(inplace=True)

if 'Adj Close' in df2.columns:
    print(f"✅ 'Adj Close' encontrado en {ticker2}")
    print(f"   Primer valor Close: {df2['Close'].iloc[0]}")
    print(f"   Primer valor Adj Close: {df2['Adj Close'].iloc[0]}")
else:
    print(f"❌ 'Adj Close' NO encontrado en {ticker2}")

print(f"\n💡 CONCLUSIÓN:")
print("   Si yfinance NO devuelve 'Adj Close', debemos usar 'Close' como fallback")