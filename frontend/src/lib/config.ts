// Tarayıcıda çalışan kod bu değeri build sırasında alır (NEXT_PUBLIC_ öneki zorunlu).
// Değer bir secret değildir; yalnızca API'nin genel adresidir.
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
