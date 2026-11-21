cmake_minimum_required(VERSION 3.16)
project(heat CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_FLAGS_RELEASE "-O3")
add_compile_options(-ffp-contract=off -Wall -Wextra)

option(HEAT_USE_MPI "Build with MPI" ON)

add_executable(heat src/main.cpp src/params.cpp src/serial.cpp src/strips.cpp src/blocks.cpp)

if(HEAT_USE_MPI)
  find_package(MPI REQUIRED COMPONENTS CXX)
  target_link_libraries(heat PRIVATE MPI::MPI_CXX)
  target_compile_definitions(heat PRIVATE HEAT_USE_MPI)
  add_executable(hello src/hello.cpp)
  add_executable(pingpong src/pingpong.cpp)
  target_link_libraries(hello PRIVATE MPI::MPI_CXX)
  target_link_libraries(pingpong PRIVATE MPI::MPI_CXX)
endif()
