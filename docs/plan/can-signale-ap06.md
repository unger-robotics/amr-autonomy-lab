# AP06 · Verwendung der CAN-Signale

**27.12.2026 · [Prüfbericht](bericht-ap06.md) · [Signalkatalog mit Bitlagen und Einheiten](../architecture/can-signalkatalog.md)**

T-09 vergleicht alle 118 Zeilen einzeln mit der DBC und den Dekoderfunktionen in `amr_vehicle.h` und `amr_vehicle.c`. Die Spalten zur Laufzeit beruhen auf einer Quelltextprüfung. Ein generiertes Symbol allein belegt keinen Aufruf auf dem Fahrzeug.

- **Firmware.** Sensor- und Fahrknoten packen die Daten selbst. Einstieg jeweils über `src/main.cpp` und die CAN-Klasse im Ordner `include`. Die Fahrsteuerung wertet 0x120 und 0x141 zusätzlich über `drive_safety.hpp` aus. Frische Daten sind Voraussetzung für Entfernung, IMU und Batterie.
- **Pi.** Die Spalte nennt die Verwendung in `amr/scripts/can_bridge_node.py`. „Nur Frame gezählt“ bedeutet, dass der Empfang registriert wird und das einzelne Signal ungenutzt bleibt. `can_validation_test.py` liefert die letzte Stichprobe unabhängig von einer ROS-Publikation. T-10 prüft die Zeitlage der zwölf periodischen IDs. 0x150 ist ein Ereignis.
- **Offene Abweichungen.** `battery_power` soll laut DBC bei 65,535 W sättigen. Der Sender konvertiert direkt nach `uint16_t`, eine explizite Begrenzung ist dort nicht belegt. Bei 0x220 wird der Reglerausgang vor der Totzone übertragen. Konstante Statusbits belegen keine gemessene Gerätegesundheit.
- **D-07.** `motor_limit_percent` belegt bereits Bits 37 bis 43 in 0x400 mit 0 bis 100 %. Der Betriebspfad fehlt. LED-PWM und die Aufteilung der Hardwarebefehle bleiben separat zu entscheiden. Entwurfsnachrichten und Radarreserven gehen nicht in das Bestandsprofil ein.

| ID | DBC-Signal | C-Dekoder | Firmware | Pi-Brücke | IT-08-Feld |
|---|---|---|---|---|---|
| 0x110 | `range_front` | `amr_vehicle_sensor_range_range_front_decode` | send_range | range/front | range_m |
| 0x120 | `cliff_detected` | `amr_vehicle_sensor_cliff_cliff_detected_decode` | send_cliff → drive_safety.hpp | cliff | cliff |
| 0x130 | `accel_x` | `amr_vehicle_sensor_imu_acc_accel_x_decode` | send_imu_acceleration | imu.linear_acceleration.x | acceleration_x_raw, acceleration_x_mps2 |
| 0x130 | `accel_y` | `amr_vehicle_sensor_imu_acc_accel_y_decode` | send_imu_acceleration | imu.linear_acceleration.y | acceleration_y_raw, acceleration_y_mps2 |
| 0x130 | `accel_z` | `amr_vehicle_sensor_imu_acc_accel_z_decode` | send_imu_acceleration | imu.linear_acceleration.z | acceleration_z_raw, acceleration_z_mps2 |
| 0x130 | `gyro_z` | `amr_vehicle_sensor_imu_acc_gyro_z_decode` | send_imu_acceleration | imu.angular_velocity.z | yaw_rate_raw, yaw_rate_radps |
| 0x131 | `heading` | `amr_vehicle_sensor_imu_heading_heading_decode` | send_imu_heading | imu bei nächstem 0x130 | heading_rad |
| 0x140 | `battery_voltage` | `amr_vehicle_sensor_battery_battery_voltage_decode` | send_battery | battery | voltage_mv |
| 0x140 | `battery_current` | `amr_vehicle_sensor_battery_battery_current_decode` | send_battery | battery | current_ma |
| 0x140 | `battery_power` | `amr_vehicle_sensor_battery_battery_power_decode` | send_battery | gelesen, ungenutzt | power_mw |
| 0x141 | `battery_shutdown` | `amr_vehicle_sensor_battery_shutdown_battery_shutdown_decode` | send_battery_shutdown → drive_safety.hpp | battery_shutdown | shutdown |
| 0x150 | `servo_pan_legacy` | `amr_vehicle_vcu_servo_command_legacy_servo_pan_legacy_decode` | receive_message → setTarget | _servo_cmd_callback sendet | – |
| 0x150 | `servo_tilt_legacy` | `amr_vehicle_vcu_servo_command_legacy_servo_tilt_legacy_decode` | receive_message → setTarget | _servo_cmd_callback sendet | – |
| 0x160 | `estop_request` | `amr_vehicle_vcu_emergency_stop_estop_request_decode` | Entwurf | kein Pfad | – |
| 0x160 | `estop_source` | `amr_vehicle_vcu_emergency_stop_estop_source_decode` | Entwurf | kein Pfad | – |
| 0x160 | `estop_counter` | `amr_vehicle_vcu_emergency_stop_estop_counter_decode` | Entwurf | kein Pfad | – |
| 0x160 | `estop_alive_counter` | `amr_vehicle_vcu_emergency_stop_estop_alive_counter_decode` | Entwurf | kein Pfad | – |
| 0x160 | `estop_crc8` | `amr_vehicle_vcu_emergency_stop_estop_crc8_decode` | Entwurf | kein Pfad | – |
| 0x170 | `vcu_hb_counter` | `amr_vehicle_vcu_heartbeat_vcu_hb_counter_decode` | Entwurf | kein Pfad | – |
| 0x170 | `vcu_state` | `amr_vehicle_vcu_heartbeat_vcu_state_decode` | Entwurf | kein Pfad | – |
| 0x170 | `vcu_uptime` | `amr_vehicle_vcu_heartbeat_vcu_uptime_decode` | Entwurf | kein Pfad | – |
| 0x170 | `vcu_hb_alive_counter` | `amr_vehicle_vcu_heartbeat_vcu_hb_alive_counter_decode` | Entwurf | kein Pfad | – |
| 0x170 | `vcu_hb_crc8` | `amr_vehicle_vcu_heartbeat_vcu_hb_crc8_decode` | Entwurf | kein Pfad | – |
| 0x1F0 | `sensor_imu_ok` | `amr_vehicle_sensor_heartbeat_sensor_imu_ok_decode` | send_heartbeat | nur Frame gezählt | imu_ok |
| 0x1F0 | `sensor_ina260_ok` | `amr_vehicle_sensor_heartbeat_sensor_ina260_ok_decode` | send_heartbeat | nur Frame gezählt | ina260_ok |
| 0x1F0 | `sensor_pca9685_ok` | `amr_vehicle_sensor_heartbeat_sensor_pca9685_ok_decode` | send_heartbeat | Diagnose bei Warnung | pca9685_ok |
| 0x1F0 | `sensor_bat_shutdown_flag` | `amr_vehicle_sensor_heartbeat_sensor_bat_shutdown_flag_decode` | send_heartbeat | nur Frame gezählt | bat_shutdown |
| 0x1F0 | `sensor_core1_ok` | `amr_vehicle_sensor_heartbeat_sensor_core1_ok_decode` | send_heartbeat konstant true | nur Frame gezählt | core1_ok |
| 0x1F0 | `sensor_reset_cause` | `amr_vehicle_sensor_heartbeat_sensor_reset_cause_decode` | send_heartbeat | nur Frame gezählt | reset_cause_raw |
| 0x1F0 | `sensor_uptime_mod256` | `amr_vehicle_sensor_heartbeat_sensor_uptime_mod256_decode` | send_heartbeat | gelesen, ungenutzt | uptime_mod256 |
| 0x1F0 | `sensor_i2c_err` | `amr_vehicle_sensor_heartbeat_sensor_i2c_err_decode` | send_heartbeat | Diagnose bei Warnung | i2c_errors |
| 0x1F0 | `sensor_servo_err` | `amr_vehicle_sensor_heartbeat_sensor_servo_err_decode` | send_heartbeat | Diagnose bei Warnung | servo_errors |
| 0x1F0 | `sensor_servo_ok` | `amr_vehicle_sensor_heartbeat_sensor_servo_ok_decode` | send_heartbeat | Diagnose bei Warnung | servo_writes |
| 0x200 | `odom_x` | `amr_vehicle_drive_odom_xy_odom_x_decode` | sendOdomPos | kein Handler | x_m |
| 0x200 | `odom_y` | `amr_vehicle_drive_odom_xy_odom_y_decode` | sendOdomPos | kein Handler | y_m |
| 0x201 | `odom_theta` | `amr_vehicle_drive_odom_heading_speed_odom_theta_decode` | sendOdomHeading | kein Handler | theta_rad |
| 0x201 | `odom_v_linear` | `amr_vehicle_drive_odom_heading_speed_odom_v_linear_decode` | sendOdomHeading | kein Handler | v_ms |
| 0x210 | `wheel_speed_left` | `amr_vehicle_drive_wheel_speed_wheel_speed_left_decode` | sendEncoder | kein Handler | left_rads |
| 0x210 | `wheel_speed_right` | `amr_vehicle_drive_wheel_speed_wheel_speed_right_decode` | sendEncoder | kein Handler | right_rads |
| 0x220 | `motor_pwm_left` | `amr_vehicle_drive_motor_pwm_motor_pwm_left_decode` | sendMotorPwm vor Totzone | kein Handler | left |
| 0x220 | `motor_pwm_right` | `amr_vehicle_drive_motor_pwm_motor_pwm_right_decode` | sendMotorPwm vor Totzone | kein Handler | right |
| 0x230 | `path_active_source` | `amr_vehicle_drive_path_status_path_active_source_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_operating_mode` | `amr_vehicle_drive_path_status_path_operating_mode_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_age_serial` | `amr_vehicle_drive_path_status_path_age_serial_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_age_can` | `amr_vehicle_drive_path_status_path_age_can_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_cliff_armed` | `amr_vehicle_drive_path_status_path_cliff_armed_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_cliff_timeout` | `amr_vehicle_drive_path_status_path_cliff_timeout_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_estop_latched` | `amr_vehicle_drive_path_status_path_estop_latched_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_vcu_hb_timeout` | `amr_vehicle_drive_path_status_path_vcu_hb_timeout_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_alive_counter` | `amr_vehicle_drive_path_status_path_alive_counter_decode` | Entwurf | kein Pfad | – |
| 0x230 | `path_crc8` | `amr_vehicle_drive_path_status_path_crc8_decode` | Entwurf | kein Pfad | – |
| 0x2F0 | `drive_encoder_ok` | `amr_vehicle_drive_heartbeat_drive_encoder_ok_decode` | sendHeartbeat konstant true | nur Frame gezählt | encoder_ok |
| 0x2F0 | `drive_motor_ok` | `amr_vehicle_drive_heartbeat_drive_motor_ok_decode` | sendHeartbeat konstant true | nur Frame gezählt | motor_ok |
| 0x2F0 | `drive_pid_active` | `amr_vehicle_drive_heartbeat_drive_pid_active_decode` | sendHeartbeat aus !hard_stop | nur Frame gezählt | pid_active |
| 0x2F0 | `drive_bat_shutdown` | `amr_vehicle_drive_heartbeat_drive_bat_shutdown_decode` | sendHeartbeat | nur Frame gezählt | bat_shutdown |
| 0x2F0 | `drive_core1_ok` | `amr_vehicle_drive_heartbeat_drive_core1_ok_decode` | sendHeartbeat konstant true | nur Frame gezählt | core1_ok |
| 0x2F0 | `drive_failsafe_active` | `amr_vehicle_drive_heartbeat_drive_failsafe_active_decode` | sendHeartbeat aus blocked | nur Frame gezählt | failsafe |
| 0x2F0 | `drive_reset_cause` | `amr_vehicle_drive_heartbeat_drive_reset_cause_decode` | sendHeartbeat | nur Frame gezählt | reset_cause_raw |
| 0x2F0 | `drive_uptime_mod256` | `amr_vehicle_drive_heartbeat_drive_uptime_mod256_decode` | sendHeartbeat | nur Frame gezählt | uptime_mod256 |
| 0x300 | `radar_frame_counter` | `amr_vehicle_radar_list_header_radar_frame_counter_decode` | Radarreserve | kein Pfad | – |
| 0x300 | `radar_object_count` | `amr_vehicle_radar_list_header_radar_object_count_decode` | Radarreserve | kein Pfad | – |
| 0x300 | `radar_status` | `amr_vehicle_radar_list_header_radar_status_decode` | Radarreserve | kein Pfad | – |
| 0x301 | `radar_1_range` | `amr_vehicle_radar_object_1_radar_1_range_decode` | Radarreserve | kein Pfad | – |
| 0x301 | `radar_1_angle` | `amr_vehicle_radar_object_1_radar_1_angle_decode` | Radarreserve | kein Pfad | – |
| 0x301 | `radar_1_v_radial` | `amr_vehicle_radar_object_1_radar_1_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x301 | `radar_1_amplitude` | `amr_vehicle_radar_object_1_radar_1_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x301 | `radar_1_object_id` | `amr_vehicle_radar_object_1_radar_1_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x302 | `radar_2_range` | `amr_vehicle_radar_object_2_radar_2_range_decode` | Radarreserve | kein Pfad | – |
| 0x302 | `radar_2_angle` | `amr_vehicle_radar_object_2_radar_2_angle_decode` | Radarreserve | kein Pfad | – |
| 0x302 | `radar_2_v_radial` | `amr_vehicle_radar_object_2_radar_2_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x302 | `radar_2_amplitude` | `amr_vehicle_radar_object_2_radar_2_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x302 | `radar_2_object_id` | `amr_vehicle_radar_object_2_radar_2_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x303 | `radar_3_range` | `amr_vehicle_radar_object_3_radar_3_range_decode` | Radarreserve | kein Pfad | – |
| 0x303 | `radar_3_angle` | `amr_vehicle_radar_object_3_radar_3_angle_decode` | Radarreserve | kein Pfad | – |
| 0x303 | `radar_3_v_radial` | `amr_vehicle_radar_object_3_radar_3_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x303 | `radar_3_amplitude` | `amr_vehicle_radar_object_3_radar_3_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x303 | `radar_3_object_id` | `amr_vehicle_radar_object_3_radar_3_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x304 | `radar_4_range` | `amr_vehicle_radar_object_4_radar_4_range_decode` | Radarreserve | kein Pfad | – |
| 0x304 | `radar_4_angle` | `amr_vehicle_radar_object_4_radar_4_angle_decode` | Radarreserve | kein Pfad | – |
| 0x304 | `radar_4_v_radial` | `amr_vehicle_radar_object_4_radar_4_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x304 | `radar_4_amplitude` | `amr_vehicle_radar_object_4_radar_4_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x304 | `radar_4_object_id` | `amr_vehicle_radar_object_4_radar_4_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x305 | `radar_5_range` | `amr_vehicle_radar_object_5_radar_5_range_decode` | Radarreserve | kein Pfad | – |
| 0x305 | `radar_5_angle` | `amr_vehicle_radar_object_5_radar_5_angle_decode` | Radarreserve | kein Pfad | – |
| 0x305 | `radar_5_v_radial` | `amr_vehicle_radar_object_5_radar_5_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x305 | `radar_5_amplitude` | `amr_vehicle_radar_object_5_radar_5_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x305 | `radar_5_object_id` | `amr_vehicle_radar_object_5_radar_5_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x306 | `radar_6_range` | `amr_vehicle_radar_object_6_radar_6_range_decode` | Radarreserve | kein Pfad | – |
| 0x306 | `radar_6_angle` | `amr_vehicle_radar_object_6_radar_6_angle_decode` | Radarreserve | kein Pfad | – |
| 0x306 | `radar_6_v_radial` | `amr_vehicle_radar_object_6_radar_6_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x306 | `radar_6_amplitude` | `amr_vehicle_radar_object_6_radar_6_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x306 | `radar_6_object_id` | `amr_vehicle_radar_object_6_radar_6_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x307 | `radar_7_range` | `amr_vehicle_radar_object_7_radar_7_range_decode` | Radarreserve | kein Pfad | – |
| 0x307 | `radar_7_angle` | `amr_vehicle_radar_object_7_radar_7_angle_decode` | Radarreserve | kein Pfad | – |
| 0x307 | `radar_7_v_radial` | `amr_vehicle_radar_object_7_radar_7_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x307 | `radar_7_amplitude` | `amr_vehicle_radar_object_7_radar_7_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x307 | `radar_7_object_id` | `amr_vehicle_radar_object_7_radar_7_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x308 | `radar_8_range` | `amr_vehicle_radar_object_8_radar_8_range_decode` | Radarreserve | kein Pfad | – |
| 0x308 | `radar_8_angle` | `amr_vehicle_radar_object_8_radar_8_angle_decode` | Radarreserve | kein Pfad | – |
| 0x308 | `radar_8_v_radial` | `amr_vehicle_radar_object_8_radar_8_v_radial_decode` | Radarreserve | kein Pfad | – |
| 0x308 | `radar_8_amplitude` | `amr_vehicle_radar_object_8_radar_8_amplitude_decode` | Radarreserve | kein Pfad | – |
| 0x308 | `radar_8_object_id` | `amr_vehicle_radar_object_8_radar_8_object_id_decode` | Radarreserve | kein Pfad | – |
| 0x3F0 | `radar_hb_flags` | `amr_vehicle_radar_heartbeat_radar_hb_flags_decode` | Radarreserve | kein Pfad | – |
| 0x3F0 | `radar_hb_uptime_mod256` | `amr_vehicle_radar_heartbeat_radar_hb_uptime_mod256_decode` | Radarreserve | kein Pfad | – |
| 0x3F0 | `radar_hb_sensor_err` | `amr_vehicle_radar_heartbeat_radar_hb_sensor_err_decode` | Radarreserve | kein Pfad | – |
| 0x3F0 | `radar_hb_spi_err` | `amr_vehicle_radar_heartbeat_radar_hb_spi_err_decode` | Radarreserve | kein Pfad | – |
| 0x400 | `target_velocity` | `amr_vehicle_vcu_drive_command_target_velocity_decode` | Entwurf | kein Pfad | – |
| 0x400 | `target_yaw_rate` | `amr_vehicle_vcu_drive_command_target_yaw_rate_decode` | Entwurf | kein Pfad | – |
| 0x400 | `drive_cmd_enable` | `amr_vehicle_vcu_drive_command_drive_cmd_enable_decode` | Entwurf | kein Pfad | – |
| 0x400 | `operating_mode` | `amr_vehicle_vcu_drive_command_operating_mode_decode` | Entwurf | kein Pfad | – |
| 0x400 | `motor_limit_percent` | `amr_vehicle_vcu_drive_command_motor_limit_percent_decode` | Entwurf | kein Pfad | – |
| 0x400 | `drive_cmd_alive_counter` | `amr_vehicle_vcu_drive_command_drive_cmd_alive_counter_decode` | Entwurf | kein Pfad | – |
| 0x400 | `drive_cmd_crc8` | `amr_vehicle_vcu_drive_command_drive_cmd_crc8_decode` | Entwurf | kein Pfad | – |
| 0x410 | `servo_pan` | `amr_vehicle_vcu_sensor_command_servo_pan_decode` | Entwurf | kein Pfad | – |
| 0x410 | `servo_tilt` | `amr_vehicle_vcu_sensor_command_servo_tilt_decode` | Entwurf | kein Pfad | – |
| 0x410 | `servo_speed` | `amr_vehicle_vcu_sensor_command_servo_speed_decode` | Entwurf | kein Pfad | – |
| 0x410 | `sensor_cmd_alive_counter` | `amr_vehicle_vcu_sensor_command_sensor_cmd_alive_counter_decode` | Entwurf | kein Pfad | – |
| 0x410 | `sensor_cmd_crc8` | `amr_vehicle_vcu_sensor_command_sensor_cmd_crc8_decode` | Entwurf | kein Pfad | – |
