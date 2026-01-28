"""
Trading Bot V1 - Script de Entrenamiento ML
Entrena modelos de Machine Learning para todas las acciones monitoreadas
"""

import sys
import os
from ml_engine import TradingMLEngine
from acciones import ACCIONES_IPC_IBEX
from datetime import datetime
import json

def convert_numpy_types(obj):
    """Convert numpy types to native Python types for JSON serialization"""
    if hasattr(obj, 'item'):
        return obj.item()
    elif isinstance(obj, dict):
        return {str(k): convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    return obj

def train_all_models():
    """Entrena modelos ML para todas las acciones"""
    ml_engine = TradingMLEngine()
    
    # Extraer solo los símbolos
    symbols = [accion[0] for accion in ACCIONES_IPC_IBEX]
    
    # Resultado del entrenamiento
    training_results = {
        'timestamp': datetime.now().isoformat(),
        'total_symbols': len(symbols),
        'successful_price_models': 0,
        'successful_signal_models': 0,
        'failed_symbols': [],
        'results': {}
    }
    
    print("🚀 INICIANDO ENTRENAMIENTO DE MODELOS ML")
    print(f"📊 Total de símbolos: {len(symbols)}")
    print("="*60)
    
    for i, symbol in enumerate(symbols, 1):
        print(f"\n[{i}/{len(symbols)}] 🤖 Entrenando modelos para {symbol}...")
        
        try:
            # Entrenar modelo de predicción de precios
            print(f"   📈 Predicción de precios...")
            price_result = ml_engine.train_price_prediction_model(symbol)
            
            # Entrenar modelo de clasificación de señales
            print(f"   🎯 Clasificación de señales...")
            signal_result = ml_engine.train_signal_classification_model(symbol)
            
            # Almacenar resultados
            training_results['results'][symbol] = {
                'price_model': price_result,
                'signal_model': signal_result
            }
            
            # Contar éxitos
            if price_result.get('success'):
                training_results['successful_price_models'] += 1
                print(f"   ✅ Modelo de precios: OK (MSE test: {price_result.get('test_mse', 0):.4f})")
            else:
                print(f"   ❌ Modelo de precios: {price_result.get('error', 'Error desconocido')}")
            
            if signal_result.get('success'):
                training_results['successful_signal_models'] += 1
                print(f"   ✅ Modelo de señales: OK (Accuracy: {signal_result.get('test_accuracy', 0):.3f})")
            else:
                print(f"   ❌ Modelo de señales: {signal_result.get('error', 'Error desconocido')}")
            
            if not (price_result.get('success') or signal_result.get('success')):
                training_results['failed_symbols'].append(symbol)
        
        except Exception as e:
            print(f"   💥 Error general para {symbol}: {str(e)}")
            training_results['failed_symbols'].append(symbol)
            training_results['results'][symbol] = {
                'price_model': {'success': False, 'error': str(e)},
                'signal_model': {'success': False, 'error': str(e)}
            }
    
    # Guardar resultados
    results_file = 'ml_training_results.json'
    
    training_results_json = convert_numpy_types(training_results)
    
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump(training_results_json, f, indent=2, ensure_ascii=False)
    
    # Resumen final
    print("\n" + "="*60)
    print("📋 RESUMEN DEL ENTRENAMIENTO")
    print("="*60)
    print(f"✅ Modelos de precios exitosos: {training_results['successful_price_models']}/{len(symbols)}")
    print(f"✅ Modelos de señales exitosos: {training_results['successful_signal_models']}/{len(symbols)}")
    print(f"❌ Símbolos fallidos: {len(training_results['failed_symbols'])}")
    print(f"📁 Resultados guardados en: {results_file}")
    
    if training_results['failed_symbols']:
        print(f"\n❌ Símbolos con problemas: {', '.join(training_results['failed_symbols'])}")
    
    return training_results

def test_predictions():
    """Prueba las predicciones con algunos símbolos"""
    ml_engine = TradingMLEngine()
    
    # Probar con algunos símbolos exitosos
    test_symbols = ['BIMBOA.MX', 'SAN.MC', 'BBVA.MC', 'TEF.MC', 'WALMEX.MX']
    
    print("\n" + "="*60)
    print("🔮 PROBANDO PREDICCIONES ML")
    print("="*60)
    
    predictions = {}
    
    for symbol in test_symbols:
        print(f"\n🔍 Predicciones para {symbol}:")
        
        try:
            # Predicción de precio
            price_pred = ml_engine.predict_price(symbol)
            if price_pred:
                print(f"   💰 Precio actual: ${price_pred['current_price']:.2f}")
                print(f"   📈 Precio predicho: ${price_pred['predicted_price']:.2f}")
                print(f"   📊 Cambio esperado: {price_pred['price_change_pct']:.2f}%")
            else:
                print(f"   ❌ No se pudo predecir precio")
            
            # Predicción de señal
            signal_pred = ml_engine.predict_signal(symbol)
            if signal_pred:
                print(f"   🎯 Señal: {signal_pred['signal']}")
                print(f"   🎲 Confianza: {signal_pred['confidence']}")
                print(f"   📊 Probabilidad: {signal_pred['probability']:.3f}")
            else:
                print(f"   ❌ No se pudo predecir señal")
            
            predictions[symbol] = {
                'price': price_pred,
                'signal': signal_pred
            }
            
        except Exception as e:
            print(f"   💥 Error: {str(e)}")
            predictions[symbol] = {'error': str(e)}
    
    # Guardar predicciones de prueba
    pred_file = 'ml_test_predictions.json'
    
    # Convertir numpy types para JSON
    predictions_json = convert_numpy_types(predictions)
    
    with open(pred_file, 'w', encoding='utf-8') as f:
        json.dump(predictions_json, f, indent=2, ensure_ascii=False)
    
    print(f"\n📁 Predicciones de prueba guardadas en: {pred_file}")
    
    return predictions

if __name__ == "__main__":
    print("🤖 SISTEMA DE MACHINE LEARNING - TRADING BOT V1")
    print("Iniciado:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    # Verificar que tenemos datos en la BD
    try:
        import sqlite3
        conn = sqlite3.connect('trading_data.db')
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM price_data")
        total_records = cursor.fetchone()[0]
        conn.close()
        
        print(f"📊 Registros en BD: {total_records}")
        
        if total_records < 100:
            print("⚠️  Pocos datos en la base de datos. Ejecuta primero el análisis básico.")
            print("   Comando: python trading_bot.py")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error verificando BD: {e}")
        sys.exit(1)
    
    # Entrenar modelos
    training_results = train_all_models()
    
    # Probar predicciones si hubo algunos modelos exitosos
    if training_results['successful_price_models'] > 0 or training_results['successful_signal_models'] > 0:
        test_predictions()
    
    print("\n🎉 ¡Entrenamiento de ML completado!")
    print("📊 Los modelos están listos para usar en el dashboard.")