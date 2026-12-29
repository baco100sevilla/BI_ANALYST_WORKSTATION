SELECT left(Fecha, 7) AS mes,
       sum(Base::DECIMAL(14,2)) AS ventas,
       sum(Base::DECIMAL(14,2) - Coste::DECIMAL(14,2)) AS margen
FROM FactVentas
GROUP BY mes ORDER BY mes
