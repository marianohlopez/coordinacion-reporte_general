from openpyxl import Workbook
from openpyxl.styles import Font
from datetime import datetime
import os
from dotenv import load_dotenv
import yagmail

load_dotenv()

MAIL_AUTOR = os.getenv("MAIL_AUTOR")
APP_GMAIL_PASS = os.getenv("APP_GMAIL_PASS")
MAIL_DESTINATARIOS = os.getenv("MAIL_DESTINATARIOS")

today = datetime.now()

def export_excel(data_resumen, data_sin_pa, inasistencias, data_informes, data_informes_details, data_seguim, 
                 data_seguim_mes, data_prest, data_alt_baj):
    wb = Workbook()
    ws = wb.active
    ws.title = "Resumen general"

    headers_resumen = ["NOMBRE", "ALUMNOS", "PRESTACIONES", "INFORMES", "SEGUIMIENTOS", "PREST. CON PA", 
                       "PREST. SIN PA", "COMPLETO", "PARCIAL", "P. 2 DÍAS", "P. 3 DÍAS", "P. 4 DÍAS", 
                       "AL DÍA", "POLETTI AT"]
    ws.append(headers_resumen)

    for cell in ws[1]:
        cell.font = Font(bold=True)

    for row in data_resumen:
        ws.append(row)

    # Segunda hoja (Prest. sin pa por mas de 30 días)
    ws2 = wb.create_sheet(title="Sin PA por más de 30 días")

    headers_sin_pa = ["PRESTACION ID", "ALUMNO", "FEC. DE ÚLTIMA BAJA", "DÍAS SIN PA"]
    
    ws2.append(headers_sin_pa)

    for cell in ws2[1]:
      cell.font = Font(bold=True)

    for row in data_sin_pa:
        ws2.append(row)

    # Tercer hoja (Inasistencias)
    ws3 = wb.create_sheet(title="Inasistencias")

    headers_inasist = ["PRESTACION ID", "ALUMNO", "COORDINADORA", "PA_NOMBRE", "FECHA_ASIGNACION",
                       "INASISTENCIAS"]
    
    ws3.append(headers_inasist)

    for cell in ws3[1]:
      cell.font = Font(bold=True)

    for row in inasistencias:
        ws3.append(row)

    # Cuarta hoja (informes)
    ws4 = wb.create_sheet(title="Informes")

    headers_informes = ["USUARIO DE CARGA", "ALUMNO ID", "ALUMNO", "SECCION", "MES",
                        "FECHA DE CARGA", "CATEG. INFORME"]
    
    ws4.append(headers_informes)

    for cell in ws4[1]:
      cell.font = Font(bold=True)

    for row in data_informes:
        ws4.append(row)

    # Quinta hoja (informes_Detalles)
    ws5 = wb.create_sheet(title="Detalle de informes")

    headers_informes_details = ["COORDINADORA", "ALUMNO", "DNI ALUMNO", "INF. ADMISIÓN", "CONF. PA", "INF_SOCIAL",
                        "INF. MENSUAL", "INF. DIAGNÓSTICO", "INF. MEDIO", "PAC", "OTRO", "AA", "PPI", 
                        "INF. FINAL", "CONF. FLIA.", "INF. ESCOLAR", "INF. TER. EXT.", 
                        "PLAN TRAB. COORD."]
    
    ws5.append(headers_informes_details)

    for cell in ws5[1]:
      cell.font = Font(bold=True)

    for row in data_informes_details:
        ws5.append(row)

    # Sexta hoja (seguimientos_detalle)
    ws6 = wb.create_sheet(title="Detalle de seguimientos")

    headers_seguimientos = ["USUARIO DE CARGA", "ROL", "PRESTACION ID", "TIPO", "ALUMNO", 
                            "MES", "FECHA DE CARGA", "CATEG. SEGUIMIENTO"]
    
    ws6.append(headers_seguimientos)

    for cell in ws6[1]:
      cell.font = Font(bold=True)

    for row in data_seguim:
      ws6.append(row)

    # Septima hoja (seguimientos_mes)
    ws7 = wb.create_sheet(title="Seguimientos por mes")

    headers_seguimientos_mes = ["ALUMNO", "PRESTACION ID", "TIPO", "USUARIO DE CARGA", "ROL", "ENE", 
                                "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", 
                                "NOV", "DIC", "TOTAL ANUAL"]
    
    ws6.append(headers_seguimientos_mes)

    for cell in ws7[1]:
      cell.font = Font(bold=True)

    for row in data_seguim_mes:
      ws7.append(row)

    # Octava hoja (Ultimas prest. activadas)
    ws8 = wb.create_sheet(title="Últimas prest. activadas")

    headers_prest = ["PRESTACION ID", "ALUMNO", "FECHA DE ACT."]
    
    ws8.append(headers_prest)

    for cell in ws8[1]:
      cell.font = Font(bold=True)

    for row in data_prest:
      ws8.append(row)

    # Novena hoja (Asignaciones y bajas)
    ws9 = wb.create_sheet(title="Asignaciones y bajas")

    headers_altas_bajas = ["AÑO", "MES", "ALTAS", "BAJAS"]
    
    ws9.append(headers_altas_bajas)

    for cell in ws9[1]:
      cell.font = Font(bold=True)

    for row in data_alt_baj:
      ws9.append(row)
        
    nombre_archivo = f"reporte_coordinacion_{today.strftime('%Y-%m-%d')}.xlsx"
    wb.save(nombre_archivo)
    print(f"Archivo Excel generado: {nombre_archivo}")
    return nombre_archivo

def enviar_correo(nombre_archivo):
    try:
        destinatarios = [correo.strip() for correo in MAIL_DESTINATARIOS.split(",")]
        yag = yagmail.SMTP(MAIL_AUTOR, APP_GMAIL_PASS)
        yag.send(
            to=destinatarios,
            subject="Reporte general de Coordinación",
            contents= """Buenos días, se adjunta el reporte del área de Coordinación.
              \nSaludos,\nMariano López - Ailes Inclusión.""",
            attachments=nombre_archivo
        )
        print("Correo enviado correctamente.")
    except Exception as e:
        print("Error al enviar el correo:", e)




