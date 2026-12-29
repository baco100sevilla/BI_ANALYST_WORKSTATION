SELECT v.cliente_id, COUNT(*) AS ventas_huerfanas
FROM ventas AS v
LEFT JOIN clientes AS c ON c.cliente_id = v.cliente_id
WHERE v.cliente_id IS NOT NULL AND c.cliente_id IS NULL
GROUP BY v.cliente_id
ORDER BY v.cliente_id;
