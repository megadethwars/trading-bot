"""
Servicios de análisis y alertas
"""
import sqlite3
import datetime
from database import TradingDatabase
from acciones import ACCIONES_IPC_IBEX

class AlertasService:
    """Servicio para manejo de alertas de trading"""
    
    def __init__(self, database_path):
        self.database_path = database_path
        self.db = TradingDatabase(database_path)
    
    def get_db_connection(self):
        """Obtiene conexión a la base de datos"""
        return sqlite3.connect(self.database_path)
    
    def get_alertas_actuales(self):
        """Obtiene todas las alertas basadas en indicadores técnicos"""
        alertas = []
        
        # Extraer solo los símbolos de la lista de tuplas
        todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
        
        conn = self.get_db_connection()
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
                if resultado:
                    rsi, close, sma20, sma50, bb_upper, bb_lower, bb_medio = resultado
                    
                    # Obtener metadatos del símbolo
                    cursor.execute("SELECT name, country FROM stocks_metadata WHERE ticker = ?", (simbolo,))
                    metadata = cursor.fetchone()
                    nombre, pais = metadata if metadata else (simbolo, 'Desconocido')
                    
                    # Generar alertas basadas en indicadores técnicos
                    alertas_simbolo = self._generar_alertas_simbolo(
                        simbolo, nombre, pais, rsi, close, sma20, sma50, bb_upper, bb_lower, bb_medio
                    )
                    alertas.extend(alertas_simbolo)
                        
            except Exception as e:
                print(f"Error procesando alertas para {simbolo}: {e}")
                continue
                
        conn.close()
        return alertas
    
    def _generar_alertas_simbolo(self, simbolo, nombre, pais, rsi, close, sma20, sma50, bb_upper, bb_lower, bb_medio):
        """Genera alertas específicas para un símbolo"""
        alertas = []
        
        # Solo procesar si tenemos datos válidos
        if not all(x is not None for x in [rsi, close, sma20, sma50, bb_upper, bb_lower]):
            return alertas
        
        # Alertas RSI
        if rsi >= 70:
            alertas.append({
                'ticker': simbolo,
                'nombre': nombre,
                'pais': pais,
                'tipo': 'Sobrecompra',
                'mensaje': f'RSI muy alto ({rsi:.1f}) - Posible corrección',
                'nivel': 'warning',
                'valor': f'RSI: {rsi:.1f}',
                'fecha': datetime.datetime.now().isoformat()
            })
        elif rsi <= 30:
            alertas.append({
                'ticker': simbolo,
                'nombre': nombre,
                'pais': pais,
                'tipo': 'Sobreventa',
                'mensaje': f'RSI muy bajo ({rsi:.1f}) - Posible rebote',
                'nivel': 'success',
                'valor': f'RSI: {rsi:.1f}',
                'fecha': datetime.datetime.now().isoformat()
            })
        
        # Alertas Bandas de Bollinger
        if close >= bb_upper:
            alertas.append({
                'ticker': simbolo,
                'nombre': nombre,
                'pais': pais,
                'tipo': 'Banda Superior',
                'mensaje': f'Precio tocando banda superior - Sobrecompra técnica',
                'nivel': 'warning',
                'valor': f'${close:.2f} ≥ ${bb_upper:.2f}',
                'fecha': datetime.datetime.now().isoformat()
            })
        elif close <= bb_lower:
            alertas.append({
                'ticker': simbolo,
                'nombre': nombre,
                'pais': pais,
                'tipo': 'Banda Inferior',
                'mensaje': f'Precio tocando banda inferior - Sobreventa técnica',
                'nivel': 'success',
                'valor': f'${close:.2f} ≤ ${bb_lower:.2f}',
                'fecha': datetime.datetime.now().isoformat()
            })
        
        # Alertas Medias Móviles
        if sma20 > sma50 and close > sma20:
            distancia_pct = ((close - sma20) / sma20) * 100
            if distancia_pct > 5:  # Más de 5% arriba de SMA20
                alertas.append({
                    'ticker': simbolo,
                    'nombre': nombre,
                    'pais': pais,
                    'tipo': 'Momentum Alcista',
                    'mensaje': f'Fuerte momentum alcista - {distancia_pct:.1f}% sobre SMA20',
                    'nivel': 'success',
                    'valor': f'{distancia_pct:.1f}% sobre SMA20',
                    'fecha': datetime.datetime.now().isoformat()
                })
        elif sma20 < sma50 and close < sma20:
            distancia_pct = ((sma20 - close) / sma20) * 100
            if distancia_pct > 5:  # Más de 5% abajo de SMA20
                alertas.append({
                    'ticker': simbolo,
                    'nombre': nombre,
                    'pais': pais,
                    'tipo': 'Momentum Bajista',
                    'mensaje': f'Fuerte momentum bajista - {distancia_pct:.1f}% bajo SMA20',
                    'nivel': 'danger',
                    'valor': f'{distancia_pct:.1f}% bajo SMA20',
                    'fecha': datetime.datetime.now().isoformat()
                })
        
        return alertas
    
    def get_estadisticas_bd(self):
        """Obtiene estadísticas de la base de datos"""
        return self.db.get_stats()

class RecomendacionesService:
    """Servicio para manejo de recomendaciones"""
    
    def __init__(self, database_path):
        self.database_path = database_path
    
    def get_db_connection(self):
        """Obtiene conexión a la base de datos"""
        return sqlite3.connect(self.database_path)
    
    def get_recomendaciones_recientes(self, dias=7):
        """Obtiene recomendaciones de los últimos N días"""
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        fecha_limite = datetime.datetime.now() - datetime.timedelta(days=dias)
        
        try:
            cursor.execute("""
                SELECT r.ticker, sm.name, sm.country, r.recommendation_text, r.trend_text, 
                       r.rsi_value, r.close_price, r.created_at
                FROM recommendations r
                LEFT JOIN stocks_metadata sm ON r.ticker = sm.ticker
                WHERE r.created_at >= ?
                ORDER BY r.created_at DESC
            """, (fecha_limite.isoformat(),))
            
            recomendaciones = []
            for row in cursor.fetchall():
                ticker, nombre, pais, rec_text, trend_text, rsi, close_price, timestamp = row
                recomendaciones.append({
                    'ticker': ticker,
                    'nombre': nombre or ticker,
                    'pais': pais or 'Desconocido',
                    'recomendacion': rec_text,
                    'tendencia': trend_text,
                    'rsi': rsi,
                    'precio': close_price,
                    'fecha': timestamp
                })
            
            return recomendaciones
            
        except Exception as e:
            print(f"Error obteniendo recomendaciones: {e}")
            return []
        finally:
            conn.close()