from babel.dates import format_date
from datetime import date

def extract_general(cursor):

  query = """
    WITH prestaciones_alumnos AS (
      SELECT 
        prestacion_coordi,
        CONCAT(coordi_apellido, ', ', coordi_nombre) as coordi_nombre_apellido,
        COUNT(DISTINCT alumno_id) AS alumnos,
        COUNT(DISTINCT prestacion_id) AS prestaciones,
        COUNT(DISTINCT CASE WHEN prestacion_pa IS NOT NULL THEN prestacion_id END) AS prestaciones_con_pa,
        COUNT(DISTINCT CASE WHEN prestacion_pa IS NULL THEN prestacion_id END) AS prestaciones_sin_pa,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "COMPLETO" THEN prestacion_id END) AS completa,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "PARCIAL" THEN prestacion_id END) AS parcial,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "PACIAL 2 DÍAS" THEN prestacion_id END) AS parcial_2,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "PACIAL 3 DÍAS" THEN prestacion_id END) AS parcial_3,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "PACIAL 4 DÍAS" THEN prestacion_id END) AS parcial_4,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "AL DÍA" THEN prestacion_id END) AS al_dia,
        COUNT(DISTINCT CASE WHEN calcpagopamod_nombre = "POLETTI AT" THEN prestacion_id END) AS poletti_at
      FROM v_prestaciones
      WHERE
        prestacion_estado IN (0, 1)
        AND prestipo_nombre_corto != 'TERAPIAS'
        AND coordi_apellido IS NOT NULL
        AND prestacion_anio IN (2026, 2027)
      GROUP BY coordi_nombre, coordi_apellido
    ),
    -- Informes (solo de la coordinadora asignada)
    informes AS (
        SELECT 
          c.coordi_id,
          COUNT(DISTINCT i.alumnoinforme_id) AS informes
        FROM v_prestaciones p
        JOIN v_coordinadores c
          ON p.prestacion_coordi = c.coordi_id
        JOIN v_informes i
          ON p.alumno_id = i.alumno_id
        JOIN v_users u
          ON u.user_name = i.usuario
        AND u.user_email = c.coordi_mail
        WHERE
          i.alumnoinforme_anio = '2026'
          AND p.prestipo_nombre_corto != 'TERAPIAS'
        GROUP BY c.coordi_id
    ),
    -- Seguimientos (sin depender de informes)
    seguimientos AS (
        SELECT 
          c.coordi_id,
          COUNT(DISTINCT s.segalum_id) AS seguimientos
        FROM v_prestaciones p
        JOIN v_coordinadores c
          ON p.prestacion_coordi = c.coordi_id
        JOIN v_seguimientos s
          ON p.alumno_id = s.segalum_alumno
        JOIN v_users u
          ON u.user_id = s.usuario_carga_id
        AND u.user_email = c.coordi_mail
        WHERE
          p.prestacion_estado IN (0, 1)
          AND p.prestipo_nombre_corto != 'TERAPIAS'
          AND YEAR(segalum_fec_carga) = 2026
        GROUP BY c.coordi_id
    )
    -- Unir todo
    SELECT 
        pa.coordi_nombre_apellido,
        pa.alumnos,
        pa.prestaciones,
        COALESCE(i.informes, 0) AS informes,
        COALESCE(s.seguimientos, 0) AS seguimientos,
        pa.prestaciones_con_pa,
        pa.prestaciones_sin_pa,
        pa.completa,
        pa.parcial,
        pa.parcial_2,
        pa.parcial_3,
        pa.parcial_4,
        pa.al_dia,
        pa.poletti_at
    FROM prestaciones_alumnos pa
    LEFT JOIN informes i
        ON pa.prestacion_coordi = i.coordi_id
    LEFT JOIN seguimientos s
        ON pa.prestacion_coordi = s.coordi_id
    ORDER BY pa.coordi_nombre_apellido;
  """
  cursor.execute(query)
  return cursor.fetchall()

def extract_prest_sin_pa(cursor):
  query = """ 
    SELECT 
      p.prestacion_id,
      CONCAT(p.alumno_apellido, ", ",p.alumno_nombre) as alumno_completo,
      DATE_FORMAT(MAX(a.asignpa_pa_fec_baja), '%d-%m-%Y') AS ultima_fecha_sin_pa,
      DATEDIFF(CURDATE(), COALESCE(MAX(a.asignpa_pa_fec_baja), p.prestacion_fec_pase_activo)) AS dias_sin_pa
    FROM 
      v_prestaciones p
    LEFT JOIN 
      v_asignaciones_pa a 
      ON p.prestacion_id = a.asignpa_prest
    WHERE 
      p.prestipo_nombre_corto != 'TERAPIAS'
      AND p.prestacion_pa IS NULL
      AND p.prestacion_estado = 1
    GROUP BY 
      p.prestacion_id
    HAVING 
      dias_sin_pa > 30
	  ORDER BY dias_sin_pa;
    """
  cursor.execute(query)
  return cursor.fetchall()

def extract_inasist(cursor):
  query = """ 
    SELECT
      p.prestacion_id,
      CONCAT(p.alumno_apellido, ', ', p.alumno_nombre) AS nombre_alumno,
      CONCAT(p.coordi_apellido, ', ', p.coordi_nombre) AS nombre_coordi,
      CONCAT(pa.pa_apellido, ', ', pa.pa_nombre) AS nombre_pa,
      DATE_FORMAT(MAX(ap.asignpa_fec1), '%d/%m/%Y') AS fec_asig,
      COUNT(DISTINCT CASE WHEN (v.presentismo_presente_pa = 0 & v.presentismo_presente_alumno = 1) THEN v.presentismo_id END) AS inasistencias
    FROM v_prestaciones p
      LEFT JOIN v_presentismo_pas v
      ON p.prestacion_id = v.presentismo_prestacion
    JOIN v_pas pa
      ON p.prestacion_pa = pa.pa_id
    JOIN v_asignaciones_pa ap
      ON p.prestacion_id = ap.asignpa_prest
    WHERE p.prestacion_estado = 1
      AND p.prestipo_nombre_corto != 'TERAPIAS'
      AND p.prestacion_coordi IS NOT NULL
    GROUP BY prestacion_id
    ORDER BY nombre_alumno
  """
  cursor.execute(query)
  return cursor.fetchall()

def extract_informes(cursor):
  query = """ 
    SELECT 
      i.usuario,
      i.alumno_id,
      CONCAT(i.alumno_apellido, ', ', i.alumno_nombre) AS nombre_alumno,
      i.alumnoinforme_anio AS seccion,
      DATE_FORMAT(i.fec_carga, '%m/%Y') AS fec_carga_mes,
      DATE_FORMAT(i.fec_carga, '%d/%m/%Y') AS fec_carga,
      i.informecat_nombre
    FROM v_prestaciones p
    JOIN v_informes i
      ON p.prestacion_alumno = i.alumno_id
      AND (
        i.alumnoinforme_anio IN ('2026', '2027')
        OR i.informecat_nombre = 'Informe Inicial - ADMISIÓN'
      )
    WHERE
      p.prestipo_nombre_corto != 'TERAPIAS'
      AND p.prestacion_alumno != 522
      AND p.prestacion_estado IN (0, 1)
      AND p.prestacion_anio IN (2026, 2027)
    GROUP BY i.alumnoinforme_id
      ORDER BY nombre_alumno
    """
  cursor.execute(query)
  return cursor.fetchall()

def extract_informes_detail(cursor):
  query = """ 
    SELECT 
      CONCAT(c.coordi_apellido, ', ', c.coordi_nombre) AS nombre_coordi,
      CONCAT(p.alumno_apellido, ', ', p.alumno_nombre) AS nombre_alumno,
      p.alumno_dni,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe Inicial - ADMISIÓN" THEN i.alumnoinforme_id END) AS inf_admision,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Conformidad de PA" THEN i.alumnoinforme_id END) AS conf_pa,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe social de seguimiento" THEN i.alumnoinforme_id END) AS inf_social,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe Mensual" THEN i.alumnoinforme_id END) AS inf_mensual,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe Diagnóstico" THEN i.alumnoinforme_id END) AS inf_diagnostico,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe Medio" THEN i.alumnoinforme_id END) AS inf_medio,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "PAC" THEN i.alumnoinforme_id END) AS pac,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "OTRO" THEN i.alumnoinforme_id END) AS otro,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "AA" THEN i.alumnoinforme_id END) AS aa,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "PPI / PI" THEN i.alumnoinforme_id END) AS ppi,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe Final" THEN i.alumnoinforme_id END) AS inf_final,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Conformidad familia" THEN i.alumnoinforme_id END) AS conf_familia,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe escolar" THEN i.alumnoinforme_id END) AS inf_escolar,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Informe terapéutico ext." THEN i.alumnoinforme_id END) AS inf_ter_ext,
      COUNT(DISTINCT CASE WHEN i.informecat_nombre = "Plan de trabajo - Coordinacion" THEN i.alumnoinforme_id END) AS plan_coordi
    FROM v_prestaciones p
    JOIN v_coordinadores c
        ON p.prestacion_coordi = c.coordi_id
    LEFT JOIN v_informes i 
        ON p.alumno_id = i.alumno_id 
        AND (
            i.alumnoinforme_anio IN ('2026', '2027')
            OR i.informecat_nombre = "Informe Inicial - ADMISIÓN"
        )
    WHERE
        p.prestipo_nombre_corto != 'TERAPIAS'
        AND p.prestacion_estado IN (0, 1)
        AND p.prestacion_anio IN (2026, 2027)
    GROUP BY p.alumno_id, p.alumno_dni
    ORDER BY nombre_coordi;
    """
  cursor.execute(query)
  return cursor.fetchall()

def extract_seguim(cursor):
  query = """ 
    SELECT 
      usuario_carga_nombre,
      s.segalum_rol_carga,
      s.segalum_prestacion,
      p.prestipo_nombre_corto,
      CONCAT(a.alumno_apellido, ', ', a.alumno_nombre) AS nombre_alumno,
      s.segalum_mesanio,
      DATE_FORMAT(s.segalum_fec_carga, '%d-%m-%Y') AS fec_carga,
      s.segcat_nombre
    FROM
      v_seguimientos s
    LEFT JOIN v_prestaciones p
      ON s.segalum_prestacion = p.prestacion_id
    LEFT JOIN v_alumnos a
      ON s.segalum_alumno = a.alumno_id
    WHERE
      (p.prestacion_estado IN (0, 1) OR p.prestacion_estado IS NULL)
      AND s.segalum_rol_carga IN ('COORDI', 'EQUIPO_TECNICO')
      AND YEAR(s.segalum_fec_carga) = 2026 
      AND (p.prestacion_anio IN (2026, 2027) OR p.prestacion_anio IS NULL)
    ORDER BY usuario_carga_nombre
  """
  cursor.execute(query)
  return cursor.fetchall()

def extract_seguim_mes(cursor):
  query = """ 
    SELECT
	    CONCAT(a.alumno_apellido, ', ', a.alumno_nombre) AS nombre_alumno,
      p.prestacion_id,
      p.prestipo_nombre_corto,
      s.usuario_carga_nombre,
      s.segalum_rol_carga,     
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 1 THEN 1 ELSE 0 END) AS ene,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 2 THEN 1 ELSE 0 END) AS feb,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 3 THEN 1 ELSE 0 END) AS mar,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 4 THEN 1 ELSE 0 END) AS abr,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 5 THEN 1 ELSE 0 END) AS may,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 6 THEN 1 ELSE 0 END) AS jun,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 7 THEN 1 ELSE 0 END) AS jul,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 8 THEN 1 ELSE 0 END) AS ago,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 9 THEN 1 ELSE 0 END) AS sep,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 10 THEN 1 ELSE 0 END) AS oct,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 11 THEN 1 ELSE 0 END) AS nov,
      SUM(CASE WHEN MONTH(s.segalum_fec_carga) = 12 THEN 1 ELSE 0 END) AS dic,
      COUNT(DISTINCT s.segalum_id) AS total_anual
    FROM
      v_seguimientos s
    LEFT JOIN v_prestaciones p
      ON s.segalum_prestacion = p.prestacion_id
    JOIN v_alumnos a
      ON s.segalum_alumno = a.alumno_id
    WHERE
      (p.prestacion_estado IN (0, 1) OR p.prestacion_estado IS NULL)
      AND s.segalum_rol_carga IN ('COORDI', 'EQUIPO_TECNICO')
      AND (p.prestacion_anio IN (2026, 2027) OR p.prestacion_anio IS NULL)
      AND YEAR(s.segalum_fec_carga) = 2026
    GROUP BY
      p.prestacion_id,
      a.alumno_id,
      s.usuario_carga_id,
      s.segalum_rol_carga
    ORDER BY
      nombre_alumno;
    """
  cursor.execute(query)
  return cursor.fetchall()

def extract_prest(cursor):
  query = """ 
    SELECT 
      prestacion_id, 
      CONCAT(alumno_apellido, ", ",alumno_nombre), 
      DATE_FORMAT(prestacion_fec_aut_OS, '%d-%m%-%Y') as fec_act
    FROM
      v_prestaciones
    WHERE 
      prestacion_estado = 1
      AND prestipo_nombre_corto != "TERAPIAS"
      AND prestacion_fec_aut_OS >= CURDATE() - INTERVAL 14 DAY
    ORDER BY prestacion_fec_aut_OS ASC;
  """
  cursor.execute(query)
  return cursor.fetchall()

def extract_altas_bajas(cursor):
  query = """ 
    SELECT 
    anio,
    mes,
    SUM(altas) AS total_altas,
    SUM(bajas) AS total_bajas
    FROM (
        -- Altas
        SELECT 
            YEAR(asignpa_pa_fec_alta) AS anio,
            MONTH(asignpa_pa_fec_alta) AS mes,
            1 AS altas,
            0 AS bajas
        FROM v_asignaciones_pa
        WHERE YEAR(asignpa_pa_fec_alta) IN (2026, 2025)

        UNION ALL

        -- Bajas
        SELECT 
            YEAR(asignpa_pa_fec_baja) AS anio,
            MONTH(asignpa_pa_fec_baja) AS mes,
            0 AS altas,
            1 AS bajas
        FROM v_asignaciones_pa
        WHERE YEAR(asignpa_pa_fec_baja) IN (2026, 2025)
    ) t
    GROUP BY anio, mes
    ORDER BY anio, mes;
    """
  cursor.execute(query)
  rows = cursor.fetchall()

  # Transformar el número de mes en nombre en español
  result = []
  for anio, mes, total_altas, total_bajas in rows:
      fecha = date(anio, mes, 1)
      nombre_mes = format_date(fecha, "MMMM", locale='es').capitalize()   
      result.append([anio, nombre_mes, total_altas, total_bajas])

  return result
