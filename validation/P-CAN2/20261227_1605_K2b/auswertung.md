# S-A Auswertung: 20261227_1605_K2b

Datenframes gesamt: 126002, Messdauer aus Log: 600.0 s, mittlere Rate: 210.0 Frames/s

## Zaehler-Deltas (nachher - vorher)

| Zaehler | vorher | nachher | Delta |
| --- | --- | --- | --- |
| rx_packets | 2754705 | 2880713 | 126008 |
| rx_errors | 226746 | 226746 | 0 |
| rx_over_errors | 226746 | 226746 | 0 |
| rx_fifo_errors | 0 | 0 | 0 |
| rx_missed_errors | 0 | 0 | 0 |
| rx_dropped | 9738 | 9738 | 0 |
| bus_error | 0 | 0 | 0 |
| arbitration_lost | 0 | 0 | 0 |
| error_warning | 17 | 17 | 0 |
| error_passive | 45 | 45 | 0 |
| bus_off | 0 | 0 | 0 |
| restarts | 0 | 0 | 0 |

## Je ID: Empfang, Verlust, Zwischenankunftszeit

| ID | Soll [Hz] | erwartet | empfangen | Verlust [%] | dt Median [ms] | dt p99 [ms] | dt max [ms] |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x110 | 10 | 6000 | 6000 | 0.00 | 100.0 | 100.1 | 100.2 |
| 0x120 | 20 | 12000 | 12001 | 0.00 | 50.0 | 50.1 | 50.2 |
| 0x130 | 50 | 30000 | 30001 | 0.00 | 20.0 | 20.1 | 20.2 |
| 0x131 | 50 | 30000 | 30000 | 0.00 | 20.0 | 20.1 | 20.2 |
| 0x140 | 2 | 1200 | 1200 | 0.00 | 500.0 | 500.1 | 500.1 |
| 0x141 | - | - | 600 | - | 1000.0 | 1000.0 | 1000.1 |
| 0x1F0 | 1 | 600 | 600 | 0.00 | 1000.0 | 1000.1 | 1000.2 |
| 0x200 | 25 | 15000 | 15000 | 0.00 | 40.0 | 40.1 | 40.2 |
| 0x201 | 25 | 15000 | 15000 | 0.00 | 40.0 | 40.2 | 40.3 |
| 0x210 | 12.5 | 7500 | 7500 | 0.00 | 80.0 | 80.2 | 80.3 |
| 0x220 | 12.5 | 7500 | 7500 | 0.00 | 80.0 | 80.2 | 80.3 |
| 0x2F0 | 1 | 600 | 600 | 0.00 | 1000.0 | 1000.2 | 1000.2 |

Rechnerische Buslast (ohne Stuffing): 1.97 % bei 1 Mbit/s

## Burst-Fenster (>= 3 Frames innerhalb Fenster)

| Fenster [us] | Anzahl |
| --- | --- |
| 300 | 0 |
| 500 | 0 |
| 1000 | 12 |
| 2000 | 6656 |

| ID als 3. oder spaeterer Frame im Burst (1000 us) | Anzahl |
| --- | --- |
| 0x130 | 12 |

## Error-Frames im Log: 0, davon RX-Ueberlauf (CAN_ERR_CRTL_RX_OVERFLOW): 0

Lesart: Faellt der Verlust genau auf die IDs, die im Burst als 3. Frame ankommen, und steigt rx_over_errors (Ueberlauf-Error-Frames im Log), ist es Fall 1 (MCP2515). Steigt bus_error, Fall 2. Beides 0 bei Verlust > 0,1 %: Fall 3.
