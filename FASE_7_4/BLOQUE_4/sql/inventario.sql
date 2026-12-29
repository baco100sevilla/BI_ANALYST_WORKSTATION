SELECT left(Fecha, 7) AS mes,
       sum(Unidades::BIGINT) AS stock,
       count(*) FILTER (WHERE Diferencia::BIGINT <> 0) AS diferencias
FROM FactStock
WHERE Fecha::DATE = last_day(Fecha::DATE)
GROUP BY mes ORDER BY mes
