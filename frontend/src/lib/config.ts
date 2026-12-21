// Tarayıcıda çalışan kod bu değerleri build sırasında alır (NEXT_PUBLIC_ öneki zorunlu).
// Değerler secret değildir; yalnızca genel adreslerdir.
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

// Harita karoları. Varsayılan OpenStreetMap'tir (geliştirme/demo); üretimde kendi karo
// sunucunuzu `NEXT_PUBLIC_MAP_TILE_URL` ile tanımlayın (bkz. docs/faz-4.md).
export const MAP_TILE_URL =
  process.env.NEXT_PUBLIC_MAP_TILE_URL ?? 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
