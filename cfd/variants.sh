#!/bin/bash
# variant name, inlet velocity (m/s), channel W (mm), H (mm), ny, nz
set -e
run() {
  name=$1; v=$2; W=$3; H=$4
  rm -rf $name; cp -r case $name; cd $name; rm -rf 184 1000 log.*
  sed -i "s/(80 8 0) (0 8 0) (0 0 3) (80 0 3) (80 8 3) (0 8 3)/(80 $W 0) (0 $W 0) (0 0 $H) (80 0 $H) (80 $W $H) (0 $W $H)/" system/blockMeshDict
  sed -i "s/uniform (0.35 0 0)/uniform ($v 0 0)/" 0/U
  sed -i 's/application scalarTransportFoam;/application simpleFoam;/; s/endTime 1184;/endTime 2000;/; s/writeInterval 1000;/writeInterval 2000;/' system/controlDict
  ../of.sh blockMesh > log.blockMesh 2>&1
  ../of.sh simpleFoam > log.simpleFoam 2>&1
  last=$(ls -d [0-9]* | sort -n | tail -1)
  cp T.template $last/T
  end=$((last+1000))
  sed -i "s/application simpleFoam;/application scalarTransportFoam;/; s/endTime 2000;/endTime $end;/; s/writeInterval 2000;/writeInterval 1000;/" system/controlDict
  ../of.sh scalarTransportFoam > log.T 2>&1
  cd ..
  echo "$name done last=$last"
}
run flow1L 0.70 8 3
run narrow 1.04 4 2
