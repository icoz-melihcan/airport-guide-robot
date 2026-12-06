"""Haritalama modu: dunya + robot + slam_toolbox + RViz.

Kullanim:
    ros2 launch airport_guide_navigation mapping.launch.py
    # baska terminalde robotu surun:
    ros2 run key_teleop key_teleop --ros-args -r key_vel:=cmd_vel -p twist_stamped_enabled:=false
    # harita tamamlaninca kaydedin:
    ros2 run nav2_map_server map_saver_cli -f <paket>/maps/terminal_map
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
    pkg_slam = get_package_share_directory('slam_toolbox')

    world = LaunchConfiguration('world')
    use_sim_time = LaunchConfiguration('use_sim_time')
    slam_params = LaunchConfiguration('slam_params_file')

    argumanlar = [
        DeclareLaunchArgument('world', default_value='terminal_final.sdf',
                              description='airport_guide_gazebo/worlds icindeki dunya'),
        DeclareLaunchArgument('use_sim_time', default_value='true',
                              description='Gazebo saatini kullan (tum dugumlere gecer)'),
        DeclareLaunchArgument('slam_params_file',
                              default_value=os.path.join(pkg_nav, 'config', 'slam_toolbox.yaml'),
                              description='slam_toolbox parametre dosyasi'),
    ]

    # 1) Simulasyon katmani: Gazebo + robot + kopru (vizedeki RViz kapali, kendimizinkini acacagiz)
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg_gz, 'launch', 'sim.launch.py')),
        launch_arguments={'world': world, 'rviz': 'false'}.items())

    # 2) slam_toolbox (online async): /scan + odom TF -> /map ve map -> odom TF
    #    Kendi launch'ini kullaniyoruz: lifecycle (configure + activate) adimlarini o yapiyor
    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_slam, 'launch', 'online_async_launch.py')),
        launch_arguments={'slam_params_file': slam_params,
                          'use_sim_time': use_sim_time}.items())

    # 3) RViz: harita olusurken izlemek icin
    rviz = Node(
        package='rviz2', executable='rviz2', name='rviz2',
        arguments=['-d', os.path.join(pkg_nav, 'rviz', 'mapping.rviz')],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen')

    return LaunchDescription(argumanlar + [sim, slam, rviz])
