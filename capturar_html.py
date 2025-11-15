import time
from selenium import webdriver
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.firefox import GeckoDriverManager

def capturar_html_completo():
    """
    Abre la página, espera y extrae el código fuente completo.
    """
    print("🚀 Iniciando script...")
    print("Se capturará el código fuente completo de la página.")
    
    driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()))
    
    try:
        # URL de la página principal
        url = "https://www.congresojal.gob.mx/trabajo/infolej"
        driver.get(url)
        
        print("-> Página cargada. Esperando 10 segundos...")
        # Pausa fija para asegurar que todos los scripts se hayan ejecutado
        time.sleep(10) 
        
        print("✅ Extrayendo código fuente...")
        
        # Obtenemos el código fuente completo de la página ya renderizada
        page_source = driver.page_source
        
        print("\n--- INICIO DEL CÓDIGO FUENTE ---\n")
        print(page_source)
        print("\n--- FIN DEL CÓDIGO FUENTE ---\n")
        
    except Exception as e:
        print(f"❌ Ocurrió un error inesperado: {e}")
    finally:
        driver.quit()
        print("-> Navegador cerrado.")

if __name__ == "__main__":
    capturar_html_completo()