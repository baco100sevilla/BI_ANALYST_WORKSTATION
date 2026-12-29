SELECT left(Fecha, 7) AS mes,
       sum(Entradas::DECIMAL(14,2) - Salidas::DECIMAL(14,2)) AS flujo,
       arg_max(Cierre::DECIMAL(14,2), Fecha) AS saldo
FROM FactBancoDia
GROUP BY mes ORDER BY mes
