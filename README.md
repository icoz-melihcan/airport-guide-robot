# Havalimanı Rehber Robotu

**BIMU4101 Mobil Robotiğe Giriş · Ara Sınav ve Final Projesi**

![ROS 2](https://img.shields.io/badge/ROS%202-Lyrical-22314E) ![Gazebo](https://img.shields.io/badge/Gazebo-Jetty-F58113) ![Nav2](https://img.shields.io/badge/Nav2-MPPI%20%2B%20Navfn-1F6FEB) ![SLAM](https://img.shields.io/badge/SLAM-slam__toolbox-2DA44E) ![Ubuntu](https://img.shields.io/badge/Ubuntu-26.04-E95420) ![Python](https://img.shields.io/badge/Python-3-3776AB)

Havalimanı terminalinde yolcuya kapısına kadar eşlik eden ve valizini taşıyan bir rehber robot. Robot terminalin
haritasını çıkarır, bu haritada kendi konumunu bulur ve verilen hedefe Nav2 ile gider. Yolda haritada olmayan bir
engelle karşılaşırsa etrafından dolaşır.

![Robotun engelin etrafından dolaşması](docs/final/engel_3_etrafindan_dolasiyor.png)

<p align="center"><em>Haritada olmayan bir engel costmap'e işlenmiş, robot etrafından geçip yeşil global planı izliyor.</em></p>

| Aşama | Ne yapıyor? | Kullanılan araç |
|---|---|---|
| **1. Haritalama** | Terminali gezerken 2B doluluk haritasını çıkarır | `slam_toolbox` |
| **2. Lokalizasyon** | Kayıtlı haritada konumunu tahmin eder | `map_server` + AMCL |
| **3. Navigasyon** | Hedefe yol planlar, yeni engellerden kaçar | Nav2 (Navfn + MPPI) |
| **Ara sınav modu** | Haritasız gider, renkli tabelayı kamerayla okuyup kapıyı bulur | `guide_node` + `algilama_node` |

## İçindekiler

- [Hızlı başlangıç](#hızlı-başlangıç)
- [Kurulum](#kurulum)
- [Final projesi](#final-projesi)
  - [Final dünyası](#final-dünyası)
  - [Haritalama](#1-haritalama)
  - [Lokalizasyon](#2-lokalizasyon)
  - [Navigasyon](#3-navigasyon)
  - [Sistem mimarisi](#sistem-mimarisi)
  - [Öne çıkan parametreler](#öne-çıkan-parametreler)
- [Robot](#robot)
- [Ara sınav modu](#ara-sınav-modu)
- [Topic'ler](#topicler)
- [Proje yapısı](#proje-yapısı)
- [Sorun giderme](#sorun-giderme)
- [Bilinen sınırlamalar](#bilinen-sınırlamalar)
- [Ekip ve katkılar](#ekip-ve-katkılar)

---

## Hızlı başlangıç

Kurulum yapılmışsa her mod tek komutla açılır:

```bash
cd ~/airport_ws && source install/setup.bash

# Final: kayıtlı haritada navigasyon (Gazebo + AMCL + Nav2 + RViz)
ros2 launch airport_guide_navigation navigation.launch.py

# Final: sıfırdan haritalama
ros2 launch airport_guide_navigation mapping.launch.py

# Ara sınav: tabelayı okuyarak A ya da B kapısına git
ros2 launch airport_guide_behavior baslat.launch.py hedef:=A
```

Navigasyon modunda RViz'deki **2D Goal Pose** aracıyla haritada bir noktaya tıklayıp sürükleyin. Robot oraya gider.

---

## Kurulum

**Gereksinimler:** Ubuntu 26.04, ROS 2 Lyrical, Gazebo Jetty.

```bash
# 1) Bağımlılıklar
sudo apt update
sudo apt install ros-lyrical-ros-gz ros-lyrical-xacro ros-lyrical-robot-state-publisher \
  ros-lyrical-cv-bridge ros-lyrical-rviz2 ros-lyrical-rqt-image-view \
  ros-lyrical-slam-toolbox ros-lyrical-navigation2 ros-lyrical-nav2-rviz-plugins \
  ros-lyrical-key-teleop ros-lyrical-teleop-twist-keyboard \
  python3-opencv python3-numpy

# 2) Çalışma alanı ve kaynak kod
mkdir -p ~/airport_ws/src && cd ~/airport_ws/src
git clone https://github.com/icoz-melihcan/airport-guide-robot.git

# 3) Derleme
cd ~/airport_ws
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install
source install/setup.bash
```

Her yeni terminalde `source ~/airport_ws/install/setup.bash` komutunu çalıştırın ya da bu satırı `~/.bashrc`
dosyasına ekleyin.

---

## Final projesi

### Final dünyası

Ara sınavdaki T koridor korundu. Üzerine check-in odası, kafe, A bekleme salonu ve danışma girintisi eklendi.
A ve B kolları bilerek birbirinden farklı yapıldı, böylece AMCL iki kolu birbirine karıştırmaz.

<p align="center"><img src="docs/final/dunya_ustten.png" alt="Final dünyasının üstten görünüşü" width="560"></p>

| Bölge | x (m) | y (m) | İçindekiler |
|---|---|---|---|
| Ana koridor | −1.5 … 8.8 | −1.5 … 1.5 | Başlangıç noktası (0, 0), bavul, kolon |
| Check-in odası | 0.6 … 4.9 | 1.7 … 5.5 | Üç banko, 1.5 m kapı |
| Kafe | 3.2 … 7.6 | −4.8 … −1.7 | İki masa, bar tezgâhı, 1.5 m kapı |
| Kavşak, A ve B kolları | 9.0 … 12.0 | −8.0 … 8.0 | İki bank, yön tabelaları |
| A bekleme salonu | 7.0 … 14.0 | 8.0 … 11.5 | Dört koltuk sırası, A kapısı |
| Danışma girintisi | 12.2 … 13.4 | −6.0 … −4.0 | Danışma bankosu |

### 1. Haritalama

```bash
# Terminal 1: Gazebo + robot + slam_toolbox + RViz
ros2 launch airport_guide_navigation mapping.launch.py

# Terminal 2: robotu ok tuşlarıyla gezdirin
ros2 run key_teleop key_teleop --ros-args -r key_vel:=cmd_vel -p twist_stamped_enabled:=false

# Terminal 3: harita tamamlanınca kaydedin
cd ~/airport_ws/src/airport-guide-robot
ros2 run nav2_map_server map_saver_cli -f airport_guide_navigation/maps/terminal_map
```

Harita 5 cm çözünürlükte, `terminal_map.pgm` ve `terminal_map.yaml` olarak kaydedildi.

| Haritalama sırasında | Tamamlanan harita |
|---|---|
| ![Haritalama sırasında RViz](docs/final/haritalama_sirasinda_rviz.png) | ![Haritalama sonrasında RViz](docs/final/haritalama_sonrasi_rviz.png) |

Kaydedilen haritayı doğrulamak için üstüne dünyanın gerçek ölçülerini çizdik. Yeşil çizgiler gerçek duvarları,
turuncu çizgiler eşyaları gösteriyor:

![Kaydedilen harita ile gerçek dünyanın karşılaştırması](docs/final/harita_karsilastirma.png)

### 2. Lokalizasyon

`navigation.launch.py` kayıtlı haritayı `map_server` ile yükler ve AMCL'i başlatır. Robot Gazebo'da haritanın
(0, 0) noktasında doğar ve AMCL de bu konumla başlar, bu yüzden açılışta elle konum vermek gerekmez.

AMCL'i RViz'deki **2D Pose Estimate** aracıyla bilerek yanlış konum vererek denedik:

| Deney | Sonuç |
|---|---|
| **Küçük hata** | Robot biraz hareket edince parçacıklar toplandı, lidar noktaları duvarlara yeniden oturdu |
| **Büyük hata** | AMCL kendi başına toparlanamadı. Parçacıklar dağıldı, lidar haritayla örtüşmedi |
| **Global kurtarma** | Parçacıklar bütün haritaya dağıtılıp robot gezdirilince doğru konum yeniden bulundu |

| Küçük hata, önce | Küçük hata, sonra |
|---|---|
| ![Küçük hata, düzelmeden önce](docs/final/lokalizasyon_kucuk_hata_once.png) | ![Küçük hata, düzeldikten sonra](docs/final/lokalizasyon_kucuk_hata_sonra.png) |

| Büyük hata, robot kayıp | Global kurtarma sonrası |
|---|---|
| ![Büyük hatada kaybolan robot](docs/final/lokalizasyon_buyuk_hata_kayip.png) | ![Global kurtarma sonrası doğru konum](docs/final/lokalizasyon_global_kurtarma_sonra.png) |

Global kurtarma komutu:

```bash
ros2 service call /reinitialize_global_localization std_srvs/srv/Empty
```

### 3. Navigasyon

```bash
ros2 launch airport_guide_navigation navigation.launch.py
```

| Argüman | Varsayılan | Açıklama |
|---|---|---|
| `world` | `terminal_final.sdf` | `airport_guide_gazebo/worlds` içindeki dünya dosyası |
| `map` | `maps/terminal_map.yaml` | Yüklenecek harita |
| `amcl_params_file` | `config/amcl.yaml` | AMCL ve `map_server` ayarları |
| `use_sim_time` | `true` | Bütün düğümler Gazebo saatini kullanır |

**Demo adımları**

1. RViz'de **2D Goal Pose** ile hedefleri sırayla verin. Robot birine varınca sıradakini gönderin.

   | Hedef | x (m) | y (m) | Yön |
   |---|---|---|---|
   | Check-in odası | 2.5 | 3.6 | +y |
   | Kafe | 5.0 | −2.7 | −y |
   | A kapısı | 10.5 | 10.8 | +y |

2. Gazebo'nun araç çubuğundan bir kutu seçip robotun yolunun üstüne bırakın.
3. Kutunun arkasında kalan bir hedef verin. Robot kutuyu lidar ile görür, costmap'e ekler ve etrafından dolaşır.

**RViz'de görülenler**

![Global plan, global costmap ve local costmap birlikte](docs/final/navigasyon_6_dort_ekran_birlikte.png)

| Görsel | Topic | Anlamı |
|---|---|---|
| Yeşil çizgi | `/plan` | Global plan: hedefe kadar olan yolun tamamı |
| Beyaz çizgi | `/controller_server/optimal_path` | Local plan: robotun önündeki kısa yol |
| Renkli bölge, haritanın tamamı | `/global_costmap/costmap` | Duvarların ve engellerin çevresindeki maliyet |
| Renkli bölge, robotun çevresi | `/local_costmap/costmap` | Robotla birlikte kayan 4 × 4 m'lik canlı pencere |

**Haritada olmayan engel testi**

| Engel haritada yok | Lidar gördü, costmap'e eklendi |
|---|---|
| ![Yeni engel kayıtlı haritada yok](docs/final/engel_4_haritada_yok.png) | ![Yeni engel costmap'te göründü](docs/final/engel_2_costmapte_belirdi.png) |

### Sistem mimarisi

```mermaid
flowchart LR
    gz["Gazebo + ros_gz_bridge"]
    map["map_server"]
    amcl["AMCL"]
    bt["bt_navigator"]
    plan["planner_server<br/>Navfn"]
    ctrl["controller_server<br/>MPPI"]
    beh["behavior_server"]
    rviz["RViz"]

    gz -- "/scan" --> amcl
    map -- "/map" --> amcl
    map -- "/map" --> plan
    gz -- "/scan" --> plan
    gz -- "/scan, /odom" --> ctrl
    rviz -- "/goal_pose" --> bt
    bt -- "yol iste" --> plan
    bt -- "yolu izle" --> ctrl
    bt -- "takılınca kurtar" --> beh
    ctrl -- "/cmd_vel" --> gz
    beh -- "/cmd_vel" --> gz
```

| Bileşen | Görevi | Seçim |
|---|---|---|
| `planner_server` | Hedefe kadar en düşük maliyetli yolu bulur | `NavfnPlanner` |
| `controller_server` | Yolu izler, yakın engellerden kaçar, hız komutu üretir | `MPPIController`, en fazla 0.4 m/s |
| `behavior_server` | Robot takılınca kurtarma hareketi yapar | `spin`, `backup`, `wait` |
| `bt_navigator` | Planlama, izleme ve kurtarma sırasını yönetir | `navigate_to_pose` |
| `lifecycle_manager` | Düğümleri doğru sırayla etkinleştirir | Lokalizasyon ve navigasyon için ayrı ayrı |

**TF ağacı:** `map → odom` dönüşümünü navigasyonda AMCL, haritalamada `slam_toolbox` yayınlar. `odom → base_link`
Gazebo'nun DiffDrive eklentisinden, sensör çerçeveleri `robot_state_publisher` düğümünden gelir.

Çalışan sistemden alınan çıktılar: [rqt_graph diyagramı](docs/final/sistem_diyagrami.png) ·
[TF ağacı (PDF)](docs/final/tf_agaci.pdf)

### Öne çıkan parametreler

| Parametre | Değer | Neden? |
|---|---|---|
| `enable_stamped_cmd_vel` | `false` | Nav2 varsayılan olarak `TwistStamped` yayınlar, köprümüz ise `Twist` bekler |
| `max_obstacle_height` | 2.0 m | Varsayılan değer 0'dır ve 22.5 cm yükseklikteki lidar noktalarının elenmesine yol açar |
| `footprint` | 0.54 × 0.54 m | Robotun tampon dahil gerçek ölçüsü |
| `inflation_radius` | 0.70 m | Yol duvarlara yapışmasın, robot 1.5 m'lik kapıların ortasından geçsin |
| `obstacle_max_range` | 4.0 m | Bundan uzaktaki engeller costmap'e eklenmez |
| `vx_max` / `wz_max` | 0.4 m/s / 1.0 rad/s | Valiz taşıyan robot için sakin bir hız |
| `xy_goal_tolerance` | 0.25 m | Hedefe bu kadar yaklaşınca varmış sayılır |
| `base_frame` | `base_link` | Robotumuzda varsayılan `base_footprint` çerçevesi yok |
| `laser_max_range` | 10 m | Lidarın gerçek menzili |

Ayar dosyaları [`airport_guide_navigation/config`](airport_guide_navigation/config) klasöründe. `amcl.yaml` ve
`slam_toolbox.yaml` içinde varsayılandan farklı her satır, nedeniyle birlikte `DEGISTI` notuyla işaretli.

---

## Robot

Önde iki tahrikli tekeri, arkada sarhoş tekeri olan diferansiyel sürüşlü bir gövde. Üstünde bilgi ekranı taşıyan
1 m'lik bir direk, direğin önünde de kafesli bir bagaj rafı var.

![Robotun son hali ve sensör yükseklikleri](docs/images/robot.png)

| Parça | Ölçü / özellik |
|---|---|
| Gövde | 0.50 × 0.40 × 0.16 m, 8 kg |
| Tekerler | r = 0.08 m, tekerler arası 0.46 m |
| Direk ve ekran | 1.0 m direk, 0.32 × 0.22 m ekran |
| Bagaj rafı | 0.32 × 0.44 m, yerden 0.42 m, çevresinde 14 dikey demir |
| Valiz | 0.22 × 0.32 × 0.38 m, 1.5 kg |

| Sensör | Özellik | Konum | Topic | Ne için? |
|---|---|---|---|---|
| **Lidar** | 360 ışın, 340° görüş, 0.12–10 m, 10 Hz | Gövde önü, yerden 0.225 m | `/scan` | Haritalama, lokalizasyon, engel algılama |
| **Kamera** | 640 × 480, 15 Hz, 80° görüş | Direk ucu, yerden 1.17 m | `/camera/image_raw` | Yön tabelası ve kapı paneli |
| **Bumper** | Temas sensörü, 0.54 m genişlik | Ön tampon | `/bumper` | Lidarın altında kalan alçak engeller |

Lidar ışınları rafın altından geçer. Valiz ve demirler de kameranın görüş alanının altında kalır, yani sensörler
birbirini engellemez.

<details>
<summary><b>Bagaj modülü: kafeste serbestçe kayan valiz</b></summary>

<br>

Valiz rafa üç serbest eklemle bağlıdır. Eklemlerde sürtünme ve sönüm sıfır olduğu için robot hızlanırken valiz geriye,
dururken öne kayar, dönüşlerde biraz savrulur. Eklem limitleri demirlerin iç yüzüne göre hesaplandı, bu yüzden valiz
demire dayandığı yerde durur.

| Eklem | Hareket | Limit |
|---|---|---|
| `valiz_x_joint` | İleri-geri | ±1.6 cm |
| `valiz_y_joint` | Sağa-sola | ±3.0 cm |
| `valiz_yaw_joint` | Kendi etrafında dönme | ±0.08 rad (yaklaşık 4.6°) |

</details>

---

## Ara sınav modu

Bu modda harita kullanılmaz. Robot koridorda lidar ile engellerden kaçar, kavşakta renkli tabelayı kamerayla okur,
doğru koridora döner ve kapıda durur. Yerdeki alçak çantaya çarparsa bumper devreye girer, robot geri çekilip
etrafından dolaşır.

> **Not:** Simülasyonda yazı okuma (OCR) yerine renk kodu kullanılır.
> **Mavi tabela A kapıları**, **sarı tabela B kapıları** demektir.

```bash
ros2 launch airport_guide_behavior baslat.launch.py hedef:=A   # mavi tabela, A kapısı
ros2 launch airport_guide_behavior baslat.launch.py hedef:=B   # sarı tabela, B kapısı
```

| Argüman | Varsayılan | Açıklama |
|---|---|---|
| `hedef` | `A` | Gidilecek kapı: `A` ya da `B` |
| `gecikme` | `8.0` | Robotun kaç saniye sonra yola çıkacağı (yavaş bilgisayarda artırın) |

<p align="center"><img src="docs/images/harita.png" alt="Ara sınav dünyası ve örnek rotalar" width="480"></p>

<details>
<summary><b>Düğümler ve tabela tespiti</b></summary>

<br>

![Düğümler ve topic akışı](docs/images/mimari.png)

- **`algilama_node`** (kamera + bumper): Görüntüyü HSV renk uzayına çevirir, hedef renkteki en büyük lekeyi bulur.
  Lekenin yatay sapmasını ve kapladığı alanı `/tabela/info` olarak yayınlar. Bumper temasını RViz için işaretler.
- **`guide_node`** (lidar + karar): Lidar, odometri, bumper ve tabela bilgisini bir durum makinesinde birleştirip
  `/cmd_vel` üretir.

| Renk | HSV alt sınır | HSV üst sınır |
|---|---|---|
| Mavi (A) | (105, 120, 60) | (135, 255, 255) |
| Sarı (B) | (22, 120, 60) | (38, 255, 255) |

Tabela tespitini canlı izlemek için:

```bash
ros2 run rqt_image_view rqt_image_view /tabela/debug
```

</details>

<details>
<summary><b>Durum makinesi</b></summary>

<br>

![Durum makinesi](docs/images/durum.png)

1. **KORIDOR_TAKIP:** Koridorun ortasında kalmaya çalışarak ilerler, engellerden kaçar.
2. **KAVSAK:** Sol ve sağ mesafelerin toplamı 4 m'yi aşınca kavşağa girilmiştir. Hedef tabela görüntünün hangi
   tarafındaysa o yöne dönülür. Robot karşı duvara 1.4 m kalana kadar düz gider.
3. **DONUS:** Odometriye bakarak 90° döner.
4. **KAPIYA_YONEL:** Kapı panelini görüntünün ortasında tutarak ilerler.
5. **VARDI:** Panel görüntünün %40'ından fazlasını kaplar ve önde 0.8 m'den az mesafe kalırsa durur.
6. **GERI_CEKIL:** Bumper tetiklenirse yaklaşık 20 cm geri gider, 60° döner, 60 cm ilerler ve kaldığı durumdan
   devam eder.

</details>

<details>
<summary><b>Engelden kaçma: boşluk seçme</b></summary>

<br>

![Boşluk seçme](docs/images/kacinma.png)

Robot −75° ile +75° arasında 5° aralıklarla aday yönler dener. Her yönde, robot genişliğindeki bir şeritte ne kadar
boş yol olduğunu hesaplar. En az 1.5 m boş olan adaylardan gitmek istediği yöne en yakın olanı seçer. Seçilen yönde
1.2 m'den az boş yol varsa yavaşlar. Hiçbir yönde 0.5 m boş yol yoksa yerinde döner.

</details>

<details>
<summary><b><code>guide_node</code> parametreleri</b></summary>

<br>

Parametreler robot çalışırken değiştirilebilir. Örnek: `ros2 param set /guide_node hiz 0.30`

| Parametre | Varsayılan | Açıklama |
|---|---|---|
| `hedef` | `A` | Hedef kapı |
| `hiz` | 0.27 m/s | Normal ileri hız |
| `yavas_hiz` | 0.15 m/s | Engel yakınındaki hız |
| `donus_hizi` | 0.6 rad/s | Yerinde dönüş hızı |
| `yari_genislik` | 0.36 m | Boşluk aranan şeridin yarı genişliği |
| `bosluk_hedef` | 1.5 m | Seçilen yönde istenen boş yol |
| `engel_esik` | 0.5 m | Hiçbir yönde bu kadar boş yol yoksa yerinde dön |
| `yavas_esik` | 1.2 m | Bundan az boş yol varsa yavaşla |
| `kavsak_genislik` | 4.0 m | Sol + sağ mesafe bunu aşınca kavşak |
| `kavsak_on_esik` | 1.4 m | Dönmeden önce karşı duvara kalan mesafe |
| `varis_esik` | 0.8 m | Varış için öndeki en fazla mesafe |
| `varis_alan` | 0.4 | Varış için panelin görüntüde kapladığı en az oran |
| `yaklasma_alan` | 0.15 | Panel bu orandan büyükse doğrudan panele yönel |
| `min_kol_mesafe` | 3.0 m | Kavşaktan bu kadar uzaklaşmadan varış sayılmaz |
| `k_merkez` | 0.15 | Koridor ortalama kazancı |
| `k_don` | 1.2 | Yön düzeltme kazancı |
| `kamera_yari_fov` | 0.698 rad | Kameranın yatay görüş açısının yarısı |

</details>

---

## Topic'ler

| Topic | Mesaj tipi | Görevi |
|---|---|---|
| **Her iki modda** | | |
| `/scan` | `sensor_msgs/LaserScan` | Lidar verisi |
| `/odom` | `nav_msgs/Odometry` | Tekerlek odometrisi |
| `/cmd_vel` | `geometry_msgs/Twist` | Robota giden hız komutu |
| `/camera/image_raw` | `sensor_msgs/Image` | Kamera görüntüsü |
| `/bumper` | `ros_gz_interfaces/Contacts` | Ön tampon teması |
| `/joint_states` | `sensor_msgs/JointState` | Teker ve valiz eklemleri |
| `/tf`, `/tf_static` | `tf2_msgs/TFMessage` | Koordinat dönüşümleri |
| `/clock` | `rosgraph_msgs/Clock` | Simülasyon zamanı |
| **Final** | | |
| `/map` | `nav_msgs/OccupancyGrid` | Harita |
| `/initialpose` | `geometry_msgs/PoseWithCovarianceStamped` | Elle verilen başlangıç konumu |
| `/amcl_pose` | `geometry_msgs/PoseWithCovarianceStamped` | AMCL'in konum tahmini |
| `/particle_cloud` | `nav2_msgs/ParticleCloud` | AMCL parçacıkları |
| `/goal_pose` | `geometry_msgs/PoseStamped` | Hedef |
| `/plan` | `nav_msgs/Path` | Global plan |
| `/controller_server/optimal_path` | `nav_msgs/Path` | Local plan |
| `/global_costmap/costmap`, `/local_costmap/costmap` | `nav_msgs/OccupancyGrid` | Maliyet haritaları |
| **Ara sınav** | | |
| `/tabela/info` | `geometry_msgs/Point` | Tabela: x = yatay sapma, y = alan, z = görünüyor mu |
| `/tabela/debug` | `sensor_msgs/Image` | İşaretlenmiş kamera görüntüsü |
| `/bumper/marker` | `visualization_msgs/Marker` | RViz'deki temas işareti |

Gazebo ile ROS 2 arasındaki köprü ayarları `airport_guide_gazebo/config/bridge.yaml` dosyasında.

---

## Proje yapısı

```text
airport-guide-robot/
├── airport_guide_navigation/         # FİNAL: haritalama, lokalizasyon, navigasyon
│   ├── launch/
│   │   ├── mapping.launch.py         # Gazebo + slam_toolbox + RViz
│   │   └── navigation.launch.py      # Gazebo + AMCL + Nav2 + RViz
│   ├── config/
│   │   ├── slam_toolbox.yaml
│   │   ├── amcl.yaml
│   │   └── nav2_params.yaml
│   ├── maps/                         # terminal_map.pgm, terminal_map.yaml
│   └── rviz/                         # mapping.rviz, navigation.rviz
├── airport_guide_description/        # Robot modeli
│   └── urdf/
│       ├── airport_guide.urdf.xacro  # gövde, tekerler, direk, ekran, DiffDrive
│       ├── bagaj.xacro               # kafesli raf ve valiz
│       └── sensors/                  # lidar, kamera, bumper
├── airport_guide_gazebo/             # Simülasyon
│   ├── worlds/
│   │   ├── terminal.sdf              # ara sınav dünyası
│   │   └── terminal_final.sdf        # final dünyası
│   ├── launch/sim.launch.py
│   ├── config/bridge.yaml
│   └── rviz/airport_guide.rviz
├── airport_guide_behavior/           # ARA SINAV: davranış düğümleri
│   ├── airport_guide_behavior/
│   │   ├── algilama_node.py
│   │   └── guide_node.py
│   └── launch/
│       ├── baslat.launch.py          # simülasyon + davranış
│       └── rehber.launch.py          # sadece davranış
└── docs/
    ├── images/                       # ara sınav görselleri
    └── final/                        # final test görselleri, sistem diyagramı, TF ağacı
```

---

## Sorun giderme

**Final (haritalama ve navigasyon)**

| Belirti | Sebep ve çözüm |
|---|---|
| Plan çiziliyor ama robot hareket etmiyor | `ros2 topic info /cmd_vel` çıktısında tip `Twist` olmalı. `TwistStamped` görünüyorsa `enable_stamped_cmd_vel: false` ayarını kontrol edin. |
| Yeni engel costmap'te görünmüyor | `max_obstacle_height` tanımlı olmalı. Engelin de lidar düzleminden (22.5 cm) yüksek olması gerekir. |
| Lidar noktaları duvarlarla örtüşmüyor | Robot haritada yanlış yerde. **2D Pose Estimate** ile doğru konumu verin ya da global kurtarma komutunu kullanın. |
| RViz'de costmap görünmüyor | Üstteki **Map** katmanı kapatıyor olabilir, işaretini kaldırın. |
| Nav2 düğümleri birbirini bulamıyor (yurt veya okul ağı) | `export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST` satırını `~/.bashrc` dosyasına ekleyin. |

**Genel ve ara sınav modu**

| Belirti | Sebep ve çözüm |
|---|---|
| `Package not found` | O terminalde `source ~/airport_ws/install/setup.bash` çalıştırılmamış. |
| `/scan does not appear to be published` | `bridge.yaml` içindeki her blokta `gz_topic_name` olmalı. Gazebo tarafındaki adı `gz topic -l` ile kontrol edin. |
| `Frame [odom] does not exist` | Gazebo duraklatılmış ya da `/tf` köprülenmiyor. |
| Robot hiç hareket etmiyor | Gazebo'da simülasyonun oynatıldığından emin olun (sol alttaki ▶). |
| Robot kavşakta bekliyor, `/tabela/debug` donuk | `algilama_node` çökmüş olabilir, terminaldeki hata mesajına bakın. |
| Valiz sürekli titriyor | `bagaj.xacro` içindeki eklemlerin `damping` değerini 0.2 yapın. |

---

## Bilinen sınırlamalar

- **Alçak engeller:** Lidar yerden 22.5 cm yüksekte tarar. Daha alçak nesneleri Nav2 göremez. Bumper şu an yalnızca
  ara sınav modunda kullanılıyor.
- **Büyük konum hatası:** AMCL çok yanlış bir başlangıç konumundan kendi başına toparlanamıyor, global kurtarma
  gerekiyor.
- **Tabela okuma:** Gerçek OCR değil, renk tespiti yapılır. Benzer renkteki bir nesne tabela sanılabilir.
- **Ayrı modlar:** Tabela okuma ile Nav2 henüz birlikte çalışmıyor. Nav2 modunda hedefi kullanıcı verir.

---

## Ekip ve katkılar

| | Melih Can İçöz | Mehmet Bal |
|---|---|---|
| **Final** | **Navigasyon:** Nav2 planlayıcı ve kontrolcü, costmap'ler, kurtarma davranışları, hedef ve yeni engel testleri | **Haritalama ve lokalizasyon:** final dünyası, `slam_toolbox`, kayıtlı harita, AMCL, yanlış konum deneyleri |
| **Ara sınav, sensör** | **Lidar** entegrasyonu ve RViz görünümü | **Kamera** entegrasyonu ve tabela tespiti |
| **Ara sınav, diğer** | Proje iskeleti, robot modeli, `guide_node`, launch dosyaları | Terminal dünyası, `sim.launch.py`, köprü ayarları, `algilama_node` |
| **Ortak** | Bumper'a verilen tepki, bagaj modülü | Bumper entegrasyonu ve RViz işareti, bagaj modülü |

Her öğrencinin katkısı commit geçmişinde görülebilir.
