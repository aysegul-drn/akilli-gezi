#!/usr/bin/env bash
# OSRM veri hazırlığı (Faz 4): Türkiye OSM verisinden Tarihi Yarımada çevresini kesip
# yürüyüş profiliyle işler. Çalıştırma: `docker compose --profile osrm up` (osrm-prepare servisi).
#
# Çıktı: /data/istanbul.osrm* (osrm-routed bu dosyayı okur). Bitince /data/.ready yazılır;
# sonraki çalıştırmalarda işlem atlanır (yeniden işlemek için OSRM_REBUILD=1).
set -euo pipefail

PBF_URL="${OSM_PBF_URL:-https://download.geofabrik.de/europe/turkey-latest.osm.pbf}"
# Sol, alt, sağ, üst (boylam,enlem). Sultanahmet, Galata, Karaköy ve Yenikapı'yı kapsar.
BBOX="${OSM_BBOX:-28.93,40.99,29.00,41.04}"
DATA_DIR=/data
READY_MARKER="${DATA_DIR}/.ready"

if [ -f "${READY_MARKER}" ] && [ "${OSRM_REBUILD:-0}" != "1" ]; then
  echo "OSRM verisi zaten hazır; yeniden işlemek için OSRM_REBUILD=1 verin."
  exit 0
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates wget osmium-tool >/dev/null

cd "${DATA_DIR}"
rm -f "${READY_MARKER}"

echo "OSM verisi indiriliyor: ${PBF_URL}"
wget -q -O turkey.osm.pbf "${PBF_URL}"

echo "Bölge kesiliyor: ${BBOX}"
osmium extract -b "${BBOX}" turkey.osm.pbf -o istanbul.osm.pbf --overwrite
rm -f turkey.osm.pbf

echo "OSRM işleniyor (yürüyüş profili, MLD)"
osrm-extract -p /opt/foot.lua istanbul.osm.pbf
osrm-partition istanbul.osrm
osrm-customize istanbul.osrm

touch "${READY_MARKER}"
echo "OSRM verisi hazır."
