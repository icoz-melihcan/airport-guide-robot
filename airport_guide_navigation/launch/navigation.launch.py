"""Navigasyon modu: dunya + robot + kayitli harita + lokalizasyon (AMCL) + RViz.

Su an yalnizca lokalizasyon katmani var (map_server + AMCL); Nav2 planlayici ve
kontrolcu sunuculari bir sonraki adimda (IP6) bu dosyaya eklenecek. SLAM bu modda CALISMAZ.

Kullanim:
    ros2 launch airport_guide_navigation navigation.launch.py
    # robotu surup parcacik bulutunun toplanmasini izleyin:
    ros2 run key_teleop key_teleop --ros-args -r key_vel:=cmd_vel -p twist_stamped_enabled:=false
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_nav = get_package_share_directory('airport_guide_navigation')
    pkg_gz = get_package_share_directory('airport_guide_gazebo')

    world = LaunchConfiguration('world')
    harita = LaunchConfiguration('map')
    use_sim_time = LaunchConfiguration('use_sim_time')
    amcl_params = LaunchConfiguration('amcl_params_file')

    argumanlar = [
        DeclareLaunchArgument('world', default_value='terminal_final.sdf',
                              description='airport_guide_gazebo/worlds icindeki dunya'),
        DeclareLaunchArgument('map',
                              default_value=os.path.join(pkg_nav, 'maps', 'terminal_map.yaml'),
                              description='Kayitli harita (.yaml)'),
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='Gazebo saatini kullan (tum dugumlere gecer)'),
        DeclareLaunchArgument('amcl_params_file',
                              default_value=os.path.join(pkg_nav, 'config', 'amcl.yaml'),
                              description='AMCL ve map_server parametreleri'),
    ]

    # 1) Simulasyon katmani (haritalama ile ayni)
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg_gz, 'launch', 'sim.launch.py')),
        launch_arguments={'world': world, 'rviz': 'false'}.items())

    # 2) Lokalizasyon katmani: map_server (kayitli harita -> /map) + AMCL (/scan + /map -> map->odom)
    map_server = Node(
        package='nav2_map_server', executable='map_server', name='map_server',
        parameters=[amcl_params, {'yaml_filename': harita, 'use_sim_time': use_sim_time}],
        output='screen')

    amcl = Node(
        package='nav2_amcl', executable='amcl', name='amcl',
        parameters=[amcl_params, {'use_sim_time': use_sim_time}],
        output='screen')

    # Nav2 dugumleri "lifecycle" dugumu: once configure, sonra activate edilmeleri gerekir.
    # lifecycle_manager bunu sirayla yapar (once map_server, sonra amcl).
    lifecycle_lokalizasyon = Node(
        package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_localization',
        parameters=[{'use_sim_time': use_sim_time,
                     'autostart': True,
                     'node_names': ['map_server', 'amcl']}],
        output='screen')

    # Navigasyon katmani (Nav2)
    nav2_params = os.path.join(pkg_nav, 'config', 'nav2_params.yaml')

    planner = Node(
        package='nav2_planner', executable='planner_server', name='planner_server',
        parameters=[nav2_params, {'use_sim_time': use_sim_time}],
        output='screen')
    
    controller = Node(
        package='nav2_controller', executable='controller_server', name='controller_server',
        parameters=[nav2_params, {'use_sim_time': use_sim_time}],
        output='screen')

    behavior = Node(
        package='nav2_behaviors', executable='behavior_server', name='behavior_server',
        parameters=[nav2_params, {'use_sim_time': use_sim_time}],
        output='screen')

    bt_navigator = Node(
        package='nav2_bt_navigator', executable='bt_navigator', name='bt_navigator',
        parameters=[nav2_params, {'use_sim_time': use_sim_time}],
        output='screen')

    lifecycle_navigasyon = Node(
        package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_navigation',
        parameters=[{'use_sim_time': use_sim_time,
                     'autostart': True,
                     'node_names': ['planner_server', 'controller_server',
                                    'behavior_server', 'bt_navigator']}],
        output='screen')

    # 3) RViz: harita, parcacik bulutu, AMCL pozu, lidar
    rviz = Node(
        package='rviz2', executable='rviz2', name='rviz2',
        arguments=['-d', os.path.join(pkg_nav, 'rviz', 'navigation.rviz')],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen')

    return LaunchDescription(argumanlar + [sim, map_server, amcl, lifecycle_lokalizasyon,
                                           planner, controller, behavior, bt_navigator,
                                           lifecycle_navigasyon, rviz])