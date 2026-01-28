"""
Trading Bot V1 - Motor de Machine Learning
Sistema de IA para predicción de precios y señales de trading
"""

import numpy as np
import pandas as pd
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import joblib
import os
import warnings
warnings.filterwarnings('ignore')

# Importar modelos de scikit-learn
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, accuracy_score, classification_report
from sklearn.feature_selection import SelectKBest, f_regression

class TradingMLEngine:
    """Motor de Machine Learning para Trading Bot"""
    
    def __init__(self, db_path: str = 'trading_data.db'):
        self.db_path = db_path
        self.models_dir = 'ml_models'
        self.scalers = {}
        self.models = {}
        self.label_encoders = {}
        
        # Crear directorio para modelos si no existe
        if not os.path.exists(self.models_dir):
            os.makedirs(self.models_dir)
    
    def get_data_from_db(self, ticker: str, days: int = 252) -> Optional[pd.DataFrame]:
        """Obtiene datos históricos de la base de datos para un ticker"""
        try:
            conn = sqlite3.connect(self.db_path)
            
            # Consulta para obtener datos combinados (sin duplicados)
            query = """
            SELECT DISTINCT
                pd.ticker,
                pd.date,
                pd.open,
                pd.high, 
                pd.low,
                pd.close,
                pd.volume,
                ti.sma20,
                ti.sma50,
                ti.rsi,
                ti.bollinger_upper,
                ti.bollinger_lower,
                COALESCE(sa.sentiment_score, 0) as sentiment_score,
                COALESCE(r.recommendation_code, 0) as recommendation_code
            FROM price_data pd
            LEFT JOIN technical_indicators ti ON pd.ticker = ti.ticker AND pd.date = ti.date
            LEFT JOIN sentiment_analysis sa ON pd.ticker = sa.ticker AND pd.date = sa.date
            LEFT JOIN recommendations r ON pd.ticker = r.ticker AND pd.date = r.date
            WHERE pd.ticker = ?
            ORDER BY pd.date DESC
            LIMIT ?
            """
            
            df = pd.read_sql_query(query, conn, params=(ticker, days))
            conn.close()
            
            if len(df) == 0:
                return None
            
            # Convertir fecha y ordenar cronológicamente
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date').reset_index(drop=True)
            
            return df
            
        except Exception as e:
            print(f"Error obteniendo datos para {ticker}: {e}")
            return None
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crea características (features) avanzadas para el modelo"""
        if df is None or len(df) < 20:
            return None
        
        df = df.copy()
        
        # 1. Características de precio
        df['price_change'] = df['close'].pct_change()
        df['price_change_5d'] = df['close'].pct_change(5)
        df['price_change_10d'] = df['close'].pct_change(10)
        
        # 2. Volatilidad
        df['volatility_5d'] = df['price_change'].rolling(5).std()
        df['volatility_10d'] = df['price_change'].rolling(10).std()
        
        # 3. Promedios móviles adicionales
        df['sma5'] = df['close'].rolling(5).mean()
        df['sma10'] = df['close'].rolling(10).mean()
        df['ema12'] = df['close'].ewm(span=12).mean()
        df['ema26'] = df['close'].ewm(span=26).mean()
        
        # 4. MACD
        df['macd'] = df['ema12'] - df['ema26']
        df['macd_signal'] = df['macd'].ewm(span=9).mean()
        df['macd_histogram'] = df['macd'] - df['macd_signal']
        
        # 5. Bandas de Bollinger adicionales
        if 'bollinger_upper' in df.columns and df['bollinger_upper'].notna().any():
            df['bb_width'] = df['bollinger_upper'] - df['bollinger_lower']
            df['bb_position'] = (df['close'] - df['bollinger_lower']) / df['bb_width']
        else:
            df['bb_width'] = 0
            df['bb_position'] = 0.5  # posición neutral
        
        # 6. RSI adicionales
        df['rsi_oversold'] = (df['rsi'] < 30).astype(int)
        df['rsi_overbought'] = (df['rsi'] > 70).astype(int)
        
        # 7. Volumen
        df['volume_sma'] = df['volume'].rolling(10).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma']
        
        # 8. Relaciones de precio
        df['high_low_ratio'] = df['high'] / df['low']
        df['close_open_ratio'] = df['close'] / df['open']
        
        # 9. Momentum
        df['momentum_5d'] = df['close'] / df['close'].shift(5)
        df['momentum_10d'] = df['close'] / df['close'].shift(10)
        
        # 10. Características de velas
        df['body_size'] = abs(df['close'] - df['open']) / df['open']
        df['upper_shadow'] = (df['high'] - df[['close', 'open']].max(axis=1)) / df['open']
        df['lower_shadow'] = (df[['close', 'open']].min(axis=1) - df['low']) / df['open']
        
        # 11. Tendencias
        df['trend_5d'] = np.where(df['close'] > df['close'].shift(5), 1, -1)
        df['trend_10d'] = np.where(df['close'] > df['close'].shift(10), 1, -1)
        
        # 12. Relaciones con medias móviles
        if 'sma20' in df.columns and df['sma20'].notna().any():
            df['price_vs_sma20'] = df['close'] / df['sma20'].fillna(df['close'])
        else:
            df['price_vs_sma20'] = 1.0  # neutral
        if 'sma50' in df.columns and df['sma50'].notna().any():
            df['price_vs_sma50'] = df['close'] / df['sma50'].fillna(df['close'])
            df['sma20_vs_sma50'] = df['sma20'].fillna(df['close']) / df['sma50'].fillna(df['close'])
        else:
            df['price_vs_sma50'] = 1.0  # neutral
            df['sma20_vs_sma50'] = 1.0  # neutral
        
        # 13. Sentimiento (si disponible)
        if 'sentiment_score' in df.columns:
            df['sentiment_ma'] = df['sentiment_score'].rolling(3).mean()
            df['sentiment_positive'] = (df['sentiment_score'] > 0.1).astype(int)
            df['sentiment_negative'] = (df['sentiment_score'] < -0.1).astype(int)
        
        return df
    
    def prepare_regression_data(self, df: pd.DataFrame, target_days: int = 1) -> Tuple[np.ndarray, np.ndarray]:
        """Prepara datos para predicción de precios (regresión)"""
        if df is None:
            return None, None
        
        # Target: precio futuro (N días adelante)
        df['target'] = df['close'].shift(-target_days)
        
        # Seleccionar características numéricas
        feature_columns = [
            'price_change', 'price_change_5d', 'price_change_10d',
            'volatility_5d', 'volatility_10d',
            'rsi', 'macd', 'macd_histogram',
            'bb_position', 'volume_ratio',
            'high_low_ratio', 'close_open_ratio',
            'momentum_5d', 'momentum_10d',
            'body_size', 'upper_shadow', 'lower_shadow',
            'trend_5d', 'trend_10d'
        ]
        
        # Agregar características adicionales si existen
        if 'price_vs_sma20' in df.columns:
            feature_columns.append('price_vs_sma20')
        if 'price_vs_sma50' in df.columns:
            feature_columns.append('price_vs_sma50')
        if 'sma20_vs_sma50' in df.columns:
            feature_columns.append('sma20_vs_sma50')
        if 'sentiment_ma' in df.columns:
            feature_columns.extend(['sentiment_ma', 'sentiment_positive', 'sentiment_negative'])
        
        # Filtrar solo columnas que existan
        available_features = [col for col in feature_columns if col in df.columns]
        
        # Llenar valores NaN usando forward fill y backward fill
        df_clean = df[available_features + ['target']].fillna(method='ffill').fillna(method='bfill')
        X = df_clean[available_features].values
        y = df_clean['target'].values
        
        # Solo eliminar filas donde target es NaN (último período)
        mask = ~np.isnan(y)
        X = X[mask]
        y = y[mask]
        
        return X, y
    
    def prepare_classification_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Prepara datos para clasificación de señales (BUY/SELL/HOLD)"""
        if df is None:
            return None, None
        
        # Crear señales basadas en retorno futuro
        df['future_return'] = df['close'].pct_change().shift(-1)
        
        # Clasificar señales
        conditions = [
            df['future_return'] > 0.02,  # BUY: retorno > 2%
            df['future_return'] < -0.02, # SELL: retorno < -2%
        ]
        choices = [1, -1]  # 1=BUY, -1=SELL, 0=HOLD
        df['signal'] = np.select(conditions, choices, default=0)
        
        # Usar las mismas características que en regresión
        feature_columns = [
            'price_change', 'price_change_5d', 'price_change_10d',
            'volatility_5d', 'volatility_10d',
            'rsi', 'macd', 'macd_histogram',
            'bb_position', 'volume_ratio',
            'high_low_ratio', 'close_open_ratio',
            'momentum_5d', 'momentum_10d',
            'body_size', 'upper_shadow', 'lower_shadow',
            'trend_5d', 'trend_10d'
        ]
        
        # Agregar características adicionales si existen
        if 'price_vs_sma20' in df.columns:
            feature_columns.append('price_vs_sma20')
        if 'price_vs_sma50' in df.columns:
            feature_columns.append('price_vs_sma50')
        if 'sma20_vs_sma50' in df.columns:
            feature_columns.append('sma20_vs_sma50')
        if 'sentiment_ma' in df.columns:
            feature_columns.extend(['sentiment_ma', 'sentiment_positive', 'sentiment_negative'])
        
        # Filtrar solo columnas que existan
        available_features = [col for col in feature_columns if col in df.columns]
        
        # Llenar valores NaN usando forward fill y backward fill
        df_clean = df[available_features + ['signal']].fillna(method='ffill').fillna(method='bfill')
        X = df_clean[available_features].values
        y = df_clean['signal'].values
        
        # Solo eliminar filas donde y es NaN
        mask = ~np.isnan(y)
        X = X[mask]
        y = y[mask]
        
        return X, y
    
    def train_price_prediction_model(self, ticker: str) -> Dict:
        """Entrena modelo de predicción de precios"""
        print(f"🤖 Entrenando modelo de predicción de precios para {ticker}...")
        
        # Obtener datos
        df = self.get_data_from_db(ticker, days=500)
        if df is None:
            return {'success': False, 'error': 'No hay datos suficientes'}
        
        # Ingeniería de características
        df = self.engineer_features(df)
        if df is None:
            return {'success': False, 'error': 'Error en feature engineering'}
        
        # Preparar datos
        X, y = self.prepare_regression_data(df, target_days=1)
        if X is None or len(X) < 50:
            return {'success': False, 'error': 'Datos insuficientes para entrenamiento'}
        
        # Dividir en train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, shuffle=True
        )
        
        # Escalar características
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Entrenar modelo Random Forest
        rf_model = RandomForestRegressor(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1
        )
        rf_model.fit(X_train_scaled, y_train)
        
        # Evaluar modelo
        train_pred = rf_model.predict(X_train_scaled)
        test_pred = rf_model.predict(X_test_scaled)
        
        train_mse = mean_squared_error(y_train, train_pred)
        test_mse = mean_squared_error(y_test, test_pred)
        
        # Guardar modelo y scaler
        model_path = os.path.join(self.models_dir, f'{ticker}_price_model.joblib')
        scaler_path = os.path.join(self.models_dir, f'{ticker}_price_scaler.joblib')
        
        joblib.dump(rf_model, model_path)
        joblib.dump(scaler, scaler_path)
        
        # Almacenar en memoria
        self.models[f'{ticker}_price'] = rf_model
        self.scalers[f'{ticker}_price'] = scaler
        
        return {
            'success': True,
            'train_mse': train_mse,
            'test_mse': test_mse,
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'features': X.shape[1]
        }
    
    def train_signal_classification_model(self, ticker: str) -> Dict:
        """Entrena modelo de clasificación de señales"""
        print(f"🎯 Entrenando modelo de clasificación de señales para {ticker}...")
        
        # Obtener datos
        df = self.get_data_from_db(ticker, days=500)
        if df is None:
            return {'success': False, 'error': 'No hay datos suficientes'}
        
        # Ingeniería de características
        df = self.engineer_features(df)
        if df is None:
            return {'success': False, 'error': 'Error en feature engineering'}
        
        # Preparar datos
        X, y = self.prepare_classification_data(df)
        if X is None or len(X) < 50:
            return {'success': False, 'error': 'Datos insuficientes para entrenamiento'}
        
        # Verificar distribución de clases
        unique, counts = np.unique(y, return_counts=True)
        if len(unique) < 2:
            return {'success': False, 'error': 'No hay suficiente variabilidad en las señales'}
        
        # Dividir en train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, shuffle=True, stratify=y
        )
        
        # Escalar características
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Entrenar modelo Random Forest
        rf_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'
        )
        rf_model.fit(X_train_scaled, y_train)
        
        # Evaluar modelo
        train_accuracy = rf_model.score(X_train_scaled, y_train)
        test_accuracy = rf_model.score(X_test_scaled, y_test)
        
        # Guardar modelo y scaler
        model_path = os.path.join(self.models_dir, f'{ticker}_signal_model.joblib')
        scaler_path = os.path.join(self.models_dir, f'{ticker}_signal_scaler.joblib')
        
        joblib.dump(rf_model, model_path)
        joblib.dump(scaler, scaler_path)
        
        # Almacenar en memoria
        self.models[f'{ticker}_signal'] = rf_model
        self.scalers[f'{ticker}_signal'] = scaler
        
        return {
            'success': True,
            'train_accuracy': train_accuracy,
            'test_accuracy': test_accuracy,
            'train_samples': len(X_train),
            'test_samples': len(X_test),
            'features': X.shape[1],
            'class_distribution': dict(zip(unique, counts))
        }
    
    def predict_price(self, ticker: str, days_ahead: int = 1) -> Optional[Dict]:
        """Predice el precio futuro usando el modelo entrenado"""
        try:
            # Cargar modelo y scaler si no están en memoria
            if f'{ticker}_price' not in self.models:
                model_path = os.path.join(self.models_dir, f'{ticker}_price_model.joblib')
                scaler_path = os.path.join(self.models_dir, f'{ticker}_price_scaler.joblib')
                
                if not os.path.exists(model_path):
                    return None
                
                self.models[f'{ticker}_price'] = joblib.load(model_path)
                self.scalers[f'{ticker}_price'] = joblib.load(scaler_path)
            
            # Obtener datos recientes
            df = self.get_data_from_db(ticker, days=100)
            if df is None:
                return None
            
            # Ingeniería de características
            df = self.engineer_features(df)
            if df is None:
                return None
            
            # Preparar características más recientes
            X, _ = self.prepare_regression_data(df, target_days=1)
            if X is None or len(X) == 0:
                return None
            
            # Usar las características más recientes
            latest_features = X[-1:] 
            
            # Escalar
            scaler = self.scalers[f'{ticker}_price']
            latest_features_scaled = scaler.transform(latest_features)
            
            # Predecir
            model = self.models[f'{ticker}_price']
            predicted_price = model.predict(latest_features_scaled)[0]
            
            # Obtener precio actual
            current_price = df['close'].iloc[-1]
            
            # Calcular cambio esperado
            price_change = (predicted_price - current_price) / current_price * 100
            
            return {
                'ticker': ticker,
                'current_price': current_price,
                'predicted_price': predicted_price,
                'price_change_pct': price_change,
                'confidence': 'Media',  # Podrías calcular esto basado en el modelo
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error prediciendo precio para {ticker}: {e}")
            return None
    
    def predict_signal(self, ticker: str) -> Optional[Dict]:
        """Predice la señal de trading usando el modelo entrenado"""
        try:
            # Cargar modelo y scaler si no están en memoria
            if f'{ticker}_signal' not in self.models:
                model_path = os.path.join(self.models_dir, f'{ticker}_signal_model.joblib')
                scaler_path = os.path.join(self.models_dir, f'{ticker}_signal_scaler.joblib')
                
                if not os.path.exists(model_path):
                    return None
                
                self.models[f'{ticker}_signal'] = joblib.load(model_path)
                self.scalers[f'{ticker}_signal'] = joblib.load(scaler_path)
            
            # Obtener datos recientes
            df = self.get_data_from_db(ticker, days=100)
            if df is None:
                return None
            
            # Ingeniería de características
            df = self.engineer_features(df)
            if df is None:
                return None
            
            # Preparar características más recientes
            X, _ = self.prepare_classification_data(df)
            if X is None or len(X) == 0:
                return None
            
            # Usar las características más recientes
            latest_features = X[-1:]
            
            # Escalar
            scaler = self.scalers[f'{ticker}_signal']
            latest_features_scaled = scaler.transform(latest_features)
            
            # Predecir
            model = self.models[f'{ticker}_signal']
            predicted_signal = model.predict(latest_features_scaled)[0]
            probabilities = model.predict_proba(latest_features_scaled)[0]
            
            # Mapear señales
            signal_map = {-1: 'SELL', 0: 'HOLD', 1: 'BUY'}
            signal_name = signal_map.get(predicted_signal, 'HOLD')
            
            # Obtener confianza
            max_prob = np.max(probabilities)
            confidence = 'Alta' if max_prob > 0.6 else 'Media' if max_prob > 0.4 else 'Baja'
            
            return {
                'ticker': ticker,
                'signal': signal_name,
                'signal_code': predicted_signal,
                'confidence': confidence,
                'probability': max_prob,
                'probabilities': {
                    'SELL': probabilities[0] if len(probabilities) > 0 else 0,
                    'HOLD': probabilities[1] if len(probabilities) > 1 else 0,
                    'BUY': probabilities[2] if len(probabilities) > 2 else 0
                },
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            print(f"Error prediciendo señal para {ticker}: {e}")
            return None

def main():
    """Función de ejemplo/testing"""
    ml_engine = TradingMLEngine()
    
    # Ejemplo de entrenamiento
    test_tickers = ['BIMBOA.MX', 'SAN.MC', 'BBVA.MC']
    
    for ticker in test_tickers:
        print(f"\n{'='*50}")
        print(f"🤖 ENTRENANDO MODELOS PARA {ticker}")
        print(f"{'='*50}")
        
        # Entrenar modelo de precio
        price_result = ml_engine.train_price_prediction_model(ticker)
        print(f"📈 Predicción de precios: {price_result}")
        
        # Entrenar modelo de señales
        signal_result = ml_engine.train_signal_classification_model(ticker)
        print(f"🎯 Clasificación de señales: {signal_result}")
        
        if price_result.get('success') and signal_result.get('success'):
            # Hacer predicciones
            price_pred = ml_engine.predict_price(ticker)
            signal_pred = ml_engine.predict_signal(ticker)
            
            print(f"\n🔮 PREDICCIONES PARA {ticker}:")
            print(f"💰 Precio: {price_pred}")
            print(f"📊 Señal: {signal_pred}")

if __name__ == "__main__":
    main()