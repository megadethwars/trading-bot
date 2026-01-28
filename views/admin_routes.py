"""
Rutas API de utilidad y administración
"""
from flask import Blueprint, jsonify, request
import threading
import datetime
from config.settings import config

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/api/refresh')
def api_refresh():
    """API endpoint para refrescar datos (análisis completo)"""
    try:
        from processor import main as run_analysis
        
        # Ejecutar análisis completo en un hilo separado para no bloquear
        def run_background_analysis():
            try:
                run_analysis()
            except Exception as e:
                print(f"Error en análisis de fondo: {e}")
        
        thread = threading.Thread(target=run_background_analysis)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': 'Análisis iniciado en segundo plano',
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@admin_bp.route('/api/health')
def api_health():
    """Health check endpoint"""
    try:
        from database import TradingDatabase
        
        # Verificar conexión a BD
        db = TradingDatabase(config.DATABASE_PATH)
        stats = db.get_stats()
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.datetime.now().isoformat(),
            'database': 'connected',
            'stats': stats
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'timestamp': datetime.datetime.now().isoformat(),
            'error': str(e)
        }), 500

@admin_bp.route('/api/config')
def api_config():
    """API para obtener configuración del sistema"""
    try:
        return jsonify({
            'status': 'success',
            'config': {
                'auto_refresh_interval': config.AUTO_REFRESH_INTERVAL_MS,
                'database_path': config.DATABASE_PATH,
                'debug': config.DEBUG,
                'ml_retrain_days': config.ML_MODEL_RETRAIN_DAYS
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500