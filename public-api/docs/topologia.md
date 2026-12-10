# Topología: cómo llega una petición al pod y cuál es la IP real

El límite de solicitudes es por IP y los logs registran la IP del cliente. Las dos cosas dependen de que uvicorn
sepa qué proxies son de confianza. Este documento describe la cadena y qué hay que configurar.

> **Pendiente de Infra:** los datos marcados con ⚠️ los tiene que confirmar Infra antes de desplegar.

## La cadena

```
Internet → WAF → ALB (termina TLS) → [ingress controller, si existe] ⚠️ → Service de Kubernetes → pod (uvicorn)
```

- **WAF:** filtra antes del ALB. Conviene una regla rate-based como primera barrera ⚠️.
- **ALB:** termina TLS (1.2 o superior) y agrega `X-Forwarded-For` (la IP del cliente) y `X-Forwarded-Proto`
  (`https`). Su idle timeout tiene que ser **mayor que 20 s**, el tope por petición de la API ⚠️.
- **Ingress controller** (por ejemplo, ingress-nginx), si existe ⚠️: es otro proxy. Por defecto agrega la IP del
  ALB al final de `X-Forwarded-For`; si está configurado para reescribir el header (en ingress-nginx,
  `use-forwarded-headers: "false"` y sin `compute-full-forwarded-for`), la IP del cliente se pierde y hay que
  ajustarlo para que confíe en el ALB y conserve el header.
- **Service → pod:** no agrega headers.

## Qué va en `FORWARDED_ALLOW_IPS`

Uvicorn corre con `--proxy-headers` y lee `FORWARDED_ALLOW_IPS` del entorno: la lista de IPs o CIDR de los
proxies en los que confía. De `X-Forwarded-For` toma, de derecha a izquierda, la primera IP que **no** es de
confianza: esa es la del cliente.

- Va **solo el proxy que se conecta directo al pod**: el ingress controller si existe; si no, el ALB. Por CIDR
  (las subredes donde corren) ⚠️.
- **Nunca `*`:** cualquiera podría mandar `X-Forwarded-For: 1.2.3.4` y cambiar su IP para saltarse el límite.
- **Un CIDR demasiado amplio** tiene el mismo problema. **Uno que no incluya al proxy** hace que todos los
  clientes compartan la IP del proxy, y el límite se agota para todos a la vez.
- Si hay ingress y ALB, y el ingress conserva el `X-Forwarded-For` del ALB, también van las subredes del ALB, para
  que uvicorn salte las dos IPs de proxy y llegue a la del cliente.

`X-Forwarded-Proto` se lee con la misma regla: solo desde un proxy de confianza. Con `FORCE_HTTPS=true` (por
defecto), una petición que no llegó por HTTPS responde 400, salvo `/health` y `/ready`, que el kubelet llama por
HTTP.

## Cómo verificarlo

En local, con uvicorn real y `FORWARDED_ALLOW_IPS=127.0.0.1`:

- Desde una IP que no es de confianza, `X-Forwarded-For: 1.2.3.4` se ignora: el access log y el límite usan la
  IP real.
- Desde `127.0.0.1` como proxy, con `X-Forwarded-For: 6.6.6.6, 203.0.113.7`, se toma `203.0.113.7`.

En cert, después del despliegue: el campo `client_ip` del access log tiene que mostrar la IP pública de quien
llama, no la del ALB ni la del ingress.

## Pendientes de Infra

- [ ] ⚠️ Confirmar si hay ingress controller entre el ALB y el Service, y cómo trata `X-Forwarded-For`.
- [ ] ⚠️ CIDR del proxy que se conecta al pod, para `FORWARDED_ALLOW_IPS`.
- [ ] ⚠️ Idle timeout del ALB mayor que 20 s y menor que 65 s (el keep-alive de uvicorn, en el `Dockerfile`): si
      el ALB espera más que uvicorn, reutiliza conexiones ya cerradas y responde 502.
- [ ] ⚠️ `terminationGracePeriodSeconds` de 30 s o más (uvicorn espera hasta 25 s a las solicitudes en curso), y un
      `preStop` de unos segundos para que el ALB saque el pod antes del SIGTERM.
- [ ] ⚠️ Regla rate-based en el WAF.
- [ ] ⚠️ Que el dominio público enrute solo a `cpat-public-api` (incluidos `/docs`, `/redoc` y
      `/openapi.json`), nunca al backend.
- [ ] ⚠️ `PUBLIC_API_RATE_LIMIT_STORAGE_URI` apuntando a Redis: con varios pods, el contador en memoria no es
      compartido (la API no arranca con memoria fuera de local/test).
