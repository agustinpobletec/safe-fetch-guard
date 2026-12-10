# Security findings register

Findings from the Phase 6 reviews. Descriptions are in Spanish for the maintainer. Severity is the one assigned by the verifier of each finding. Regression tests are searched by name in `packages/ts/test` and `packages/py/tests`.

| Source | What it was | Fixes reviewed by |
| --- | --- | --- |
| R1 | First review: four lenses with a refutation pass (28 findings) | R2 |
| R2 | Second review of the R1 fixes (7 findings) | R3 |
| X | Comparison with the parallel `phase-6-integration` branch (7 findings) | R3 |
| R3 | Third review of `62143bf^..880e8fa` (8 findings) | R4 |
| R4 | Focused review of the R3 fixes (3 findings) | R5, a last pass limited to the head inspection |
| R5 | Last pass on `e622575` (2 findings) | None: these two fixes have regression tests but no independent review |

## R1

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1-01 | medium | Python devolvía respuestas 1xx como resultado final | Saltar respuestas informativas; rechazar 101 | 36b3213 | `test_interim_responses_are_skipped` | — | Corregido |
| R1-02 | medium | La cancelación no se observaba en connect, TLS, envío ni lectura | Sockets no bloqueantes con esperas troceadas | 36b3213 | `test_tls_handshake` | — | Corregido |
| R1-03 | medium | Cabeceras con CR/LF sueltos, obs-fold o NUL aceptadas | Gramática estricta de cabeceras | 36b3213 | `test_strict_field_lines` | — | Corregido |
| R1-04 | medium | El adaptador httpx lanzaba excepciones ajenas tras enviar la petición | Solo SafeFetchError | 85959ca | `test_construction_failures_are_stable_errors` | — | Corregido |
| R1-05 | medium | Espacios finales en valores rechazaban respuestas válidas | Recortar espacio opcional | 36b3213 | `test_optional_whitespace_is_not_part_of_a_value` | — | Corregido |
| R1-06 | medium | El adaptador requests perdía cabeceras repetidas | Combinarlas | 85959ca | `test_repeated_headers_are_combined` | — | Corregido |
| R1-07 | low | Estados mayores de 599 devueltos como éxito | Rango 100-599 | 36b3213 | `test_strict_status_line` | — | Corregido |
| R1-08 | low | Excepciones internas inesperadas escapaban de safe_fetch | Convertirlas en CONNECTION | 1449847 | `test_unexpected_failures_are_wrapped` | — | Corregido |
| R1-09 | low | TypeScript aceptaba un host numérico con dos puntos finales | Rechazar HOST | c1e2f73 | `rejects hosts that still end in a dot` | — | Corregido |
| R1-10 | medium | Python rechaza hosts xn-- que TypeScript acepta | Se mantiene el rechazo (ADR 0012) | fbe3c62 | `test_other_scripts_are_rejected` | — | Divergencia aceptada |
| R1-11 | low | U+0085 rechazado por Python y aceptado por TypeScript | Rechazar en ambos | c1e2f73 | `rejects U+0085 and lone surrogates` | — | Corregido |
| R1-12 | low | Sustitutos UTF-16 sueltos tratados de forma distinta | Rechazar en ambos | c1e2f73 | `rejects U+0085 and lone surrogates` | — | Corregido |
| R1-13 | low | Código de error distinto para host o puerto no analizable | INVALID_URL | c44d3c6 | `test_unparseable_hosts_and_ports_precede_name_checks` | — | Corregido |
| R1-14 | high | safeFetch podía descartar reglas allow/deny del llamante (fail-open) | Copiar la política conservando cada regla | f5a02ac | `safeFetch keeps non-enumerable CIDR rules` | — | Corregido |
| R1-15 | medium | Un cuerpo comprimido cortado colgaba hasta el plazo | RESPONSE_PROTOCOL inmediato | 7136814 | `is a protocol error, not a timeout` | — | Corregido |
| R1-16 | medium | Node descartaba en silencio cabeceras a partir de 2000 | Sin tope de recuento | 7136814 | `headers beyond Node's default count cap are not dropped` | — | Corregido |
| R1-17 | low | Una señal hostil filtraba errores y dejaba el temporizador | Métodos de plataforma; rechazar imitaciones | 2e74380 | `overridden signal members cannot leak errors` | — | Corregido |
| R1-18 | low | validateUrl dejaba escapar errores de políticas Proxy | INVALID_POLICY | f5a02ac | `revoked proxy` | — | Corregido |
| R1-19 | low | Línea de estado inválida reportada como CONNECTION | RESPONSE_PROTOCOL | 7136814 | `is a protocol error` | — | Corregido |
| R1-20 | low | Bytes sobrantes tras un flujo deflate o br aceptados | RESPONSE_ENCODING | 7136814 | `surplus bytes after the stream are rejected` | — | Corregido |
| R1-21 | high | Python devolvía como éxito respuestas truncadas o mal enmarcadas | Analizador HTTP/1.1 propio | 36b3213 | `test_truncated_or_surplus_bodies` | — | Corregido |
| R1-22 | medium | httpx lanzaba UnicodeEncodeError con texto del servidor | Solo SafeFetchError | 85959ca | `test_obs_text_headers` | R1-04 | Corregido |
| R1-23 | medium | Cancelación ignorada con el transporte bloqueado | Sockets no bloqueantes | 36b3213 | `test_response_read` | R1-02 | Corregido |
| R1-24 | medium | 1xx devuelto como respuesta final | Saltar informativas | 36b3213 | `test_interim_responses_are_skipped` | R1-01 | Corregido |
| R1-25 | medium | Sintaxis de cabeceras y estado sin validar | Gramática estricta | 36b3213 | `test_strict_field_lines` | R1-03 | Corregido |
| R1-26 | medium | El decodificador chunked aceptaba entramado inválido | Gramática estricta y límite de trailers | 36b3213 | `test_strict_chunks` | — | Corregido |
| R1-27 | medium | Códigos y decisiones distintos de TypeScript ante cuerpos malos | Alinear precedencia | 0b4166a | `broken framing outranks a bad coding` | — | Corregido |
| R1-28 | low | Python rechazaba respuestas válidas y enviaba otro destino | Alinear y no enviar query vacía | 4fdbd17 | `test_empty_query_is_not_sent` | — | Corregido |

## R2

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R2-01 | medium | HEAD, 204 y 304 con bytes sobrantes aceptados | Rechazar sobrante | 62143bf | `test_surplus_after_a_bodiless_response` | — | Corregido |
| R2-02 | low | Sobrante no visto en el límite de 16384 bytes | Lectura sin espera | 62143bf | `test_surplus_on_the_read_boundary` | — | Corregido |
| R2-03 | medium | Extensiones de chunk mal formadas aceptadas | Gramática de Node | 62143bf | `test_chunk_extensions` | — | Corregido |
| R2-04 | low | Tamaño de chunk >= 2^64 daba RESPONSE_LIMIT | RESPONSE_PROTOCOL | 62143bf | `test_oversized_chunk_size_and_trailer_length` | — | Corregido |
| R2-05 | low | Content-Length en trailers aceptado | RESPONSE_PROTOCOL | 62143bf | `test_oversized_chunk_size_and_trailer_length` | — | Corregido |
| R2-06 | low | Línea vacía previa al estado rechazada | Aceptarla como TypeScript | 62143bf | `test_blank_lines_before_a_status_line` | — | Corregido |
| R2-07 | low | Un abort del llamante se perdía con stopImmediatePropagation | Señal derivada propia | 62143bf | `an earlier listener cannot hide a caller abort` | — | Corregido |

## X

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| X-01 | low | SafeFetchError no se podía serializar ni copiar | __reduce__ | 3dbc8e3 | `test_errors_survive_pickle_and_copy` | — | Corregido |
| X-02 | low | Las direcciones IPv4 mapeadas dependían del formato de CPython | Serialización propia | 3dbc8e3 | `test_addresses_are_written_without_the_dotted_mapped_form` | — | Corregido (3.13+ simulado) |
| X-03 | low | Destino de redirección mal formado daba REDIRECT | Validar sintaxis antes de la degradación | 3dbc8e3 | `test_a_malformed_redirect_target_is_reported_before_the_downgrade` | — | Corregido |
| X-04 | medium | Errores públicos de Python conservaban la excepción original y marcos internos | Relanzar un error nuevo | 791a93a | `test_raw_causes_from_the_exchange_are_dropped` | — | Corregido |
| X-05 | medium | Python aceptaba respuestas 1xx que TypeScript rechaza | Mismas reglas de reutilización de conexión | 791a93a | `test_interim_responses_follow_the_reference_connection_rules` | — | Corregido |
| X-06 | low | Hosts acabados en dos puntos daban otro código | HOST | 791a93a | `test_two_trailing_dots_are_a_host_error_before_url_syntax` | — | Corregido |
| X-07 | low | Dirección rellena de ceros y demasiado larga daba otro código | HOST | 791a93a | `test_a_padded_address_beyond_the_length_limit_is_a_host_error` | — | Corregido |

## R3

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R3-01 | low | TypeScript devolvía el entramado chunked como cuerpo y aceptaba truncados con tabulador o 0xA0 tras chunked | Comparación exacta e inspección de la cabecera cruda | 15fc394 | `a transfer coding the parser does not read as chunked` | — | Corregido |
| R3-02 | low | Location formado por 0xA0 daba otro código en Python | Mismo recorte que la referencia | 18afa2c | `test_response_whitespace_matches_the_reference` | — | Corregido |
| R3-03 | low | Reason y una cabecera hop-by-hop diferían por espacios | Mismo recorte que la referencia | 18afa2c | `test_response_whitespace_matches_the_reference` | — | Corregido |
| R3-04 | low | La URL del llamante seguía accesible en los marcos de la traza | Borrar argumentos antes de relanzar | 18afa2c | `test_public_entry_points` | X-04 | Corregido |
| R3-05 | medium | Las pruebas de redacción no detectaban la retirada de @redacted | Capturar sin descartar la traza; comprobado por mutación | 18afa2c | `test_public_entry_points` | — | Corregido |
| R3-06 | low | La puerta de documentación no compilaba algunos bloques Python | Usar el mismo analizador de bloques | ee2447c | — | — | Corregido (comprobado por mutación, sin prueba en la suite) |
| R3-07 | low | ADR 0012 prometía más de lo que comprobaba la paridad | Comprobar divergencias y rechazos comunes | ee2447c | — | — | Corregido (comprobación en check-parity) |
| R3-08 | low | STATE.md describía como ausente lo ya importado | Actualizar STATE.md | — | — | — | Corregido |

## R4

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R4-01 | high | Una respuesta informativa RTSP o ICE esquivaba la inspección de la cabecera y reabría R3-01 | Rechazar toda línea de estado que no sea HTTP | e622575 | `only HTTP status lines are accepted` | R3-01 | Corregido |
| R4-02 | medium | La inspección acumulaba sin límite el relleno de espacios de la cabecera | Tope de 64 KiB que rechaza | e622575 | `a head padded with whitespace past the raw limit` | — | Corregido |
| R4-03 | low | Un uso incorrecto (TypeError) dejaba la URL en la traza | Borrar argumentos también ante otras excepciones | e622575 | `test_misuse_errors_hold_no_input_either` | R3-04 | Corregido |

## R5

| ID | Severity | Finding | Fix | Commit | Regression test | Duplicate of | State |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R5-01 | medium | Con --insecure-http-parser en el proceso, la inspección se esquivaba (condicional) | Fijar el analizador estricto en cada petición | b5aa6c5 | `a lenient parser enabled for the process` | R4-01 | Corregido |
| R5-02 | low | Miles de cabeceras diminutas dentro del límite de Node se rechazaban | Tope en bruto de 128 KiB | b5aa6c5 | `many tiny headers within the parser` | — | Corregido |

## Totals

55 entries, of which 8 are marked as duplicates, leaving 47 distinct problems. R1-10 is not fixed: it is an accepted, fail-closed divergence.
