#!/bin/bash
# Downloads the public elevation data and the reserve's dive map (about 250 MB) into data/raw.
set -e; cd "$(dirname "$0")/.."; mkdir -p data/raw/tb data/raw/cud
B=https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/California_Topobathy_DEM_2011_2616/ca_topo_bathy/block_2b/SMOOTHED_VOIDS
for x in 910 925 940 955 970; do for y in 380 395 410 425 440; do
  case $x$y in 970380|970395) continue;; esac                       # not in the dataset index
  f=10SEF$x$y.tif; [ -s data/raw/tb/$f ] || printf 'url = "%s"\noutput = "%s"\n' "$B/$f" "data/raw/tb/$f"
done; done | curl -fsSL --retry 3 --parallel --parallel-max 8 -K -
[ -s data/raw/cud/ninth.tif ] || curl -fsSL -G "https://gis.ngdc.noaa.gov/arcgis/rest/services/DEM_mosaics/DEM_all/ImageServer/exportImage" --data-urlencode 'mosaicRule={"mosaicMethod":"esriMosaicLockRaster","lockRasterIds":[3752]}' \
  -d "bbox=591500,4039500,599000,4048000&bboxSR=26910&imageSR=26910&size=2500,2833&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&f=image" -o data/raw/cud/ninth.tif
[ -s data/raw/ptlobos.pdf ] || curl -fsSL -o data/raw/ptlobos.pdf https://www.pointlobos.org/wp-content/uploads/2022/08/Point-Lobos-Printable-Dive-Map.pdf
