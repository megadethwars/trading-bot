"""
Rutas principales del dashboard
"""
from flask import Blueprint, render_template, jsonify, request
from models.trading_services import AlertasService, RecomendacionesService, AccionesService
from config.settings import config
from database import TradingDatabase
from acciones import ACCIONES_IPC_IBEX

main_bp = Blueprint('main', __name__)

# Inicializar servicios
alertas_service = AlertasService(config.DATABASE_PATH)
recomendaciones_service = RecomendacionesService(config.DATABASE_PATH)
acciones_service = AccionesService(config.DATABASE_PATH)

@main_bp.route('/')
def dashboard():
    """Página principal del dashboard - Alertas"""
    return render_template('dashboard.html', active_page='alertas')

@main_bp.route('/acciones')
def acciones_dashboard():
    """Dashboard de acciones clasificadas"""
    return render_template('acciones.html', active_page='acciones')

@main_bp.route('/api/alertas')
def api_alertas():
    """API para obtener alertas actuales"""
    try:
        alertas = alertas_service.get_alertas_actuales()
        
        return jsonify({
            'status': 'success',
            'alertas': alertas,
            'total': len(alertas)
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'alertas': [],
            'total': 0
        }), 500

@main_bp.route('/api/estadisticas')
def api_estadisticas():
    """API para obtener estadísticas de la base de datos"""
    try:
        stats = alertas_service.get_estadisticas_bd()
        
        # Obtener recomendaciones recientes
        recomendaciones_recientes = recomendaciones_service.get_recomendaciones_recientes(7)
        
        # Obtener alertas para contar las activas
        alertas = alertas_service.get_alertas_actuales()
        
        # Contar tipos de recomendaciones
        rec_counts = {}
        for rec in recomendaciones_recientes:
            tipo = rec.get('recomendacion', 'Desconocido')
            rec_counts[tipo] = rec_counts.get(tipo, 0) + 1
        
        return jsonify({
            'status': 'success',
            'total_symbols': stats.get('stocks_metadata', 0),
            'total_records': stats.get('price_data', 0),
            'recent_recommendations': len(recomendaciones_recientes),
            'active_alerts': len(alertas),
            'stats': stats,
            'distribucion_recomendaciones': rec_counts
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@main_bp.route('/api/resumen')
def api_resumen():
    """API para resumen/estadísticas (alias de estadisticas)"""
    return api_estadisticas()

@main_bp.route('/api/analisis/<symbol>')
def api_analisis(symbol):
    """API para análisis individual de un símbolo"""
    try:
        # Obtener datos específicos del símbolo
        from processor import Accion
        from config.settings import config
        
        db = TradingDatabase(config.DATABASE_PATH)
        
        # Buscar el símbolo en la lista de acciones
        symbol_upper = symbol.upper()
        symbol_data = None
        for ticker, nombre, pais in ACCIONES_IPC_IBEX:
            if ticker.upper() == symbol_upper:
                symbol_data = (ticker, nombre, pais)
                break
        
        if not symbol_data:
            return jsonify({
                'status': 'error',
                'message': f'Símbolo {symbol} no encontrado'
            }), 404
        
        ticker, nombre, pais = symbol_data
        
        # Crear instancia y obtener datos
        accion = Accion(ticker, nombre, pais, db)
        datos = accion.db.get_latest_data(ticker)
        
        if datos is None or datos.empty:
            return jsonify({
                'status': 'error',
                'message': f'No hay datos disponibles para {symbol}'
            }), 404
        
        # Obtener último registro
        ultimo = datos.iloc[-1]
        
        return jsonify({
            'status': 'success',
            'symbol': ticker,
            'nombre': nombre,
            'pais': pais,
            'data': {
                'precio': float(ultimo.get('Close', 0)),
                'fecha': str(ultimo.name) if hasattr(ultimo, 'name') else None,
                'rsi': float(ultimo.get('RSI', 0)) if 'RSI' in ultimo.index and ultimo.get('RSI') is not None else None,
                'sma20': float(ultimo.get('SMA20', 0)) if 'SMA20' in ultimo.index and ultimo.get('SMA20') is not None else None,
                'sma50': float(ultimo.get('SMA50', 0)) if 'SMA50' in ultimo.index and ultimo.get('SMA50') is not None else None,
                'bollinger_upper': float(ultimo.get('Bollinger_Upper', 0)) if 'Bollinger_Upper' in ultimo.index and ultimo.get('Bollinger_Upper') is not None else None,
                'bollinger_lower': float(ultimo.get('Bollinger_Lower', 0)) if 'Bollinger_Lower' in ultimo.index and ultimo.get('Bollinger_Lower') is not None else None
            }
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@main_bp.route('/api/recomendaciones')
def api_recomendaciones():
    """API para obtener recomendaciones recientes"""
    try:
        dias = request.args.get('dias', 7, type=int)
        recomendaciones = recomendaciones_service.get_recomendaciones_recientes(dias)
        
        return jsonify({
            'status': 'success',
            'recomendaciones': recomendaciones,
            'total': len(recomendaciones)
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'recomendaciones': [],
            'total': 0
        }), 500

@main_bp.route('/api/acciones')
def api_acciones():
    """API para obtener todas las acciones con clasificaciones de RSI y tendencia"""
    try:
        # Parámetros opcionales para filtrar
        pais = request.args.get('pais', None)
        clasificacion_rsi = request.args.get('rsi', None)
        tendencia = request.args.get('tendencia', None)
        
        acciones = acciones_service.get_todas_acciones_clasificadas()
        
        # Aplicar filtros si se proporcionan
        if pais:
            acciones = [acc for acc in acciones if acc['pais'].lower() == pais.lower()]
        
        if clasificacion_rsi:
            acciones = [acc for acc in acciones if acc['clasificacion_rsi'] == clasificacion_rsi]
            
        if tendencia:
            acciones = [acc for acc in acciones if acc['tendencia'] == tendencia]
        
        # Crear resumen estadístico
        total_acciones = len(acciones)
        resumen_rsi = {}
        resumen_tendencia = {}
        
        for acc in acciones:
            # Contar clasificaciones RSI
            rsi_cat = acc['clasificacion_rsi']
            resumen_rsi[rsi_cat] = resumen_rsi.get(rsi_cat, 0) + 1
            
            # Contar tendencias
            tend = acc['tendencia']
            resumen_tendencia[tend] = resumen_tendencia.get(tend, 0) + 1
        
        return jsonify({
            'status': 'success',
            'acciones': acciones,
            'total': total_acciones,
            'resumen': {
                'clasificacion_rsi': resumen_rsi,
                'tendencia': resumen_tendencia,
                'por_pais': len(set(acc['pais'] for acc in acciones))
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e),
            'acciones': [],
            'total': 0
        }), 500