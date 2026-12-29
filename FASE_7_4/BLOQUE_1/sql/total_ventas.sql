SELECT COUNT(*) AS filas, COUNT(importe_centimos) AS importes_medidos,
       SUM(importe_centimos) AS ventas_centimos
FROM ventas;
