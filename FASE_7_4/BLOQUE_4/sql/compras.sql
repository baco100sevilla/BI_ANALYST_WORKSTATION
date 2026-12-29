SELECT left(Fecha, 7) AS mes,
       sum(Base::DECIMAL(14,2)) AS compras
FROM FactFacturacion
WHERE Sentido = 'RECIBIDA'
GROUP BY mes ORDER BY mes
