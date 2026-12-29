SELECT 'venta_id' AS columna, COUNT(*) - COUNT(venta_id) AS nulos FROM ventas
UNION ALL
SELECT 'fecha', COUNT(*) - COUNT(fecha) FROM ventas
UNION ALL
SELECT 'cliente_id', COUNT(*) - COUNT(cliente_id) FROM ventas
UNION ALL
SELECT 'importe_centimos', COUNT(*) - COUNT(importe_centimos) FROM ventas;
