WITH comparacion AS (
    SELECT r.periodo, r.ventas_centimos AS referencia_centimos,
           COUNT(v.venta_id) AS filas,
           COUNT(v.importe_centimos) AS importes_medidos,
           SUM(v.importe_centimos) AS ventas_centimos
    FROM referencia_kpi AS r
    LEFT JOIN ventas AS v ON v.fecha >= r.periodo || '-01'
                         AND v.fecha <= r.periodo || '-31'
    GROUP BY r.periodo, r.ventas_centimos
)
SELECT periodo, filas, importes_medidos, ventas_centimos, referencia_centimos,
       CASE WHEN filas > 0 AND filas = importes_medidos
            THEN ventas_centimos - referencia_centimos END AS diferencia_centimos,
       CASE WHEN filas = 0 THEN 'sin_datos'
            WHEN filas <> importes_medidos THEN 'incompleto'
            WHEN ventas_centimos = referencia_centimos THEN 'conciliado'
            ELSE 'descuadre' END AS estado
FROM comparacion;
