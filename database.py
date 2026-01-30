import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import json

class TradingDatabase:
    def __init__(self, db_path: str = 'trading_data.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inicializa las tablas de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabla para datos de precios históricos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume INTEGER,
                adj_close REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, date)
            )
        ''')
        
        # Tabla para indicadores técnicos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS technical_indicators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                sma20 REAL,
                sma50 REAL,
                rsi REAL,
                bollinger_upper REAL,
                bollinger_lower REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(ticker, date)
            )
        ''')
        
        # Tabla para recomendaciones históricas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                recommendation_code INTEGER,
                recommendation_text TEXT,
                trend_code INTEGER,
                trend_text TEXT,
                rsi_value REAL,
                close_price REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla para análisis de sentimientos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sentiment_analysis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                date DATE NOT NULL,
                positive_count INTEGER DEFAULT 0,
                negative_count INTEGER DEFAULT 0,
                neutral_count INTEGER DEFAULT 0,
                news_headlines TEXT, -- JSON string
                sentiment_score REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla para metadatos de acciones
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS stocks_metadata (
                ticker TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                last_update TIMESTAMP,
                is_active BOOLEAN DEFAULT TRUE
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def save_price_data(self, ticker: str, df: pd.DataFrame):
        """Guarda datos de precios históricos"""
        if df is None or df.empty:
            return
            
        conn = sqlite3.connect(self.db_path)
        
        # Preparar datos
        df_copy = df.copy()
        
        # Si el DataFrame tiene MultiIndex columns (nuevo formato de yfinance)
        if isinstance(df_copy.columns, pd.MultiIndex):
            # Aplanar MultiIndex columns
            df_copy.columns = [col[0] for col in df_copy.columns]
        
        df_copy.reset_index(inplace=True)
        df_copy['ticker'] = ticker
        
        # Asegurar que la fecha sea datetime
        if 'Date' in df_copy.columns:
            df_copy['Date'] = pd.to_datetime(df_copy['Date']).dt.date
        
        # Renombrar columnas para coincidir con la BD
        column_mapping = {
            'Date': 'date',
            'Open': 'open',
            'High': 'high', 
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume',
            'Adj Close': 'adj_close'  # Fallback si existe
        }
        df_copy.rename(columns=column_mapping, inplace=True)
        
        # FIX: yfinance ya no devuelve 'Adj Close', usar 'close' como adj_close
        if 'adj_close' not in df_copy.columns and 'close' in df_copy.columns:
            df_copy['adj_close'] = df_copy['close']  # Close ya está ajustado automáticamente
        
        # Seleccionar solo las columnas que existen en el DataFrame
        available_columns = ['ticker', 'date']
        for col in ['open', 'high', 'low', 'close', 'volume', 'adj_close']:
            if col in df_copy.columns:
                available_columns.append(col)
        
        df_final = df_copy[available_columns]
        
        # Eliminar datos existentes para este ticker antes de insertar
        cursor = conn.cursor()
        dates_to_insert = df_final['date'].unique()
        date_placeholders = ','.join(['?' for _ in dates_to_insert])
        cursor.execute(f'''
            DELETE FROM price_data 
            WHERE ticker = ? AND date IN ({date_placeholders})
        ''', [ticker] + list(dates_to_insert))
        
        # Insertar los nuevos datos
        df_final.to_sql('price_data', conn, if_exists='append', index=False)
        
        conn.commit()
        conn.close()
    
    def save_technical_indicators(self, ticker: str, df: pd.DataFrame):
        """Guarda indicadores técnicos"""
        if df is None or df.empty:
            return
            
        conn = sqlite3.connect(self.db_path)
        
        # Preparar datos
        df_copy = df.copy()
        
        # Si el DataFrame tiene MultiIndex columns (nuevo formato de yfinance)
        if isinstance(df_copy.columns, pd.MultiIndex):
            # Aplanar MultiIndex columns
            df_copy.columns = [col[0] for col in df_copy.columns]
        
        df_copy.reset_index(inplace=True)
        df_copy['ticker'] = ticker
        
        # Asegurar que la fecha sea datetime
        if 'Date' in df_copy.columns:
            df_copy['Date'] = pd.to_datetime(df_copy['Date']).dt.date
        
        # Seleccionar solo las columnas de indicadores que existan
        base_columns = ['ticker', 'Date']
        indicator_columns = []
        
        # Mapeo de nombres de columnas
        indicator_mapping = {
            'SMA20': 'sma20',
            'SMA50': 'sma50', 
            'RSI': 'rsi',
            'Bollinger_Upper': 'bollinger_upper',
            'Bollinger_Lower': 'bollinger_lower'
        }
        
        for original_col, new_col in indicator_mapping.items():
            if original_col in df_copy.columns:
                indicator_columns.append(original_col)
        
        if indicator_columns:  # Solo proceder si hay indicadores
            columns_to_select = base_columns + indicator_columns
            df_indicators = df_copy[columns_to_select].copy()
            
            # Renombrar columnas
            rename_dict = {'Date': 'date'}
            rename_dict.update(indicator_mapping)
            df_indicators.rename(columns=rename_dict, inplace=True)
            
            # Eliminar indicadores existentes para este ticker antes de insertar
            cursor = conn.cursor()
            dates_to_insert = df_indicators['date'].unique()
            date_placeholders = ','.join(['?' for _ in dates_to_insert])
            cursor.execute(f'''
                DELETE FROM technical_indicators 
                WHERE ticker = ? AND date IN ({date_placeholders})
            ''', [ticker] + list(dates_to_insert))
            
            df_indicators.to_sql('technical_indicators', conn, if_exists='append', index=False)
            conn.commit()
        
        conn.close()
    
    def get_latest_data(self, ticker: str, days: int = 30) -> Optional[pd.DataFrame]:
        """Obtiene los datos más recientes de un ticker"""
        conn = sqlite3.connect(self.db_path)
        
        query = '''
            SELECT p.*, t.sma20, t.sma50, t.rsi, t.bollinger_upper, t.bollinger_lower
            FROM price_data p
            LEFT JOIN technical_indicators t ON p.ticker = t.ticker AND p.date = t.date
            WHERE p.ticker = ? 
            ORDER BY p.date DESC
            LIMIT ?
        '''
        
        df = pd.read_sql_query(query, conn, params=(ticker, days))
        conn.close()
        
        if df.empty:
            return None
            
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)
        
        # Renombrar columnas para compatibilidad con processorDirect.py
        column_mapping = {
            'open': 'Open',
            'high': 'High', 
            'low': 'Low',
            'close': 'Close',
            'volume': 'Volume',
            'adj_close': 'Adj Close',
            'sma20': 'SMA20',
            'sma50': 'SMA50', 
            'rsi': 'RSI',
            'bollinger_upper': 'Bollinger_Upper',
            'bollinger_lower': 'Bollinger_Lower'
        }
        
        df = df.rename(columns=column_mapping)
        
        return df
    
    def data_needs_update(self, ticker: str, max_age_hours: int = 24) -> bool:
        """Verifica si los datos necesitan actualización"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT MAX(date) as last_date
            FROM price_data 
            WHERE ticker = ?
        ''', (ticker,))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result[0]:
            return True  # No hay datos
        
        last_date = datetime.strptime(result[0], '%Y-%m-%d').date()
        today = datetime.now().date()
        
        # Si es fin de semana, considerar el viernes como último día hábil
        days_diff = (today - last_date).days
        
        return days_diff >= 1  # Actualizar si los datos tienen más de 1 día
    
    def save_recommendation(self, ticker: str, recommendation_data: Dict):
        """Guarda una recomendación en la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO recommendations 
            (ticker, date, recommendation_code, recommendation_text, 
             trend_code, trend_text, rsi_value, close_price)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            ticker,
            datetime.now().date(),
            recommendation_data.get('rec_code'),
            recommendation_data.get('rec_text'),
            recommendation_data.get('trend_code'),
            recommendation_data.get('trend_text'),
            recommendation_data.get('rsi'),
            recommendation_data.get('close_price')
        ))
        
        conn.commit()
        conn.close()
    
    def save_sentiment(self, ticker: str, sentiment_data: Dict):
        """Guarda análisis de sentimientos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO sentiment_analysis
            (ticker, date, positive_count, negative_count, neutral_count, 
             news_headlines, sentiment_score)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            ticker,
            datetime.now().date(),
            sentiment_data.get('positivo', 0),
            sentiment_data.get('negativo', 0),
            sentiment_data.get('neutral', 0),
            json.dumps(sentiment_data.get('noticias', [])),
            sentiment_data.get('sentiment_score', 0.0)
        ))
        
        conn.commit()
        conn.close()
    
    def register_stock(self, ticker: str, name: str, country: str):
        """Registra metadatos de una acción"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO stocks_metadata
            (ticker, name, country, last_update)
            VALUES (?, ?, ?, ?)
        ''', (ticker, name, country, datetime.now()))
        
        conn.commit()
        conn.close()
    
    def get_stats(self) -> Dict:
        """Obtiene estadísticas de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Contar registros por tabla
        tables = ['price_data', 'technical_indicators', 'recommendations', 
                 'sentiment_analysis', 'stocks_metadata']
        
        for table in tables:
            cursor.execute(f'SELECT COUNT(*) FROM {table}')
            stats[table] = cursor.fetchone()[0]
        
        # Fecha del último dato
        cursor.execute('SELECT MAX(date) FROM price_data')
        stats['latest_price_date'] = cursor.fetchone()[0]
        
        conn.close()
        return stats