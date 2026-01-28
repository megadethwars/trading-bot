"""
Rutas API para Machine Learning
"""
from flask import Blueprint, jsonify, request
import threading
from ml_engine import TradingMLEngine
from config.settings import config

ml_bp = Blueprint('ml', __name__)

# Inicializar ML Engine
ml_engine = TradingMLEngine(config.DATABASE_PATH)

@ml_bp.route('/api/ml/predict/<symbol>')
def api_ml_predict(symbol):
    """API para predicciones de Machine Learning"""
    try:
        # Predicción de precios
        price_pred = ml_engine.predict_price(symbol.upper())
        
        # Predicción de señales
        signal_pred = ml_engine.predict_signal(symbol.upper())
        
        if price_pred is None and signal_pred is None:
            return jsonify({
                'status': 'error',
                'message': f'No hay modelo entrenado para {symbol}'
            }), 404
        
        response = {
            'status': 'success',
            'symbol': symbol.upper(),
            'predictions': {}
        }
        
        if price_pred is not None:
            response['predictions']['price'] = {
                'current': float(price_pred['current_price']),
                'predicted': float(price_pred['predicted_price']),
                'change': float(price_pred['predicted_change']),
                'change_pct': float(price_pred['predicted_change_pct']),
                'confidence': float(price_pred['confidence'])
            }
        
        if signal_pred is not None:
            response['predictions']['signal'] = {
                'signal': signal_pred['signal'],
                'confidence': float(signal_pred['confidence']),
                'recommendation': signal_pred['recommendation']
            }
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@ml_bp.route('/api/ml/train/<symbol>')
def api_ml_train(symbol):
    """API para entrenar modelos de Machine Learning"""
    try:
        def train_background():
            """Entrenar modelo en segundo plano"""
            try:
                print(f"🤖 Iniciando entrenamiento ML para {symbol}...")
                
                # Entrenar modelo de precios
                price_success = ml_engine.train_price_prediction_model(symbol.upper())
                
                # Entrenar modelo de señales
                signal_success = ml_engine.train_signal_prediction_model(symbol.upper())
                
                if price_success or signal_success:
                    print(f"✅ Entrenamiento completado para {symbol}")
                else:
                    print(f"❌ Error en entrenamiento para {symbol}")
                    
            except Exception as e:
                print(f"💥 Error en entrenamiento de fondo para {symbol}: {e}")
        
        # Iniciar entrenamiento en hilo separado
        thread = threading.Thread(target=train_background)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': f'Entrenamiento iniciado para {symbol}',
            'symbol': symbol.upper()
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@ml_bp.route('/api/ml/models')
def api_ml_models():
    """API para listar modelos disponibles"""
    try:
        models = ml_engine.get_available_models()
        
        return jsonify({
            'status': 'success',
            'models': models,
            'total': len(models)
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'models': [],
            'total': 0
        }), 500