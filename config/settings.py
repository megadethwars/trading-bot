"""
Configuración centralizada del Trading Bot
"""
import os

class Config:
    """Configuración base"""
    DATABASE_PATH = 'trading_data.db'
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'trading-bot-secret-key-2024'
    DEBUG = True
    HOST = '0.0.0.0'
    PORT = 5000
    
    # Configuración de ML
    ML_MODEL_RETRAIN_DAYS = 30
    
    # Configuración de refresh
    AUTO_REFRESH_INTERVAL_MS = 60000  # 1 minuto
    
    # Configuración de APIs externas
    YAHOO_FINANCE_TIMEOUT = 10
    NEWS_API_TIMEOUT = 15

class DevelopmentConfig(Config):
    """Configuración para desarrollo"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Configuración para producción"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """Configuración para testing"""
    DEBUG = True
    TESTING = True
    DATABASE_PATH = 'test_trading_data.db'

# Configuración por defecto
config = DevelopmentConfig()