from ml_engine import TradingMLEngine
from database import TradingDatabase
import pandas as pd

# Debug del proceso de ML
print("🔍 DEBUGGING PROCESO DE ML")
print("=" * 50)

ml = TradingMLEngine()
db = TradingDatabase()

# Probar con ACS.MC
symbol = 'ACS.MC'
print(f"📊 Analizando datos para {symbol}")

# 1. Obtener datos brutos
raw_data = db.get_latest_data(symbol, days=90)
print(f"Datos brutos obtenidos: {len(raw_data) if raw_data is not None else 0} registros")

if raw_data is not None and len(raw_data) > 0:
    print(f"Fecha más antigua: {raw_data.index.min()}")
    print(f"Fecha más reciente: {raw_data.index.max()}")
    print(f"Columnas: {list(raw_data.columns)}")
    print(f"Primeros 3 registros:")
    print(raw_data.head(3))
    
    # 2. Probar feature engineering
    print("\n🛠️ Probando feature engineering...")
    try:
        features = ml.engineer_features(raw_data)
        print(f"Features creadas: {features.shape}")
        print(f"Columnas de features: {list(features.columns)}")
        
        # Verificar valores nulos
        null_counts = features.isnull().sum()
        print(f"Valores nulos por columna:")
        for col, count in null_counts.items():
            if count > 0:
                print(f"  {col}: {count}")
        
        # Después de dropna
        features_clean = features.dropna()
        print(f"Registros después de limpiar nulos: {len(features_clean)}")
        
        if len(features_clean) >= 50:  # Mínimo para entrenamiento
            print("✅ Suficientes datos para entrenamiento")
        else:
            print("❌ Insuficientes datos después de feature engineering")
            
    except Exception as e:
        print(f"❌ Error en feature engineering: {e}")
        import traceback
        traceback.print_exc()
        
else:
    print("❌ No hay datos brutos para el símbolo")