# Criterios del árbol de decisión (CRITERIOS.md)

Generado por `generar_criterios_md.py` desde `criterios.json`. No editar a mano.

## Advertencias

- Las fuentes son **T2** (Quijano-Roy et al. 2012, Tabla 2, revisada por pares) y **TC** (resumen secundario hecho por el equipo, no una fuente primaria).
- **Ninguna regla está validada clínicamente.** Son reglas de concordancia con la literatura citada, sin validación en pacientes.
- **TPM3 no tiene criterios** en ninguna fuente. Siempre aparece en «sin criterios suficientes en las fuentes».
- Las citas son literales y las comprueba `verificar_citas.py`. Cuando una cita está partida en varias líneas del `.txt`, se cita el fragmento de una línea.

## Fuentes

- **T2**: Quijano-Roy et al., Neuromuscular Disorders 22 (2012) S68-S84, Tabla 2 (T2, `Tabla2_WB-MRI.md`). Ruta: `Tabla2_WB-MRI.md`.
- **TC**: resumen secundario del equipo (TC, `experimentos/EXP02_matriz_patrones/fuentes/tabla_comparativa_RM.txt`). Ruta: `experimentos/EXP02_matriz_patrones/fuentes/tabla_comparativa_RM.txt`.

Tipos de criterio: P: patognomónico o de alta especificidad; D: discriminante; S: soporte; X: exclusión (se cumple cuando se observa lo que la fuente niega).

## Candidatas

| Id | Gen | Nombre | Origen |
|---|---|---|---|
| COL6_clasico | COL6 | COL6 clásico | nucleo |
| COL6_temprano | COL6 | COL6 fases tempranas | nucleo |
| DMD | DMD | DMD | nucleo |
| LAMA2 | LAMA2 | LAMA2-CMD / LGMDR23 | nucleo |
| LMNA_EDMD | LMNA | LMNA EDMD | nucleo |
| LMNA_LCMD | LMNA | LMNA L-CMD | nucleo |
| RYR1_tipico | RYR1 | RYR1 típico | nucleo |
| RYR1_atipico | RYR1 | RYR1 atípico | nucleo |
| SMA | SMA | SMA (tipos II/III) | nucleo |
| TK2 | TK2 | TK2 | nucleo |
| TPM3 | TPM3 | TPM3 | nucleo |
| TTN | TTN | TTN | nucleo |
| SEPN1 | SEPN1 | SEPN1 | distractor_tabla2 |
| DNM2 | DNM2 | DNM2 | distractor_tabla2 |
| TPM2 | TPM2 | TPM2 | distractor_tabla2 |
| GAA | GAA | GAA | distractor_tabla2 |

`distractor_tabla2`: candidata de Tabla 2 que no está entre los 9 pacientes; se evalúa para no forzar un conjunto cerrado.

## Criterios

| Id | Nodo | Tipo | Descripción | Condición (JSON compacto) | A favor | En contra | Fuente(s) y cita(s) literal(es) | Confianza |
|---|---|---|---|---|---|---|---|---|
| C01 | N1 | P | Signo borde hiperintenso sóleo/gemelos con TA conservado | `{"op":"all","args":[{"op":"signo","s":"borde_sol_gemelos"},{"op":"conservado","m":"TA"}]}` | COL6_clasico | - | T2: «Borde hiperintenso entre sóleo y MG-LG»<br>TC: «gemelos (borde» | media |
| C02 | N1 | P | Signo target en RF | `{"op":"signo","s":"target_RF"}` | COL6_clasico | - | T2: «RF (sombra vertical)»<br>TC: «COL6: signo target / sandwich en RF» | media |
| C03 | N1 | P | VL con afectación periférica y centro respetado | `{"op":"signo","s":"VL_periferico_centro_respetado"}` | COL6_clasico | - | T2: «VL (banda en «rollo de bizcocho»)»<br>TC: «Centro del VL;»<br>TC: «(VL) periférico;» | alta |
| C04 | N1 | P | Signo hipertrofia de aductor largo | `{"op":"signo","s":"AL_hipertrofia"}` | SMA | - | T2: «AL (hipertrofia)»<br>T2: «Aductor largo aumentado de tamaño» | media |
| C05 | N1 | P | Signo trefoil, o AM afectado con SART, GRAC y AL conservados y AM > RF | `{"op":"any","args":[{"op":"signo","s":"trefoil"},{"op":"all","args":[{"op":"afectado","m":"AM"},{"op":"conservado","m":"SART"},{"op":"conservado","m":"GRAC"},{"op":"conservado","m":"AL"},{"op":"mayor","a":"AM","b":"RF"}]}]}` | DMD | - | TC: «Aductor mayor»<br>TC: «primero; después»<br>TC: «Sartorio, gracilis,»<br>TC: «Patrón trefoil» | media |
| C06 | N1 | P | SART afectado con RF, AL y GRAC conservados | `{"op":"all","args":[{"op":"afectado","m":"SART"},{"op":"conservado","m":"RF"},{"op":"conservado","m":"AL"},{"op":"conservado","m":"GRAC"}]}` | SEPN1 | COL6_clasico, COL6_temprano, LMNA_EDMD, SMA | T2: «Sartorius > GA, SM, BF, posible VL» | media |
| C07 | N2 | D | RF, AL y GRAC conservados y al menos uno de VL, VM o AM afectado | `{"op":"all","args":[{"op":"conservado","m":"RF"},{"op":"conservado","m":"AL"},{"op":"conservado","m":"GRAC"},{"op":"any","args":[{"op":"afectado","m":"VL"},{"op":"afectado","m":"VM"},{"op":"afectado","m":"AM"}]}]}` | RYR1_tipico, SEPN1 | DMD, COL6_clasico | T2: «VL, VM, GA, SM (ST/sartorius variable)»<br>TC: «Diferencian de DMD y COL6 (RF afectado)» | media-alta |
| C08 | N4 | D | SOL afectado con TA, PL y LG conservados | `{"op":"all","args":[{"op":"afectado","m":"SOL"},{"op":"conservado","m":"TA"},{"op":"conservado","m":"PL"},{"op":"conservado","m":"LG"}]}` | RYR1_tipico | DNM2, TPM2 | T2: «Sóleo, TP, flex digit.»<br>T2: «**SPARED:** TA, peroneo, MG, LG» | media |
| C09 | N4 | D | MG > LG y SOL afectado con TA conservado | `{"op":"all","args":[{"op":"mayor","a":"MG","b":"LG"},{"op":"afectado","m":"SOL"},{"op":"conservado","m":"TA"}]}` | LMNA_EDMD | TK2 | T2: «MG > LG, sóleo»<br>T2: «**SPARED:** TA, TP» | media |
| C10 | N3 | S | (VL, VM o VI) afectado y AM afectado, con GRAC y SART conservados | `{"op":"all","args":[{"op":"any","args":[{"op":"afectado","m":"VL"},{"op":"afectado","m":"VM"},{"op":"afectado","m":"VI"}]},{"op":"afectado","m":"AM"},{"op":"conservado","m":"GRAC"},{"op":"conservado","m":"SART"}]}` | LMNA_EDMD | - | T2: «Vastos, GA > RF, isquiotibiales»<br>T2: «**SPARED:** gracilis, sartorius» | media |
| C11 | N3 | D | GRAC y SART conservados, (RF, VL, VM o VI) afectado y AM afectado | `{"op":"all","args":[{"op":"conservado","m":"GRAC"},{"op":"conservado","m":"SART"},{"op":"any","args":[{"op":"afectado","m":"RF"},{"op":"afectado","m":"VL"},{"op":"afectado","m":"VM"},{"op":"afectado","m":"VI"}]},{"op":"afectado","m":"AM"}]}` | SMA | SEPN1 | T2: «GA, cuádriceps»<br>T2: «**SPARED:** gracilis, ST, sartorius» | baja-media |
| C12 | N4 | D | SOL o FDL afectado con MG, LG y TA conservados | `{"op":"all","args":[{"op":"any","args":[{"op":"afectado","m":"SOL"},{"op":"afectado","m":"FDL"}]},{"op":"conservado","m":"MG"},{"op":"conservado","m":"LG"},{"op":"conservado","m":"TA"}]}` | SMA | LMNA_EDMD, TK2 | T2: «Sóleo, flexor digit.» | media |
| C13 | N3 | S | AM afectado y AM de grado mayor o igual que todos los cuádriceps evaluables | `{"op":"all","args":[{"op":"afectado","m":"AM"},{"op":"mayor_igual_todos","a":"AM","bs":["RF","VL","VM","VI"]}]}` | DMD | - | TC: «Aductor mayor»<br>TC: «primero; después» | media |
| C14 | N4 | S | TA conservado con SOL afectado (MG excluido por conflicto RYR1-MG; LG excluido porque RYR1 lo conserva) | `{"op":"all","args":[{"op":"conservado","m":"TA"},{"op":"afectado","m":"SOL"}]}` | COL6_clasico, RYR1_tipico, LMNA_EDMD, SMA | - | T2: «MG > LG, sóleo»<br>T2: «**SPARED:** TA, peroneo, MG, LG» | media |
| C15a | N5 | D | GMED mayor que GMAX | `{"op":"mayor","a":"GMED","b":"GMAX"}` | LAMA2, SMA, LMNA_LCMD | COL6_clasico, SEPN1 | TC: «menor y medio >»<br>T2: «Glu med, m > GluM»<br>T2: «Glu med, m > M» | media |
| C15b | N5 | D | GMAX mayor que GMED | `{"op":"mayor","a":"GMAX","b":"GMED"}` | COL6_clasico, SEPN1 | LAMA2, SMA, LMNA_LCMD | T2: «Glu M > Glu med»<br>T2: «3<br>* Glu M» | media |
| C15b_TK2 | N5 | S | GMAX mayor que GMED (variante de tipo S solo para TK2) | `{"op":"mayor","a":"GMAX","b":"GMED"}` | TK2 | - | TC: «Glúteo mayor,» | baja |
| C16 | N3 | S | RF, VL, VM y VI afectados con SART, GRAC y ST conservados | `{"op":"all","args":[{"op":"afectado","m":"RF"},{"op":"afectado","m":"VL"},{"op":"afectado","m":"VM"},{"op":"afectado","m":"VI"},{"op":"conservado","m":"SART"},{"op":"conservado","m":"GRAC"},{"op":"conservado","m":"ST"}]}` | LAMA2 | - | TC: «Sartorio, gracilis,»<br>TC: «semitendinoso»<br>TC: «cuádriceps» | media-baja |
| C17 | N3 | S | GMAX, VL, AM y SOL afectados con GRAC y SART conservados | `{"op":"all","args":[{"op":"afectado","m":"GMAX"},{"op":"afectado","m":"VL"},{"op":"afectado","m":"AM"},{"op":"afectado","m":"SOL"},{"op":"conservado","m":"GRAC"},{"op":"conservado","m":"SART"}]}` | TTN | - | TC: «Glúteos, VL,»<br>TC: «Gracilis, sartorio» | baja |
| C18 | N4 | S | LG mayor que MG y VL afectado | `{"op":"all","args":[{"op":"mayor","a":"LG","b":"MG"},{"op":"afectado","m":"VL"}]}` | TK2 | LMNA_EDMD, DNM2 | TC: «VL periférico,»<br>TC: «cabeza lateral del»<br>T2: «MG > LG, sóleo»<br>T2: «* MG > LG» | baja |
| C19 | N2 | X | RF afectado con grado al menos 3 | `{"op":"afectado","m":"RF","min":3}` | COL6_clasico, DMD | RYR1_tipico, SEPN1, COL6_temprano, LMNA_LCMD | T2: «**SPARED:** RF, AL, gracilis»<br>T2: «**SPARED:** RF, AL, sartorius, gracilis»<br>T2: «**SPARED:** RF, sartorius, gracilis»<br>TC: «Diferencian de DMD y COL6 (RF afectado)» | media-alta |
| C20 | N2 | X | GRAC afectado con grado al menos 3 | `{"op":"afectado","m":"GRAC","min":3}` | - | COL6_clasico, DMD, LAMA2, LMNA_EDMD, RYR1_tipico, SEPN1, SMA, TTN, DNM2 | TC: «RF, AL y gracilis»<br>TC: «sartorio, gracilis,»<br>T2: «**SPARED:** gracilis, sartorius»<br>T2: «**SPARED:** sartorius, gracilis» | media |
| C21 | N2 | X | SART afectado con grado al menos 2 | `{"op":"afectado","m":"SART"}` | SEPN1, RYR1_atipico | COL6_clasico, DMD, LAMA2, LMNA_EDMD, SMA, TTN, DNM2 | T2: «* Sartorius, ST»<br>T2: «**SPARED:** sartorius, gracilis»<br>T2: «**SPARED:** gracilis, sartorius»<br>T2: «**SPARED:** gracilis, ST, sartorius» | media |
| C22 | N6 | S | Gradiente regional pierna mayor que muslo | `{"op":"region_mayor","mayor":"pierna","menor":"muslo"}` | DNM2, TPM2, RYR1_atipico, LMNA_LCMD | SEPN1, LMNA_EDMD, GAA, LAMA2 | T2: «2/3<br>* SM > ST > VI > VL»<br>T2: «4<br>* Sóleo, TA, peroneo»<br>T2: «1/2<br>* Sartorius, ST»<br>T2: «2/3<br>* Peroneo > TA, TP»<br>T2: «3<br>* Sartorius > GA»<br>TC: «proximal en» | baja |
| C23 | N3 | S | SM mayor que ST, con SART y GRAC conservados y MG mayor que LG | `{"op":"all","args":[{"op":"mayor","a":"SM","b":"ST"},{"op":"conservado","m":"SART"},{"op":"conservado","m":"GRAC"},{"op":"mayor","a":"MG","b":"LG"}]}` | DNM2 | - | T2: «SM > ST > VI > VL»<br>T2: «* MG > LG» | media |
| C24 | N2 | D | TA afectado con grado al menos 2 | `{"op":"afectado","m":"TA"}` | DNM2, RYR1_atipico | COL6_clasico, LMNA_EDMD, RYR1_tipico, SMA | T2: «Sóleo, TA, peroneo»<br>T2: «Peroneo > TA, TP»<br>T2: «**SPARED:** TA, TP»<br>T2: «**SPARED:** TA, peroneo, MG, LG» | media |
| C25 | N4 | S | PL y SOL afectados con RF de grado 2 o menos | `{"op":"all","args":[{"op":"afectado","m":"PL"},{"op":"afectado","m":"SOL"},{"op":"not","arg":{"op":"afectado","m":"RF","min":3}}]}` | TPM2 | - | T2: «Ext digit., sóleo, peroneo»<br>T2: «RF, otros variable» | baja |
| C26 | N2 | D | AL afectado con grado al menos 2 y sin signo AL_hipertrofia | `{"op":"all","args":[{"op":"afectado","m":"AL"},{"op":"not","arg":{"op":"signo","s":"AL_hipertrofia"}}]}` | GAA | COL6_clasico, DMD, RYR1_tipico, SEPN1 | T2: «GA, AL, BF, SM»<br>TC: «aductor largo;»<br>T2: «**SPARED:** RF, AL, gracilis» | media |

## Notas de revisión

- **C01**: Opus: media (solo PDF + T2 indirecta). La cita TC de Opus 'gemelos (borde con sóleo)' está partida en varias líneas del .txt; se cita solo 'gemelos (borde'. 'SPARED: TA' de T2 no se cita aparte.
- **C02**: Opus: media (solo PDF + T2 indirecta). La cita TC viene de la línea 133 del .txt.
- **C03**: Opus: alta (Bethlem). La cita TC 'Vasto lateral (VL) periférico' está partida en líneas del .txt; se citan los fragmentos de una línea.
- **C05**: Opus: media; alta solo para 2-9 años (TC). La edad no entra en la condición: el árbol solo la usa como aviso. DMD no está en T2, así que toda la cita es de TC.
- **C06**: La celda T2 tiene 'SPARED: RF, AL, gracilis' en la línea siguiente; la cita recoge solo la parte afectada.
- **C07**: RYR1 mapeado a RYR1_tipico porque la celda T2 citada es la fila típica. GA = AM. La parte 'RF afectado' de la cita TC es la contradicción, no la condición.
- **C08**: MG no está en la condición por el conflicto RYR1-MG (TC dice gemelo medial, T2 dice MG conservado). 'peroneo' de T2 se traduce como PL: es una duda de mapeo, confirmar.
- **C09**: La cita TC de Opus 'MG > LG' (l.122) está partida entre líneas del .txt y no se usa. La contradicción en TK2 no tiene cita propia en la tabla de Opus.
- **C11**: ST se excluye de la condición por el conflicto SMA-ST (EXP02), tal como indica Opus. Cita de SMN1 muslo.
- **C12**: La cita T2 dice 'flexor digit.'; se mapea a FDL (sigla de la lista). Duda de mapeo, confirmar.
- **C13**: Cuádriceps = RF, VL, VM, VI. Cita de TC (DMD no está en T2).
- **C14**: Opus: poco específico. Opus no asigna nodo a C14 en su orden de nodos; se asigna N4 (pierna) por contenido. Duda de nodo, confirmar. COL6 mapeado a COL6_clasico. Corregido tras test 15: se retira MG (conflicto RYR1-MG) y LG (T2 lo da conservado en RYR1).
- **C15a**: La cita TC de LAMA2 'glúteo menor y medio > mayor' está partida en líneas del .txt; se cita el fragmento de una línea. LAMA2 solo tiene cita en TC.
- **C15b**: Por instrucción, TK2 se quita de a_favor y pasa al criterio C15b_TK2 (tipo S). Para COL6 y SEPN1 el tipo es D. Confianza de Opus: media.
- **C15b_TK2**: Criterio añadido: misma condición que C15b, tipo S, solo para TK2. en_contra vacío a propósito para no duplicar las contradicciones de C15b. Opus: baja para TK2.
- **C16**: Opus cita 'grasa difusa en cuádriceps' partida en líneas del .txt; se citan fragmentos de una línea. Solo TC.
- **C17**: Solo TC (pies truncados, baja).
- **C18**: Las citas T2 de MG > LG respaldan las contradicciones en LMNA_EDMD y DNM2, no la condición a favor de TK2.
- **C19**: Tipo X con a_favor en COL6_clasico y DMD, tal como indica la tabla de Opus. Las citas SPARED son de RYR1/SEPN1 (muslo), COL6 temprano y LMNA L-CMD.
- **C20**: La fila COL6 de T2 no menciona gracilis en muslo (solo la fase temprana), así que la conservación de COL6 viene de TC. COL6 mapeado a COL6_clasico.
- **C21**: Umbral ≥2 por defecto de 'afectado'. Las citas SPARED respaldan la conservación en las candidatas en contra.
- **C22**: Desactivado si el origen de los grados es IRG (no hay conversión definida). Los valores de muslo y pierna son rangos de la tabla; el motor los toma de la entrada regional (regiones_grado). LAMA2 en contra se respalda solo con TC ('Afectación proximal').
- **C23**: Opus no asigna nodo a C23 en su orden de nodos; se asigna N3 (muslo) por contenido. Duda de nodo, confirmar.
- **C25**: 'RF ≤ 2' se escribe como not(afectado RF min 3), que es equivalente con lógica de tres valores. 'peroneo' mapeado a PL: duda de mapeo, como en C08.
- **C26**: Excluye el caso de hipertrofia de AL (signo AL_hipertrofia), que apunta a SMA.
