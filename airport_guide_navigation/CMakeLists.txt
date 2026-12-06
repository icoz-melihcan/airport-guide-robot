cmake_minimum_required(VERSION 3.10)
project(airport_guide_navigation)

find_package(ament_cmake REQUIRED)

# Bu paket yalnizca ayar tasir: launch, parametre (yaml), harita ve RViz dosyalari
install(DIRECTORY launch config maps rviz
  DESTINATION share/${PROJECT_NAME})

ament_package()
