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
                else:
                    print(f"No hay datos técnicos para {simbolo}")
                        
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
            print(f"Datos incompletos para {simbolo}, saltando alertas. falta alguno de: RSI({rsi}), Close({close}), SMA20({sma20}), SMA50({sma50}), BB_Upper({bb_upper}), BB_Lower({bb_lower})")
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
        

        #if (alertas == []):
        #    print(f"No se generaron alertas para {simbolo}. Datos: RSI({rsi}), Close({close}), SMA20({sma20}), SMA50({sma50}), BB_Upper({bb_upper}), BB_Lower({bb_lower})")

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

class AccionesService:
    """Servicio para manejo del listado de acciones con clasificaciones"""
    
    def __init__(self, database_path):
        self.database_path = database_path
        self.db = TradingDatabase(database_path)
    
    def get_db_connection(self):
        """Obtiene conexión a la base de datos"""
        return sqlite3.connect(self.database_path)
    
    def clasificar_rsi(self, rsi):
        """Clasifica el RSI en categorías"""
        if rsi is None:
            return 'sin_datos'
        
        if rsi >= 70:
            return 'sobreventa'  # Señal de venta
        elif rsi >= 60:
            return 'venta'
        elif rsi >= 40:
            return 'neutral'
        elif rsi >= 30:
            return 'compra'
        else:
            return 'sobrecompra'  # Señal de compra fuerte
    
    def determinar_tendencia(self, close, sma20, sma50):
        """Determina la tendencia basada en medias móviles"""
        if close is None or sma20 is None or sma50 is None:
            return 'neutral'
        
        # Tendencia alcista: precio > SMA20 > SMA50
        if close > sma20 and sma20 > sma50:
            return 'alcista'
        # Tendencia bajista: precio < SMA20 < SMA50  
        elif close < sma20 and sma20 < sma50:
            return 'bajista'
        else:
            return 'neutral'
    
    def get_todas_acciones_clasificadas(self):
        """Obtiene todas las acciones con datos y sus clasificaciones"""
        acciones = []
        
        # Extraer símbolos de la lista
        todos_los_simbolos = [accion[0] for accion in ACCIONES_IPC_IBEX]
        conn = self.get_db_connection()
        cursor = conn.cursor()
        
        try:
            for simbolo in todos_los_simbolos:
                # Obtener datos técnicos más recientes
                cursor.execute("""
                    SELECT ti.rsi, pd.close, ti.sma20, ti.sma50, ti.bollinger_upper, ti.bollinger_lower,
                           ti.date, pd.volume
                    FROM technical_indicators ti
                    LEFT JOIN price_data pd ON ti.ticker = pd.ticker AND ti.date = pd.date
                    WHERE ti.ticker = ? 
                    ORDER BY ti.date DESC 
                    LIMIT 1
                """, (simbolo,))
                
                resultado = cursor.fetchone()
                if resultado:
                    rsi, close, sma20, sma50, bb_upper, bb_lower, fecha, volume = resultado
                    
                    # Obtener metadatos del símbolo
                    cursor.execute("SELECT name, country FROM stocks_metadata WHERE ticker = ?", (simbolo,))
                    metadata = cursor.fetchone()
                    nombre, pais = metadata if metadata else (simbolo, 'Desconocido')
                    
                    # Clasificar RSI y determinar tendencia
                    clasificacion_rsi = self.clasificar_rsi(rsi)
                    tendencia = self.determinar_tendencia(close, sma20, sma50)
                    
                    # Solo incluir si hay datos válidos (al menos precio)
                    if close is not None:
                        acciones.append({
                            'ticker': simbolo,
                            'nombre': nombre,
                            'pais': pais,
                            'precio': round(float(close), 4),
                            'fecha': fecha,
                            'rsi': round(float(rsi), 2) if rsi is not None else None,
                            'clasificacion_rsi': clasificacion_rsi,
                            'tendencia': tendencia,
                            'sma20': round(float(sma20), 4) if sma20 is not None else None,
                            'sma50': round(float(sma50), 4) if sma50 is not None else None,
                            'volume': int(volume) if volume is not None else 0,
                            'bollinger_upper': round(float(bb_upper), 4) if bb_upper is not None else None,
                            'bollinger_lower': round(float(bb_lower), 4) if bb_lower is not None else None
                        })
            
            # Ordenar por país y luego por ticker
            acciones.sort(key=lambda x: (x['pais'], x['ticker']))
            return acciones
            
        except Exception as e:
            print(f"Error obteniendo acciones clasificadas: {e}")
            return []
        finally:
            conn.close()