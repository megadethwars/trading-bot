"""
Dashboard Web Simple - Trading Bot V1
Aplicación Flask para mostrar indicadores técnicos y alertas en tiempo real
"""

from flask import Flask, render_template, jsonify, request
import sqlite3
import datetime
import json
from database import TradingDatabase
from processor import Accion
from acciones import ACCIONES_IPC_IBEX
from ml_engine import TradingMLEngine
import yfinance as yf

app = Flask(__name__)

# Configuración
DATABASE_PATH = 'trading_data.db'
ml_engine = TradingMLEngine(DATABASE_PATH)

def get_db_connection():
    """Obtiene conexión a la base de datos"""
    return sqlite3.connect(DATABASE_PATH)

def get_alertas_actuales():
    """Obtiene todas las alertas basadas en indicadores técnicos"""
    alertas = []
    db = TradingDatabase(DATABASE_PATH)
    
    # Extraer solo los símbolos de la lista de tuplas
    todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    for simbolo in todos_los_simbolos:
        try:
            # Obtener datos técnicos más recientes
            cursor.execute("""
                SELECT ti.rsi, pd.close, ti.sma20, ti.sma50, ti.bollinger_upper, ti.bollinger_lower, 
                       (ti.bollinger_upper + ti.bollinger_lower) / 2.0 as bb_medio
                FROM technical_indicators ti
                LEFT JOIN price_data pd ON ti.ticker = pd.ticker AND ti.date = pd.date
                WHERE ti.ticker = ? 
                ORDER BY ti.date DESC 
                LIMIT 1
            """, (simbolo,))
            
            resultado = cursor.fetchone()
            if not resultado:
                continue
                
            rsi, precio, sma20, sma50, bb_sup, bb_inf, bb_medio = resultado
            
            # Verificar que tenemos datos válidos
            if rsi is None or precio is None:
                continue
            
            # Obtener recomendación más reciente
            cursor.execute("""
                SELECT recommendation_text, trend_text 
                FROM recommendations 
                WHERE ticker = ? 
                ORDER BY date DESC 
                LIMIT 1
            """, (simbolo,))
            
            rec_resultado = cursor.fetchone()
            recomendacion = rec_resultado[0] if rec_resultado else "HOLD"
            razon = rec_resultado[1] if rec_resultado else "Sin análisis reciente"
            
            # Generar alertas basadas en condiciones técnicas
            alert_conditions = []
            priority = "info"
            
            # RSI Conditions
            if rsi >= 70:
                alert_conditions.append("RSI Sobrecomprado")
                priority = "warning"
            elif rsi <= 30:
                alert_conditions.append("RSI Sobrevendido")
                priority = "success" if recomendacion == "BUY" else "warning"
            
            # Bollinger Bands
            if precio >= bb_sup:
                alert_conditions.append("Precio en Banda Superior")
                priority = "warning"
            elif precio <= bb_inf:
                alert_conditions.append("Precio en Banda Inferior")
                priority = "success" if recomendacion == "BUY" else "warning"
            
            # SMA Crossover
            if sma20 > sma50 and precio > sma20:
                alert_conditions.append("Tendencia Alcista Confirmada")
                priority = "success"
            elif sma20 < sma50 and precio < sma20:
                alert_conditions.append("Tendencia Bajista")
                priority = "danger"
            
            # Strong Buy/Sell signals
            if recomendacion == "BUY" and rsi <= 35:
                alert_conditions.append("🚀 SEÑAL FUERTE DE COMPRA")
                priority = "success"
            elif recomendacion == "SELL" and rsi >= 65:
                alert_conditions.append("⚠️ SEÑAL FUERTE DE VENTA")
                priority = "danger"
            
            if alert_conditions:
                alertas.append({
                    'symbol': simbolo,
                    'price': round(precio, 2),
                    'rsi': round(rsi, 2),
                    'sma20': round(sma20, 2),
                    'sma50': round(sma50, 2),
                    'recommendation': recomendacion,
                    'reason': razon,
                    'conditions': alert_conditions,
                    'priority': priority,
                    'timestamp': datetime.datetime.now().strftime("%H:%M:%S")
                })
                
        except Exception as e:
            print(f"Error procesando {simbolo}: {str(e)}")
            continue
    
    conn.close()
    
    # Ordenar por prioridad (danger > warning > success > info)
    priority_order = {'danger': 0, 'warning': 1, 'success': 2, 'info': 3}
    alertas.sort(key=lambda x: priority_order.get(x['priority'], 4))
    
    return alertas

def get_resumen_portafolio():
    """Obtiene resumen del portafolio desde la base de datos"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Estadísticas básicas
    cursor.execute("SELECT COUNT(DISTINCT ticker) FROM price_data")
    total_symbols = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM price_data")
    total_records = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM recommendations WHERE date >= date('now', '-7 days')")
    recent_recommendations = cursor.fetchone()[0]
    
    # Distribución de recomendaciones
    cursor.execute("""
        SELECT recommendation_text, COUNT(*) 
        FROM recommendations 
        WHERE date >= date('now', '-7 days')
        GROUP BY recommendation_text
    """)
    rec_distribution = dict(cursor.fetchall())
    
    conn.close()
    
    return {
        'total_symbols': total_symbols,
        'total_records': total_records,
        'recent_recommendations': recent_recommendations,
        'distribution': rec_distribution
    }

@app.route('/')
def dashboard():
    """Página principal del dashboard"""
    return render_template('dashboard.html')

@app.route('/api/alertas')
def api_alertas():
    """API endpoint para obtener alertas actuales"""
    try:
        alertas = get_alertas_actuales()
        return jsonify({
            'status': 'success',
            'alertas': alertas,
            'total': len(alertas),
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/resumen')
def api_resumen():
    """API endpoint para obtener resumen del portafolio"""
    try:
        resumen = get_resumen_portafolio()
        return jsonify({
            'status': 'success',
            'resumen': resumen,
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/analisis/<symbol>')
def api_analisis_individual(symbol):
    """API endpoint para análisis individual de una acción"""
    try:
        # Verificar si el símbolo existe en nuestras listas
        todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
        if symbol not in todos_los_simbolos:
            return jsonify({
                'status': 'error',
                'message': f'Símbolo {symbol} no encontrado'
            }), 404
        
        # Ejecutar análisis individual
        accion = Accion(symbol)
        resultado = accion.analizar()
        
        return jsonify({
            'status': 'success',
            'symbol': symbol,
            'analysis': resultado,
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/ml/predict/<symbol>')
def api_ml_predict(symbol):
    """API endpoint para predicción ML de precios y señales"""
    try:
        # Verificar si el símbolo existe en nuestras listas
        todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
        if symbol not in todos_los_simbolos:
            return jsonify({
                'status': 'error',
                'message': f'Símbolo {symbol} no encontrado'
            }), 404
        
        # Obtener predicciones ML
        price_prediction = ml_engine.predict_price(symbol)
        signal_prediction = ml_engine.predict_signal(symbol)
        
        return jsonify({
            'status': 'success',
            'symbol': symbol,
            'predictions': {
                'price': price_prediction,
                'signal': signal_prediction
            },
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/ml/train/<symbol>')
def api_ml_train(symbol):
    """API endpoint para entrenar modelos ML de un símbolo específico"""
    try:
        # Verificar si el símbolo existe en nuestras listas
        todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
        if symbol not in todos_los_simbolos:
            return jsonify({
                'status': 'error',
                'message': f'Símbolo {symbol} no encontrado'
            }), 404
        
        # Entrenar modelos en un hilo separado para no bloquear
        import threading
        
        def train_models():
            try:
                price_result = ml_engine.train_price_prediction_model(symbol)
                signal_result = ml_engine.train_signal_classification_model(symbol)
                print(f"ML Training completed for {symbol}: Price={price_result.get('success')}, Signal={signal_result.get('success')}")
            except Exception as e:
                print(f"Error en entrenamiento ML para {symbol}: {e}")
        
        thread = threading.Thread(target=train_models)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': f'Entrenamiento ML iniciado para {symbol}',
            'timestamp': datetime.datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/refresh')
def api_refresh():
    """API endpoint para refrescar datos (análisis completo)"""
    try:
        from processor import main as run_analysis
        
        # Ejecutar análisis completo en un hilo separado para no bloquear
        import threading
        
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

if __name__ == '__main__':
    print("🚀 Iniciando Trading Bot Dashboard...")
    print("📊 Dashboard disponible en: http://localhost:5000")
    print("🔄 Actualizaciones automáticas cada 30 segundos")
    print("\n" + "="*50)
    
    app.run(debug=True, host='0.0.0.0', port=5000)