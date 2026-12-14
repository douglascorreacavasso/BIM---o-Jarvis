# Robustez do Maestro

Campos de resposta inesperados, históricos inválidos e métricas malformadas não devem derrubar uma fala válida. Métricas ausentes são nulas, não zero inventado. Resposta vazia permite a tentativa adicional já prevista; JSON incompleto não é narrado como resposta. Falhas no registro posterior da memória/grafo são sinalizadas no resultado da API, sem perder a resposta. Testes isolados com provedor simulado, integrados ao CI Windows/Linux. O teste físico dos modelos permanece necessário.
