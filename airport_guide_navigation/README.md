# airport_guide_navigation

Haritalama, lokalizasyon ve navigasyon için **yalnızca ayar** taşıyan paket: launch dosyaları,
parametre (yaml) dosyaları, kayıtlı harita ve RViz ayarları. Kod içermez; hazır paketleri
(slam_toolbox, AMCL, Nav2) `airport_guide` robotuna göre ayarlayıp başlatır.

## Haritalama

```bash
# Terminal 1: dünya + robot + slam_toolbox + RViz
ros2 launch airport_guide_navigation mapping.launch.py

# Terminal 2: robotu yön tuşlarıyla sürün (basılı tutunca gider, bırakınca durur)
ros2 run key_teleop key_teleop --ros-args -r key_vel:=cmd_vel \
  -p twist_stamped_enabled:=false \
  -p forward_rate:=0.3 -p backward_rate:=0.2 -p rotation_rate:=0.5

# Terminal 3: harita tamamlanınca kaydedin (.pgm + .yaml)
ros2 run nav2_map_server map_saver_cli -f ~/airport_ws/src/airport-guide-robot/airport_guide_navigation/maps/terminal_map
```

| Argüman | Varsayılan | Açıklama |
|---|---|---|
| `world` | `terminal_final.sdf` | `airport_guide_gazebo/worlds` içindeki dünya |
| `use_sim_time` | `true` | Gazebo saati; tüm düğümlere geçer |
| `slam_params_file` | `config/slam_toolbox.yaml` | slam_toolbox parametreleri |

### Kullanılan topic'ler ve TF

| Arayüz | Tip | Yayınlayan → Kullanan |
|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo lidar → slam_toolbox, RViz |
| `/map` | `nav_msgs/msg/OccupancyGrid` | slam_toolbox → RViz, map_saver |
| `/cmd_vel` | `geometry_msgs/msg/Twist` | teleop → Gazebo DiffDrive |
| `map → odom` | TF | slam_toolbox |
| `odom → base_link` | TF | Gazebo DiffDrive |
| `base_link → lidar_link` | TF | robot_state_publisher |

> **Not:** `key_teleop` varsayılan olarak `TwistStamped` yayınlar, Gazebo köprüsü ise `Twist` bekler.
> Tipler uyuşmazsa hata çıkmaz, robot sadece hareket etmez. Bu yüzden `twist_stamped_enabled:=false`.

### Varsayılandan değiştirilen slam_toolbox parametreleri

Tam liste ve gerekçeler `config/slam_toolbox.yaml` içinde (`# DEGISTI:` satırları).

| Parametre | Varsayılan → Bizim | Neden |
|---|---|---|
| `base_frame` | `base_footprint` → `base_link` | Robotta `base_footprint` yok |
| `max_laser_range` | 20.0 → 10.0 | Lidar en fazla 10 m ölçer |
| `min_laser_range` | 0.0 → 0.12 | Lidarın en küçük menzili |
| `map_update_interval` | 5.0 → 2.0 | Harita RViz'de daha sık güncellensin |
| `minimum_travel_distance` / `heading` | 0.5 → 0.3 | Küçük odalarda daha sık tarama |
