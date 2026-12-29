SELECT substr(fecha, 1, 7) AS periodo, COUNT(*) AS filas,
       COUNT(importe_centimos) AS importes_medidos,
       SUM(importe_centimos) AS ventas_centimos
FROM ventas
GROUP BY substr(fecha, 1, 7)
ORDER BY periodo;
