import yfinance as yf
from database import TradingDatabase
import sys

def download_specific_symbol(symbol):
    """Descarga datos para un símbolo específico"""
    db = TradingDatabase()
    
    print(f"🌐 Descargando datos para {symbol}...")
    
    # Intentar diferentes variaciones del ticker
    tickers_to_try = [symbol]
    if not symbol.endswith('.MX') and not symbol.endswith('.MC'):
        tickers_to_try.extend([f"{symbol}.MX", f"{symbol}.MC"])
    
    for ticker in tickers_to_try:
        try:
            print(f"   Probando: {ticker}")
            data = yf.download(ticker, period='1y', interval='1d')
            
            if data is not None and not data.empty:
                print(f"   ✅ Datos obtenidos: {len(data)} registros")
                print(f"   📅 Fechas: {data.index[0].date()} → {data.index[-1].date()}")
                
                # Guardar en base de datos
                db.save_price_data(ticker, data)
                print(f"   💾 Datos guardados en BD")
                
                # Mostrar algunos precios
                print(f"   💰 Últimos precios:")
                for i, (date, row) in enumerate(data.tail(3).iterrows()):
                    close_price = row.get('Close', 0)
                    if close_price != 0:
                        print(f"     {date.date()}: ${close_price:.2f}")
                
                return True
                
        except Exception as e:
            print(f"   ❌ Error con {ticker}: {e}")
    
    print(f"   ⚠️ No se encontraron datos para {symbol}")
    return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python download_symbol.py SYMBOL")
        print("Ejemplos:")
        print("  python download_symbol.py AMX")
        print("  python download_symbol.py AMXL.MX") 
        print("  python download_symbol.py SAN.MC")
        sys.exit(1)
    
    symbol = sys.argv[1].upper()
    download_specific_symbol(symbol)