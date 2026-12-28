from extract import (extract_general, extract_informes, extract_informes_detail, extract_seguim, 
                     extract_seguim_mes, extract_prest, extract_prest_sin_pa, extract_altas_bajas,
                     extract_inasist)
from transform import export_excel, enviar_correo
from db import connect_db, register_report

def main():
    
  conn = connect_db()
  cursor = conn.cursor()
  general_data = extract_general(cursor)
  prest_sin_pa = extract_prest_sin_pa(cursor)
  prest_inasis = extract_inasist(cursor)
  informes_data = extract_informes(cursor)
  informes_detail_data = extract_informes_detail(cursor)
  seguim_data = extract_seguim(cursor)
  seguim_mes_data = extract_seguim_mes(cursor)
  prest_data = extract_prest(cursor)
  altas_bajas = extract_altas_bajas(cursor)
  archivo_excel = export_excel(general_data, prest_sin_pa, prest_inasis, informes_data, informes_detail_data, 
                                seguim_data, seguim_mes_data, prest_data, altas_bajas)
  enviar_correo(archivo_excel)

  register_report(len(general_data) + len(prest_sin_pa) + len(prest_inasis) + len(informes_data) + len(informes_detail_data) 
                  + len(seguim_data) + len(seguim_mes_data) + len(prest_data) + len(altas_bajas))

if __name__ == "__main__":
  main()