import os
import time
import glob
from selenium import webdriver
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException, TimeoutException

def configurar_descargas_firefox(directorio_descarga):
    """Configura las opciones de Firefox para descargar archivos automáticamente."""
    options = FirefoxOptions()
    # options.add_argument("--headless")
    options.set_preference("browser.download.folderList", 2)
    options.set_preference("browser.download.dir", directorio_descarga)
    options.set_preference("browser.download.useDownloadDir", True)
    options.set_preference("browser.helperApps.neverAsk.saveToDisk", "application/pdf, application/msword, application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    options.set_preference("pdfjs.disabled", True)
    return options

def descargar_y_renombrar_pdfs():
    """
    Busca, descarga y renombra todos los documentos PDF, iniciando desde una página específica.
    """
    # --- CONFIGURACIÓN DE INICIO ---
    pagina_de_inicio = 25
    
    nombre_carpeta = "documentos_infolej"
    directorio_descarga = os.path.join(os.getcwd(), nombre_carpeta)
    if not os.path.exists(directorio_descarga):
        os.makedirs(directorio_descarga)
        print(f"📁 Carpeta '{nombre_carpeta}' creada.")

    options = configurar_descargas_firefox(directorio_descarga)
    driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()), options=options)
    wait = WebDriverWait(driver, 30)
    url_directa = "https://infolej.congresojal.gob.mx/"
    
    try:
        driver.get(url_directa)
        print("-> Haciendo clic en 'Buscar'...")
        wait.until(EC.element_to_be_clickable((By.ID, "btnBuscar"))).click()
        
        print("-> Esperando carga de la primera página de resultados...")
        wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(., 'Ver más detalles')]")))
        print("✅ Primera página cargada.")

        # --- NUEVO: NAVEGAR HASTA LA PÁGINA DE INICIO ---
        if pagina_de_inicio > 1:
            print(f"-> Navegando hasta la página {pagina_de_inicio}...")
            for i in range(pagina_de_inicio - 1):
                try:
                    active_page_li = driver.find_element(By.XPATH, "//li[@class='page-item active']")
                    next_page_li = active_page_li.find_element(By.XPATH, "./following-sibling::li")
                    next_page_link = next_page_li.find_element(By.TAG_NAME, 'a')
                    
                    if not next_page_link.get_attribute("href"):
                        print(f"  -> No se pudo llegar a la página {pagina_de_inicio}. La última página es la actual. Continuando desde aquí.")
                        break
                    
                    print(f"  -> Pasando a página {i+2}...")
                    next_page_link.click()
                    # Espera crucial para que el contenido de la nueva página cargue
                    wait.until(EC.staleness_of(active_page_li))
                    wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(., 'Ver más detalles')]")))

                except NoSuchElementException:
                    print(f"  -> No se pudo encontrar la página {i+2}. La paginación terminó antes de lo esperado.")
                    break
            print(f"✅ Se ha llegado a la página de inicio: {pagina_de_inicio}.")

        page_num = pagina_de_inicio
        while True:
            print(f"\n--- Procesando Página {page_num} ---")
            
            enlaces_detalles = driver.find_elements(By.XPATH, "//a[contains(., 'Ver más detalles')]")
            num_enlaces = len(enlaces_detalles)
            print(f"-> Se encontraron {num_enlaces} resultados en esta página.")

            for i in range(num_enlaces):
                try:
                    enlaces = driver.find_elements(By.XPATH, "//a[contains(., 'Ver más detalles')]")
                    enlace_actual = enlaces[i]
                    
                    print(f"  -> Procesando resultado {i+1}/{num_enlaces}...")
                    enlace_actual.click()
                    
                    modal = wait.until(EC.visibility_of_element_located((By.ID, "modalDetalles")))
                    wait.until(EC.visibility_of_element_located((By.XPATH, "//div[@id='modalContent']//table")))
                    
                    num_infolej_raw = modal.find_element(By.XPATH, ".//h5").text
                    num_infolej = num_infolej_raw.replace("No. INFOLEJ:", "").strip().replace("/", "-")
                    
                    print(f"    -> Buscando el archivo con estado 'Ingreso Administrativo' para {num_infolej}...")
                    fila_correcta = modal.find_element(By.XPATH, ".//tr[contains(., 'Ingreso Administrativo')]")
                    enlace_pdf = fila_correcta.find_element(By.XPATH, ".//td[1]//a")
                    
                    enlace_pdf.click()
                    print(f"    -> Descarga iniciada.")
                    
                    time.sleep(2) 
                    seconds_waited = 0
                    while any(".part" in f for f in os.listdir(directorio_descarga)):
                        time.sleep(1)
                        seconds_waited += 1
                        if seconds_waited > 60:
                            print("    ⚠️ La descarga tardó demasiado. Saltando renombrado.")
                            break
                    else:
                        files = glob.glob(os.path.join(directorio_descarga, '*'))
                        latest_file = max(files, key=os.path.getctime)
                        nuevo_nombre = f"No_INFOLEJ_{num_infolej}.pdf"
                        if nuevo_nombre not in latest_file:
                            os.rename(latest_file, os.path.join(directorio_descarga, nuevo_nombre))
                            print(f"    -> Archivo renombrado a: {nuevo_nombre}")

                    wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@id='modalDetalles']//button[text()='Cerrar']"))).click()
                    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal-backdrop")))
                    
                except NoSuchElementException:
                    print(f"    ⚠️ No se encontró un archivo con 'Ingreso Administrativo'. Continuando.")
                    try:
                        wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@id='modalDetalles']//button[text()='Cerrar']"))).click()
                        wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".modal-backdrop")))
                    except Exception:
                        driver.refresh()
                        time.sleep(3)
                    continue
                except (StaleElementReferenceException, TimeoutException) as e:
                    print(f"    ⚠️ Error de sincronización. Saltando. Error: {e}")
                    driver.refresh()
                    time.sleep(3)
                    continue

            try:
                print("-> Buscando siguiente página...")
                active_page_li = driver.find_element(By.XPATH, "//li[@class='page-item active']")
                next_page_li = active_page_li.find_element(By.XPATH, "./following-sibling::li")
                next_page_link = next_page_li.find_element(By.TAG_NAME, 'a')
                if not next_page_link.get_attribute("href"): break
                next_page_link.click()
                page_num += 1
                wait.until(EC.staleness_of(active_page_li))
                wait.until(EC.presence_of_element_located((By.XPATH, "//a[contains(., 'Ver más detalles')]")))
                print("   -> Siguiente página cargada.")
            except NoSuchElementException:
                print("-> Fin de la paginación.")
                break

    except Exception as e:
        print(f"❌ Ocurrió un error general en el script: {e}")
    finally:
        print("-> Cerrando el navegador.")
        driver.quit()

if __name__ == "__main__":
    descargar_y_renombrar_pdfs()
    print("\n🎉 ¡Proceso de descarga y renombrado completado!")