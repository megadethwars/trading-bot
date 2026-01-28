#!/usr/bin/env python3
"""
Script para probar el sistema de persistencia de datos.
Ejecuta algunos tests básicos de la funcionalidad SQLite.
"""

from database import TradingDatabase
from processor import Accion
from acciones import ACCIONES_IPC_IBEX
import os

def test_database():
    """Prueba básica del sistema de base de datos"""
    
    print("🧪 === TEST DE BASE DE DATOS ===")
    print()
    
    # Crear base de datos de prueba
    test_db_path = 'test_trading_data.db'
    
    # Eliminar BD de prueba si existe
    if os.path.exists(test_db_path):
        os.remove(test_db_path)
    
    db = TradingDatabase(test_db_path)
    print(f"✅ Base de datos creada: {test_db_path}")
    
    # Stats iniciales
    stats = db.get_stats()
    print(f"📊 Estadísticas iniciales: {stats}")
    print()
    
    # Probar con una sola acción primero
    ticker, nombre, pais = ACCIONES_IPC_IBEX[0]  # ALFAA.MX
    print(f"🔄 Probando con: {ticker} - {nombre}")
    
    accion = Accion(ticker, nombre, pais, db)
    
    # Descargar datos (primera vez)
    print("📥 Primera descarga (debería ir a internet)...")
    accion.descargar_datos(periodo='3mo', intervalo='1d')
    
    if accion.datos is not None:
        print(f"✅ Datos descargados: {len(accion.datos)} registros")
        print(f"📅 Fecha más reciente: {accion.datos.index[-1]}")
        
        # Stats después de primera descarga
        stats_after = db.get_stats()
        print(f"📊 Estadísticas después de descarga: {stats_after}")
        print()
        
        # Segunda "descarga" (debería usar cache)
        print("📥 Segunda descarga (debería usar cache)...")
        accion2 = Accion(ticker, nombre, pais, db)
        accion2.descargar_datos(periodo='3mo', intervalo='1d')
        
        if accion2.datos is not None:
            print(f"✅ Datos desde cache: {len(accion2.datos)} registros")
        
        # Probar recomendaciones
        datos_limpios = accion.datos.dropna()
        if not datos_limpios.empty:
            rec_code, rec_text = accion.recomendar(datos_limpios)
            print(f"🎯 Recomendación: {rec_text} (código: {rec_code})")
            
            trend_code, trend_text = accion.tendencia(datos_limpios)
            print(f"📈 Tendencia: {trend_text} (código: {trend_code})")
    
    else:
        print("❌ No se pudieron descargar datos")
    
    print()
    print("🧪 === FIN DE TESTS ===")
    print(f"🗃️ Base de datos de prueba guardada en: {test_db_path}")
    print("Puedes inspeccionarla con cualquier cliente SQLite")

def test_multiple_stocks():
    """Prueba con múltiples acciones"""
    
    print("\n🧪 === TEST MÚLTIPLES ACCIONES ===")
    
    # Usar BD principal
    db = TradingDatabase()
    
    # Probar con las primeras 3 acciones
    test_stocks = ACCIONES_IPC_IBEX[:3]
    
    for ticker, nombre, pais in test_stocks:
        print(f"\n🔄 Procesando: {ticker} - {nombre} ({pais})")
        
        accion = Accion(ticker, nombre, pais, db)
        accion.descargar_datos(periodo='1mo', intervalo='1d')
        
        if accion.datos is not None and not accion.datos.empty:
            datos_limpios = accion.datos.dropna()
            rec_code, rec_text = accion.recomendar(datos_limpios)
            trend_code, trend_text = accion.tendencia(datos_limpios)
            
            print(f"  📊 Registros: {len(datos_limpios)}")
            print(f"  🎯 Recomendación: {rec_text}")
            print(f"  📈 Tendencia: {trend_text}")
        else:
            print(f"  ❌ Sin datos para {ticker}")
    
    # Stats finales
    stats = db.get_stats()
    print(f"\n📊 Estadísticas finales: {stats}")

if __name__ == "__main__":
    try:
        test_database()
        test_multiple_stocks()
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Tests interrumpidos por el usuario")
    except Exception as e:
        print(f"\n❌ Error durante los tests: {str(e)}")
        import traceback
        traceback.print_exc()