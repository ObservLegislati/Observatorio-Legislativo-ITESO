import os
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException, TimeoutException

def pasada_1_crear_indice(driver, wait):
    """
    Navega por todas las páginas y extrae la información básica para crear un índice.
    """
    print("--- INICIANDO PASADA 1: Creando índice de todas las iniciativas ---")
    
    url_directa = "https://infolej.congresojal.gob.mx/"
    print(f"-> Navegando a: {url_directa}")
    driver.get(url_directa)
    
    lista_indice = []
    
    print("-> Haciendo clic en 'Buscar'...")
    wait.until(EC.element_to_be_clickable((By.ID, "btnBuscar"))).click()
    
    # --- CORRECCIÓN FINAL: ESPERAR POR LOS DIV DE RESULTADOS, NO POR UNA TABLA ---
    print("-> Esperando que la primera página de resultados cargue...")
    # Buscamos el primer div con la clase 'container-fluid' DENTRO del div 'cargainfo'
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div#cargainfo div.container-fluid")))
    print("✅ Primera página cargada.")
    time.sleep(2) # Pausa de estabilización

    page_num = 1
    while True:
        print(f"-> Leyendo índice de página {page_num}...")
        
        # El localizador ahora busca los divs de cada resultado
        resultados = driver.find_elements(By.CSS_SELECTOR, "div#cargainfo div.container-fluid")
        for resultado in resultados:
            try:
                # Extraemos los datos basándonos en la nueva estructura
                num_infolej = resultado.find_element(By.TAG_NAME, "strong").text.replace("No. INFOLEJ:", "").strip()
                descripcion = resultado.find_element(By.CSS_SELECTOR, "span.summary").text.strip()
                lista_indice.append({"NO_INFOLEJ": num_infolej, "DESCRIPCION": descripcion})
            except NoSuchElementException:
                # Si un div no tiene la estructura de un resultado (ej. el 'Total de Registros'), lo ignoramos
                continue
        
        try:
            active_page_li = driver.find_element(By.XPATH, "//li[@class='page-item active']")
            next_page_li = active_page_li.find_element(By.XPATH, "./following-sibling::li")
            next_page_link = next_page_li.find_element(By.TAG_NAME, 'a')
            if not next_page_link.get_attribute("href"):
                print("-> Fin de la paginación.")
                break
            next_page_link.click()
            page_num += 1
            wait.until(EC.staleness_of(active_page_li))
            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div#cargainfo div.container-fluid")))
            time.sleep(2)
        except NoSuchElementException:
            print("-> Fin de la paginación.")
            break
            
    df_indice = pd.DataFrame(lista_indice)
    df_indice.to_csv("indice_iniciativas.csv", index=False)
    print(f"✅ PASADA 1 COMPLETA: Se creó un índice con {len(df_indice)} iniciativas.")
    return lista_indice

# El resto del script (pasada_2_procesar_iniciativas y el bloque __main__) permanece igual
def pasada_2_procesar_iniciativas(driver, wait, lista_indice):
    """
    Lee el índice de iniciativas, omite las ya procesadas y procesa las restantes.
    """
    print("\n--- INICIANDO PASADA 2: Procesando cada iniciativa individualmente ---")
    
    nombre_archivo_excel = "base_de_datos_iniciativas.xlsx"
    
    processed_ids = set()
    try:
        df_existente = pd.read_excel(nombre_archivo_excel)
        processed_ids = set(df_existente['NO_INFOLEJ'].astype(str))
        print(f"✅ Se encontraron {len(processed_ids)} registros existentes. Se omitirán.")
    except FileNotFoundError:
        print("-> No se encontró Excel previo. Se creará uno nuevo.")
        
    nuevas_iniciativas = []
    
    for index, iniciativa in enumerate(lista_indice):
        num_infolej = iniciativa["NO_INFOLEJ"]
        
        if num_infolej in processed_ids:
            print(f"-> Omitiendo {num_infolej} (ya en Excel).")
            continue
            
        print(f"\n-> Procesando {index + 1}/{len(lista_indice)}: {num_infolej}")
        try:
            driver.get("https://infolej.congresojal.gob.mx/")
            
            input_infolej = wait.until(EC.presence_of_element_located((By.ID, "c_numinfolej")))
            input_infolej.clear()
            input_infolej.send_keys(num_infolej)
            
            driver.find_element(By.ID, 'btnBuscar').click()
            
            enlace_actual = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "a[data-target='#modalDetalles']")))
            enlace_actual.click()
            
            modal = wait.until(EC.visibility_of_element_located((By.ID, "modalDetalles")))
            wait.until(EC.visibility_of_element_located((By.XPATH, "//div[@id='modalContent']//table")))
            
            try:
                div_autor = modal.find_element(By.XPATH, ".//strong[contains(text(), 'AUTOR ORIGEN')]/parent::div")
                nombre_autor = div_autor.text.replace("AUTOR ORIGEN / CONDICION", "").split('/')[0].strip()
            except NoSuchElementException:
                nombre_autor = "No encontrado"
            try:
                div_comision = modal.find_element(By.XPATH, ".//strong[contains(text(), 'COMISIÓN(ES) DE ESTUDIO')]/parent::div")
                nombre_comision = div_comision.text.replace("COMISIÓN(ES) DE ESTUDIO:", "").strip()
            except NoSuchElementException:
                nombre_comision = "No encontrada"

            fila_correcta = modal.find_element(By.XPATH, ".//tr[contains(., 'Ingreso Administrativo')]")
            fecha_ingreso = fila_correcta.find_element(By.XPATH, "./td[5]").text
            link_pdf_completo = fila_correcta.find_element(By.XPATH, "./td[1]//a").get_attribute("href")
            
            datos_iniciativa = {
                "NO_INFOLEJ": num_infolej,
                "DESCRIPCION": iniciativa["DESCRIPCION"],
                "AUTOR": nombre_autor,
                "COMISIONES": nombre_comision,
                "FECHA_INGRESO": fecha_ingreso,
                "LINK_PDF": link_pdf_completo
            }
            nuevas_iniciativas.append(datos_iniciativa)
            print(f"    -> Datos extraídos exitosamente.")

        except Exception as e:
            print(f"    ⚠️ Ocurrió un error procesando {num_infolej}: {e}. Se registrará como 'error'.")
            datos_error = { "NO_INFOLEJ": num_infolej, "DESCRIPCION": iniciativa["DESCRIPCION"], "AUTOR": "ERROR", 
                            "COMISIONES": "ERROR", "FECHA_INGRESO": "ERROR", "LINK_PDF": str(e) }
            nuevas_iniciativas.append(datos_error)
            
    print(f"✅ PASADA 2 COMPLETA: Se procesaron {len(nuevas_iniciativas)} nuevas iniciativas.")
    return nuevas_iniciativas, nombre_archivo_excel

if __name__ == "__main__":
    driver = webdriver.Firefox(service=FirefoxService(GeckoDriverManager().install()))
    wait = WebDriverWait(driver, 30)
    
    lista_de_iniciativas_a_procesar = []
    
    try:
        if os.path.exists("indice_iniciativas.csv"):
            print("-> Se encontró un índice existente, se usará para la Pasada 2.")
            df_indice = pd.read_csv("indice_iniciativas.csv")
            lista_de_iniciativas_a_procesar = df_indice.to_dict('records')
        else:
            lista_de_iniciativas_a_procesar = pasada_1_crear_indice(driver, wait)
        
        if lista_de_iniciativas_a_procesar:
            nuevas_filas, nombre_excel = pasada_2_procesar_iniciativas(driver, wait, lista_de_iniciativas_a_procesar)
            
            if nuevas_filas:
                print("\n-> Guardando datos en archivo Excel...")
                df_nuevas = pd.DataFrame(nuevas_filas)
                if os.path.exists(nombre_excel):
                    df_existente = pd.read_excel(nombre_excel)
                    df_final = pd.concat([df_existente, df_nuevas], ignore_index=True)
                else:
                    df_final = df_nuevas
                
                df_final.drop_duplicates(subset=['NO_INFOLEJ'], keep='last', inplace=True)
                df_final.to_excel(nombre_excel, index=False, engine='openpyxl')
                print(f"✅ Base de datos guardada. Total de registros: {len(df_final)}")
        else:
            print("-> No hay nuevas iniciativas que procesar.")
            
    except Exception as e:
        print(f"❌ Ocurrió un error fatal en el script: {e}")
    finally:
        print("-> Cerrando el navegador.")
        driver.quit()
        
    print("\n🎉 ¡Proceso completado!")